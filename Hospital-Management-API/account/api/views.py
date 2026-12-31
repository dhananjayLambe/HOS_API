# authentication/views.py
# Standard library imports
import random
import re
import datetime
import time

# Django imports
from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth.models import Group, User
from django.core.cache import cache
from django.db import transaction

# Third-party imports
import jwt
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework import status
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import RefreshToken

# Local app imports
from account.models import User
from account.services.super_admin_service import user_is_super_admin_principal
from shared.logging import LogModule, logger

VALID_ROLES = ["doctor", "helpdesk", "superadmin","labadmin"]
# ----------------------
# Configuration / constants
# ----------------------
VALID_STAFF_ROLES = {"doctor", "helpdesk", "superadmin","labadmin"}
# UI sends SuperUser; Django group is often "admin"
ROLE_ALIASES = {"superuser": "superadmin", "admin": "superadmin"}
STAFF_GROUP_NAMES = {
    "superadmin": ("superadmin", "admin"),
}

# Access token lifetime (common short-lived token)
ACCESS_TOKEN_LIFETIME = datetime.timedelta(hours=1)

# Role-based refresh lifetimes (customizable)
ROLE_REFRESH_LIFETIME = {
    "doctor": datetime.timedelta(days=10),
    "helpdesk": datetime.timedelta(days=5),
    "labadmin": datetime.timedelta(days=7),
    "superadmin": datetime.timedelta(days=2),
}

# JWT config (ensure SECRET_KEY is in settings)
JWT_ALGORITHM = getattr(settings, "JWT_ALGORITHM", "HS256")
JWT_ISSUER = getattr(settings, "JWT_ISSUER", "doctorpro")  # optional

# OTP config
OTP_TTL_SECONDS = 300  # 5 minutes — keep long enough to enter OTP from logs in DEBUG
OTP_LENGTH = 6
OTP_CACHE_PREFIX = "staff_otp"  # full key: staff_otp:{role}:{phone}

# Phone regex (10-15 digits, tweak if you need country codes or plus sign)
PHONE_REGEX = re.compile(r"^\d{10,15}$")

MAX_RESEND_COUNT = 3
RESEND_COOLDOWN_SECONDS = 30  # 30 seconds cooldown
COOLDOWN =  30
RESEND_LIMIT = 5
RESEND_WINDOW = 60

# Same-process fallback when Redis SET/GET is swallowed (IGNORE_EXCEPTIONS=True)
_OTP_MEMORY: dict[str, tuple[str, float]] = {}
# -------------------
# Helper functions
# -------------------
def _phone_is_valid(phone: str) -> bool:
    return bool(phone and PHONE_REGEX.match(phone))

def _normalize_staff_role(role: str) -> str:
    return ROLE_ALIASES.get((role or "").lower().strip(), (role or "").lower().strip())

def _role_is_valid(role: str) -> bool:
    return _normalize_staff_role(role) in VALID_STAFF_ROLES

def _user_has_staff_role(user, role: str) -> bool:
    role = _normalize_staff_role(role)
    names = STAFF_GROUP_NAMES.get(role, (role,))
    return user.groups.filter(name__in=names).exists()

def _generate_otp() -> str:
    start = 10 ** (OTP_LENGTH - 1)
    return str(random.randint(start, start * 10 - 1))

def _otp_cache_key(role: str, phone: str) -> str:
    return f"{OTP_CACHE_PREFIX}:{role}:{phone}"


def _log_dev_otp(*, action: str, phone: str, role: str, otp: str) -> None:
    """Print OTP to the console for local/Docker debug.

    REMOVE this helper (and its send/resend call sites) once the SMS gateway
    is wired and OTPs are delivered to the phone.
    """
    line = f"[DEV OTP] {action} phone={phone} role={role} otp={otp}"
    print(line, flush=True)
    logger.info(
        line,
        module=LogModule.AUTHENTICATION,
        action=f"auth.otp.{action}",
        metadata={"role": role, "phone": phone, "otp": otp, "status": f"otp_{action}"},
    )

# -------------------
# OTP Redis Helpers Production
# -------------------

def _mem_get_otp(cache_key: str):
    item = _OTP_MEMORY.get(cache_key)
    if not item:
        return None
    otp, expires_at = item
    if time.time() >= expires_at:
        _OTP_MEMORY.pop(cache_key, None)
        return None
    return otp

def _mem_set_otp(cache_key: str, otp: str, ttl: int):
    _OTP_MEMORY[cache_key] = (str(otp), time.time() + ttl)

def _mem_delete_otp(cache_key: str):
    _OTP_MEMORY.pop(cache_key, None)

def _store_or_get_otp(role: str, phone: str, otp: str = None):
    """
    Store OTP in Redis with TTL.
    - If OTP already exists (not expired), return it.
    - If no OTP exists and `otp` is provided, store that OTP.
    - If no OTP exists and no `otp` provided, generate a new one.
    Redis IGNORE_EXCEPTIONS can swallow SET failures; always keep a same-process
    memory copy so verify still works in local/debug.
    """
    cache_key = _otp_cache_key(role, phone)
    try:
        existing_otp = cache.get(cache_key) or _mem_get_otp(cache_key)
        if existing_otp:
            return str(existing_otp)

        if otp is None:
            otp = _generate_otp()
        otp = str(otp)

        saved = cache.set(cache_key, otp, timeout=OTP_TTL_SECONDS)
        _mem_set_otp(cache_key, otp, OTP_TTL_SECONDS)
        if saved is False:
            logger.warning(
                "Redis OTP store returned False; using in-memory fallback",
                module=LogModule.AUTHENTICATION,
                action="auth.otp.store",
                metadata={"role": role, "phone": phone},
            )
        return otp
    except Exception:
        if otp is None:
            otp = _generate_otp()
        otp = str(otp)
        _mem_set_otp(cache_key, otp, OTP_TTL_SECONDS)
        logger.exception(
            "Redis OTP store/get failed; using in-memory fallback",
            module=LogModule.AUTHENTICATION,
            action="auth.otp.store",
            metadata={"role": role, "phone": phone},
        )
        return otp

def _get_otp(role: str, phone: str):
    """Fetch OTP from Redis, then same-process fallback."""
    cache_key = _otp_cache_key(role, phone)
    try:
        cached = cache.get(cache_key)
        if cached:
            return str(cached)
    except Exception:
        logger.exception(
            "Redis OTP fetch failed",
            module=LogModule.AUTHENTICATION,
            action="auth.otp.fetch",
            metadata={"role": role, "phone": phone},
        )
    return _mem_get_otp(cache_key)

def _delete_otp(role: str, phone: str):
    """Delete OTP from Redis and memory fallback."""
    cache_key = _otp_cache_key(role, phone)
    _mem_delete_otp(cache_key)
    try:
        cache.delete(cache_key)
    except Exception:
        logger.exception(
            "Redis OTP delete failed",
            module=LogModule.AUTHENTICATION,
            action="auth.otp.delete",
            metadata={"role": role, "phone": phone},
        )

#FOR RESEND OTP Helper function
def _resend_count_key(role: str, phone: str):
    return f"resend_count:{role}:{phone}"

def _resend_last_key(role: str, phone: str):
    return f"resend_last:{role}:{phone}"

def can_resend_otp(role: str, phone: str):
    """
    Returns (allowed: bool, message: str, remaining_cooldown: int)
    """
    last_sent = cache.get(_resend_last_key(role, phone))
    count = cache.get(_resend_count_key(role, phone)) or 0

    # Check cooldown
    if last_sent and (time.time() - last_sent) < COOLDOWN:
        remaining = int(COOLDOWN - (time.time() - last_sent))
        return False, f"Please wait {remaining}s before resending OTP.", remaining

    # Check resend limit
    if count >= RESEND_LIMIT:
        return False, f"OTP resend limit reached. Try again later.", 0

    return True, "", 0

def update_resend_counters(role: str, phone: str):
    count_key = _resend_count_key(role, phone)
    last_key = _resend_last_key(role, phone)

    # Increment resend count
    count = cache.get(count_key) or 0
    cache.set(count_key, count + 1, timeout=RESEND_WINDOW)

    # Update last sent timestamp
    cache.set(last_key, time.time(), timeout=RESEND_WINDOW)
def _resend_cache_key(role, phone):
    return f"resend_otp:{role}:{phone}"

def _generate_jwt_tokens_old(user, role: str):
    now = datetime.datetime.utcnow()
    access_exp = now + ACCESS_TOKEN_LIFETIME
    access_payload = {
        "user_id": str(user.id),
        "username": user.username,
        "role": role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(access_exp.timestamp()),
        "iss": JWT_ISSUER,
    }
    access_token = jwt.encode(access_payload, settings.SECRET_KEY, algorithm=JWT_ALGORITHM)

    refresh_life = ROLE_REFRESH_LIFETIME.get(role, datetime.timedelta(days=7))
    refresh_exp = now + refresh_life
    refresh_payload = {
        "user_id": str(user.id),
        "username": user.username,
        "role": role,
        "type": "refresh",
        "iat": int(now.timestamp()),
        "exp": int(refresh_exp.timestamp()),
        "iss": JWT_ISSUER,
    }
    refresh_token = jwt.encode(refresh_payload, settings.SECRET_KEY, algorithm=JWT_ALGORITHM)

    return {
        "access": access_token,
        "refresh": refresh_token,
        "access_expires_at": access_exp.isoformat() + "Z",
        "refresh_expires_at": refresh_exp.isoformat() + "Z",
    }

def _generate_jwt_tokens(user, role: str):
    # Create refresh token
    refresh = RefreshToken.for_user(user)
    refresh["role"] = role  # add custom claim if needed

    # Access token is derived from refresh token
    access = refresh.access_token

    # Get current time and calculate expiration times
    now = datetime.datetime.utcnow()
    
    return {
        "access": str(access),
        "refresh": str(refresh),
        "access_expires_at": now + access.lifetime,
        "refresh_expires_at": now + refresh.lifetime,
    }


class CheckUserStatusView(APIView):
    """
    POST /check-user-status/
    Payload: {"phone_number": "9876543210"}

    - Checks if the user exists.
    - Infers role(s) from groups.
    - Returns status:
        - new_user → Not registered
        - no_role_assigned → Registered but no role assigned
        - pending_approval → Registered, waiting for admin
        - approved → Approved and active
        - rejected → Explicitly rejected by admin
    """

    permission_classes = [AllowAny]
    authentication_classes = []  # No auth required

    def post(self, request):
        phone_number = request.data.get("phone_number")

        # Validate inputs
        if not phone_number:
            return Response(
                {
                    "success": False,
                    "message": "phone_number is required",
                    "status": "invalid_request",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            # Fetch user
            user = (
                User.objects.select_related("doctor")  # include doctor relation
                .prefetch_related("groups")
                .get(username=phone_number)
            )
        except User.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "exists": False,
                    "mobile": phone_number,
                    "role": [],
                    "status": "new_user",
                    "message": "This mobile number is not registered. Please register first.",
                },
                status=status.HTTP_200_OK,
            )

        # Get roles (groups)
        roles = list(user.groups.values_list("name", flat=True))

        # Case 1: User registered but no role
        if not roles:
            return Response(
                {
                    "success": False,
                    "exists": True,
                    "mobile": phone_number,
                    "role": [],
                    "status": "no_role_assigned",
                    "message": "User exists but no role has been assigned yet. Please contact admin.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        # Doctor-specific approval flow
        if "doctor" in roles:
            doctor_profile = getattr(user, "doctor", None)
            if doctor_profile:
                if doctor_profile.status == "pending":
                    return Response(
                        {
                            "success": True,
                            "exists": True,
                            "mobile": phone_number,
                            "role": roles,
                            "status": "pending_approval",
                            "message": "Your registration as doctor is pending admin approval.",
                        },
                        status=status.HTTP_200_OK,
                    )
                elif doctor_profile.status == "rejected":
                    return Response(
                        {
                            "success": False,
                            "exists": True,
                            "mobile": phone_number,
                            "role": roles,
                            "status": "rejected",
                            "message": f"Your registration was rejected. Reason: {doctor_profile.rejection_reason or 'Not specified'}",
                        },
                        status=status.HTTP_403_FORBIDDEN,
                    )
                elif doctor_profile.status == "approved" and user.is_active:
                    return Response(
                        {
                            "success": True,
                            "exists": True,
                            "mobile": phone_number,
                            "role": roles,
                            "status": "approved",
                            "message": "User exists and approved as doctor.",
                        },
                        status=status.HTTP_200_OK,
                    )

        # Lab admin: mirror doctor flow using LabOrganization.registration_status + is_active
        if "labadmin" in roles:
            from labs.models import LabUser, RegistrationStatus

            lab_user = (
                LabUser.objects.filter(user=user)
                .select_related("organization")
                .order_by("-is_primary_admin", "created_at")
                .first()
            )
            org = lab_user.organization if lab_user else None
            if lab_user is None or org is None:
                return Response(
                    {
                        "success": False,
                        "exists": True,
                        "mobile": phone_number,
                        "role": roles,
                        "status": "registration_incomplete",
                        "login_allowed": False,
                        "onboarding_state": "REGISTRATION_INCOMPLETE",
                        "message": (
                            "Your labadmin account exists but lab registration is incomplete. "
                            "Please complete lab registration."
                        ),
                    },
                    status=status.HTTP_200_OK,
                )
            rs = org.registration_status
            if rs == RegistrationStatus.PENDING:
                return Response(
                    {
                        "success": True,
                        "exists": True,
                        "mobile": phone_number,
                        "role": roles,
                        "status": "pending_approval",
                        "login_allowed": bool(user.is_active),
                        "onboarding_state": "PENDING_APPROVAL",
                        "registration_status": rs,
                        "message": "Your lab registration is pending admin approval.",
                    },
                    status=status.HTTP_200_OK,
                )
            if rs == RegistrationStatus.UNDER_REVIEW:
                return Response(
                    {
                        "success": True,
                        "exists": True,
                        "mobile": phone_number,
                        "role": roles,
                        "status": "pending_approval",
                        "login_allowed": bool(user.is_active),
                        "onboarding_state": "UNDER_REVIEW",
                        "registration_status": rs,
                        "message": "Your lab registration is under review.",
                    },
                    status=status.HTTP_200_OK,
                )
            if rs == RegistrationStatus.REJECTED:
                return Response(
                    {
                        "success": False,
                        "exists": True,
                        "mobile": phone_number,
                        "role": roles,
                        "status": "rejected",
                        "login_allowed": False,
                        "onboarding_state": "REJECTED",
                        "registration_status": rs,
                        "message": (
                            "Your lab registration was rejected. Reason: "
                            f"{org.rejection_reason or 'Not specified'}"
                        ),
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )
            if rs in (
                RegistrationStatus.SUSPENDED,
                RegistrationStatus.BLOCKED,
                RegistrationStatus.INACTIVE,
            ):
                return Response(
                    {
                        "success": False,
                        "exists": True,
                        "mobile": phone_number,
                        "role": roles,
                        "status": "rejected",
                        "login_allowed": False,
                        "onboarding_state": "SUSPENDED",
                        "registration_status": rs,
                        "message": f"Your lab account is not active ({rs}). Please contact support.",
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )
            if rs == RegistrationStatus.APPROVED and user.is_active:
                return Response(
                    {
                        "success": True,
                        "exists": True,
                        "mobile": phone_number,
                        "role": roles,
                        "status": "approved",
                        "login_allowed": True,
                        "onboarding_state": "APPROVED",
                        "registration_status": rs,
                        "message": "User exists and approved as lab admin.",
                    },
                    status=status.HTTP_200_OK,
                )
            if rs == RegistrationStatus.APPROVED and not user.is_active:
                return Response(
                    {
                        "success": True,
                        "exists": True,
                        "mobile": phone_number,
                        "role": roles,
                        "status": "pending_approval",
                        "login_allowed": False,
                        "onboarding_state": "PENDING_APPROVAL",
                        "registration_status": rs,
                        "message": "Your lab is approved; your login will be enabled shortly by admin.",
                    },
                    status=status.HTTP_200_OK,
                )

        # Non-doctor roles (helpdesk, labadmin, patient, superadmin)
        if not user.is_active:
            return Response(
                {
                    "success": True,
                    "exists": True,
                    "mobile": phone_number,
                    "role": roles,
                    "status": "pending_approval",
                    "message": f"Your registration as {', '.join(roles)} is pending admin approval.",
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "success": True,
                "exists": True,
                "mobile": phone_number,
                "role": roles,
                "status": "approved",
                "message": f"User exists and approved as {', '.join(roles)}.",
            },
            status=status.HTTP_200_OK,
        )

# -------------------
# Staff Send OTP API
# -------------------
class StaffSendOTPView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        phone = str(request.data.get("phone_number", "")).strip()
        role = _normalize_staff_role(str(request.data.get("role", "")))
        logger.info(
            "Staff OTP send requested",
            module=LogModule.AUTHENTICATION,
            action="auth.otp.send",
            metadata={"role": role, "phone": phone},
        )

        # Input validation
        if not phone or not role:
            return Response({"error": "phone_number and role are required"},
                            status=status.HTTP_400_BAD_REQUEST)
        if not _phone_is_valid(phone):
            return Response({"error": "Invalid phone_number format"},
                            status=status.HTTP_400_BAD_REQUEST)
        if not _role_is_valid(role):
            return Response({"error": f"Invalid role. Allowed: {', '.join(sorted(VALID_STAFF_ROLES))}"},
                            status=status.HTTP_400_BAD_REQUEST)

        try:
            user = User.objects.get(username=phone)

            # Role check
            if not _user_has_staff_role(user, role):
                return Response({
                    "exists": True,
                    "status": "role_mismatch",
                    "message": f"User exists but not in role '{role}'",
                    "role": role,
                    "username": phone
                }, status=status.HTTP_403_FORBIDDEN)

            # Admin approval check
            if not user.is_active:
                return Response({
                    "exists": True,
                    "status": "not_approved",
                    "message": "User exists but not yet approved by Admin.",
                    "role": role,
                    "username": phone
                }, status=status.HTTP_403_FORBIDDEN)
            if role == "doctor":
                from doctor.onboarding_access import doctor_account_is_login_eligible

                eligible, message = doctor_account_is_login_eligible(user)
                if not eligible:
                    return Response({
                        "exists": True,
                        "status": "not_approved",
                        "message": message,
                        "role": role,
                        "username": phone
                    }, status=status.HTTP_403_FORBIDDEN)

            # Labadmin must have a linked LabUser profile before OTP login.
            if role == "labadmin":
                from labs.models import LabUser

                if not LabUser.objects.filter(user=user).exists():
                    return Response(
                        {
                            "exists": True,
                            "status": "registration_incomplete",
                            "onboarding_state": "REGISTRATION_INCOMPLETE",
                            "login_allowed": False,
                            "message": (
                                "Lab registration is incomplete. "
                                "Please complete lab registration before logging in."
                            ),
                            "role": role,
                            "username": phone,
                        },
                        status=status.HTTP_403_FORBIDDEN,
                    )

        except User.DoesNotExist:
            return Response({
                "exists": False,
                "status": "new_user",
                "message": "User does not exist. Please register first.",
                "role": role,
                "username": phone
            }, status=status.HTTP_404_NOT_FOUND)

        # Generate OTP
        otp = _generate_otp()

        # Store OTP in Redis or DB
        otp = _store_or_get_otp(role, phone, otp)

        # TODO: Integrate with external SMS gateway in production, then remove _log_dev_otp
        _log_dev_otp(action="send", phone=phone, role=role, otp=otp)

        # Response
        response = {
            "exists": True,
            "status": "otp_sent",
            "message": "OTP generated and sent successfully.",
            "role": role,
            "username": phone
        }
        if settings.DEBUG:
            response["OTP"] = otp  # Only for dev/testing

        return Response(response, status=status.HTTP_200_OK)

# -------------------
# Staff Verify OTP API
# -------------------
class VerifyOTPStaffView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        phone = str(request.data.get("phone_number") or "").strip()
        role = _normalize_staff_role(str(request.data.get("role") or ""))
        otp = str(request.data.get("otp") or "").strip()

        # Input validation
        if not phone or not role or not otp:
            return Response({"error": "phone_number, role, and otp are required"},
                            status=status.HTTP_400_BAD_REQUEST)
        if not _phone_is_valid(phone):
            return Response({"error": "Invalid phone_number format"},
                            status=status.HTTP_400_BAD_REQUEST)
        if not _role_is_valid(role):
            return Response({"error": f"Invalid role. Allowed roles: {', '.join(sorted(VALID_STAFF_ROLES))}"},
                            status=status.HTTP_400_BAD_REQUEST)
        if not otp.isdigit() or len(otp) != OTP_LENGTH:
            return Response({"error": "Invalid OTP format"}, status=status.HTTP_400_BAD_REQUEST)

        # OTP check
        cached_otp = _get_otp(role, phone)
        if not cached_otp:
            logger.warning(
                "Staff OTP expired or missing",
                module=LogModule.AUTHENTICATION,
                action="auth.otp.verify",
                metadata={
                    "role": role,
                    "phone": phone,
                    "status": "otp_expired",
                    "submitted_otp": otp if settings.DEBUG else None,
                },
            )
            return Response({"status": "otp_expired", "message": "OTP expired or not found. Please request a new OTP."},
                            status=status.HTTP_401_UNAUTHORIZED)

        if str(cached_otp) != str(otp):
            logger.warning(
                "Staff OTP mismatch",
                module=LogModule.AUTHENTICATION,
                action="auth.otp.verify",
                metadata={
                    "role": role,
                    "phone": phone,
                    "status": "otp_mismatch",
                    "submitted_otp": otp if settings.DEBUG else None,
                    "cached_otp": str(cached_otp) if settings.DEBUG else None,
                },
            )
            return Response(
                {"status": "otp_mismatch", "message": "OTP mismatched."},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # Fetch user
        user = User.objects.filter(username=phone).prefetch_related("groups").first()
        if not user:
            return Response({"status": "user_not_found", "message": "User not found. Contact admin."},
                            status=status.HTTP_404_NOT_FOUND)

        if not _user_has_staff_role(user, role):
            return Response({"status": "role_mismatch", "message": "User does not belong to the requested role."},
                            status=status.HTTP_403_FORBIDDEN)
        if not user.is_active:
            return Response({"status": "not_approved", "message": "User not approved by admin."},
                            status=status.HTTP_403_FORBIDDEN)
        if role == "doctor":
            from doctor.onboarding_access import doctor_account_is_login_eligible

            eligible, message = doctor_account_is_login_eligible(user)
            if not eligible:
                return Response({"status": "not_approved", "message": message},
                                status=status.HTTP_403_FORBIDDEN)

        # Generate tokens before consuming OTP so a logging failure cannot
        # leave the client with a 500 after the OTP was already deleted.
        tokens = _generate_jwt_tokens(user, role)
        with transaction.atomic():
            _delete_otp(role, phone)

        try:
            logger.info(
                "Staff OTP verified; tokens issued",
                module=LogModule.AUTHENTICATION,
                action="auth.otp.verify",
                metadata={
                    "role": role,
                    "staff_user_id": str(user.id),
                    "phone": phone,
                    "status": "login_success",
                },
            )
        except Exception:
            # Never fail login because structured logging rejected metadata.
            pass

        # Return tokens in response body for Authorization header usage
        response = Response({
            "status": "login_success",
            "message": "OTP verified successfully. Logged in.",
            "role": role,
            "username": user.username,
            "user_id": str(user.id),
            "first_name": getattr(user, "first_name", "") or "",
            "last_name": getattr(user, "last_name", "") or "",
            "email": getattr(user, "email", "") or "",
            "tokens": {
                "access": tokens["access"],
                "refresh": tokens["refresh"],
                "access_expires_at": tokens["access_expires_at"].isoformat() if hasattr(tokens["access_expires_at"], "isoformat") else str(tokens["access_expires_at"]),
                "refresh_expires_at": tokens["refresh_expires_at"].isoformat() if hasattr(tokens["refresh_expires_at"], "isoformat") else str(tokens["refresh_expires_at"]),
            },
        }, status=status.HTTP_200_OK)

        return response

# -------------------
# Staff Resend OTP API
# -------------------
class ResendOTPStaffView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        phone = str(request.data.get("phone_number", "")).strip()
        role = _normalize_staff_role(str(request.data.get("role", "")))

        # Input validation
        if not phone or not role:
            return Response({"error": "phone_number and role are required"},
                            status=status.HTTP_400_BAD_REQUEST)
        if not _phone_is_valid(phone):
            return Response({"error": "Invalid phone_number format"},
                            status=status.HTTP_400_BAD_REQUEST)
        if not _role_is_valid(role):
            return Response({"error": f"Invalid role. Allowed: {', '.join(sorted(VALID_STAFF_ROLES))}"},
                            status=status.HTTP_400_BAD_REQUEST)

        # Check if user exists and role is valid
        try:
            user = User.objects.get(username=phone)
            if not _user_has_staff_role(user, role):
                return Response({
                    "exists": True,
                    "status": "role_mismatch",
                    "message": f"User exists but not in role '{role}'",
                    "role": role,
                    "username": phone
                }, status=status.HTTP_403_FORBIDDEN)
            if not user.is_active:
                return Response({
                    "exists": True,
                    "status": "not_approved",
                    "message": "User exists but not yet approved by Admin.",
                    "role": role,
                    "username": phone
                }, status=status.HTTP_403_FORBIDDEN)
        except User.DoesNotExist:
            return Response({
                "exists": False,
                "status": "new_user",
                "message": "User does not exist. Please register first.",
                "role": role,
                "username": phone
            }, status=status.HTTP_404_NOT_FOUND)

        # Check resend cooldown & limit
        allowed_to_resend, cooldown_message, remaining_cooldown = can_resend_otp(role, phone)
        if not allowed_to_resend:
            return Response({
                "status": "cooldown" if remaining_cooldown > 0 else "limit_reached",
                "message": cooldown_message,
                "remaining_cooldown": remaining_cooldown
            }, status=status.HTTP_429_TOO_MANY_REQUESTS)

        # ✅ Get or generate OTP
        otp = _store_or_get_otp(role, phone, None) # Pass None to indicate we just want to get/reuse it

        # Update resend info
        update_resend_counters(role, phone)

        # TODO: remove _log_dev_otp once SMS gateway is wired
        _log_dev_otp(action="resend", phone=phone, role=role, otp=otp)

        response = {
            "exists": True,
            "status": "otp_resent",
            "message": "OTP resent successfully.",
            "role": role,
            "username": phone
        }
        if settings.DEBUG:
            response["OTP"] = otp

        return Response(response, status=status.HTTP_200_OK)

class RefreshTokenStaffView(APIView):
    """
    POST /api/auth/refresh-token/

    Features:
    1. Reads refresh token from request body.
    2. Validates token using SimpleJWT RefreshToken.
    3. Validates role inside token.
    4. Checks user existence and is_active.
    5. Issues new access + refresh tokens.
    6. Returns tokens & metadata in response body.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        refresh_token_str = request.data.get("refresh_token") or request.data.get("refresh")

        if not refresh_token_str:
            return Response({"error": "Refresh token is required in request body"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Use SimpleJWT's RefreshToken for validation
            refresh_token = RefreshToken(refresh_token_str)
            
            # Get user from token - SimpleJWT stores user_id in the token payload
            user_id = refresh_token["user_id"]
            user = User.objects.filter(id=user_id).first()
            
            if not user:
                return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)
            
            if not user.is_active:
                return Response({"error": "User not active"}, status=status.HTTP_403_FORBIDDEN)
            if user.groups.filter(name="doctor").exists():
                from doctor.onboarding_access import doctor_account_is_login_eligible

                eligible, message = doctor_account_is_login_eligible(user)
                if not eligible:
                    return Response({"error": message}, status=status.HTTP_403_FORBIDDEN)

            # Get role from token (added in _generate_jwt_tokens)
            role = _normalize_staff_role(refresh_token.get("role") or "")
            
            # Validate role if present
            if role and role not in VALID_STAFF_ROLES:
                return Response({"error": "Role in token is invalid"}, status=status.HTTP_403_FORBIDDEN)
            
            # If role not in token, try to get it from user's groups
            if not role:
                user_groups = set(user.groups.values_list("name", flat=True))
                if user_groups & {"admin", "superadmin"}:
                    role = "superadmin"
                else:
                    role = next((r for r in VALID_STAFF_ROLES if r in user_groups), None)
                if not role:
                    return Response({"error": "User does not have a valid role"}, status=status.HTTP_403_FORBIDDEN)

            # Generate new tokens, then blacklist the old refresh (manual rotation)
            tokens = _generate_jwt_tokens(user, role)
            try:
                refresh_token.blacklist()
            except Exception:
                # Already blacklisted or blacklist app unavailable — still return new tokens
                pass

            response_data = {
                "status": "refresh_success",
                "message": "New access and refresh tokens generated.",
                "role": role,
                "username": user.username,
                "user_id": str(user.id),
                "tokens": {
                    "access": tokens["access"],
                    "refresh": tokens["refresh"],
                    "access_expires_at": tokens["access_expires_at"].isoformat() if hasattr(tokens["access_expires_at"], "isoformat") else str(tokens["access_expires_at"]),
                    "refresh_expires_at": tokens["refresh_expires_at"].isoformat() if hasattr(tokens["refresh_expires_at"], "isoformat") else str(tokens["refresh_expires_at"]),
                },
            }

            return Response(response_data, status=status.HTTP_200_OK)

        except Exception as e:
            # SimpleJWT RefreshToken will raise exceptions for invalid/expired tokens
            error_message = str(e)
            if "expired" in error_message.lower():
                return Response({"error": "Refresh token expired"}, status=status.HTTP_401_UNAUTHORIZED)
            elif "blacklisted" in error_message.lower() or "blacklist" in error_message.lower():
                return Response({"error": "Refresh token has been blacklisted"}, status=status.HTTP_401_UNAUTHORIZED)
            else:
                return Response({"error": f"Invalid refresh token: {error_message}"}, status=status.HTTP_400_BAD_REQUEST)

class LogoutView(APIView):
    """
    POST /auth/logout/
    
    Logs out user by blacklisting the refresh token.
    Accepts refresh_token in request body.
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        refresh_token_str = request.data.get("refresh_token") or request.data.get("refresh")
        
        if not refresh_token_str:
            return Response({"error": "Refresh token is required in request body"}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Blacklist the refresh token using SimpleJWT
            refresh_token = RefreshToken(refresh_token_str)
            refresh_token.blacklist()
            return Response({"message": "Logged out successfully"}, status=status.HTTP_200_OK)
        except Exception as e:
            # If token is invalid or already blacklisted, still return success
            # (idempotent logout - don't leak info about token state)
            return Response({"message": "Logged out successfully"}, status=status.HTTP_200_OK)


class AdminSessionJWTAuthentication(JWTAuthentication):
    """Resolve the JWT user even when inactive so the view can return 403."""

    def get_user(self, validated_token):
        from django.utils.translation import gettext_lazy as _
        from rest_framework_simplejwt.exceptions import AuthenticationFailed, InvalidToken
        from rest_framework_simplejwt.settings import api_settings
        from rest_framework_simplejwt.utils import get_md5_hash_password

        try:
            user_id = validated_token[api_settings.USER_ID_CLAIM]
        except KeyError:
            raise InvalidToken(_("Token contained no recognizable user identification"))

        try:
            user = self.user_model.objects.get(**{api_settings.USER_ID_FIELD: user_id})
        except self.user_model.DoesNotExist:
            raise AuthenticationFailed(_("User not found"), code="user_not_found")

        if api_settings.CHECK_REVOKE_TOKEN:
            if validated_token.get(
                api_settings.REVOKE_TOKEN_CLAIM
            ) != get_md5_hash_password(user.password):
                raise AuthenticationFailed(
                    _("The user's password has been changed."), code="password_changed"
                )

        return user


class AdminSessionView(APIView):
    """
    POST /api/auth/admin-session/

    After SuperUser OTP login, exchange the JWT for a Django Admin session.
    Doctor, helpdesk, and labadmin accounts are rejected.
    """

    authentication_classes = [AdminSessionJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        if not user.is_active or not user.is_staff or not user_is_super_admin_principal(user):
            logger.warning(
                "Admin session handoff denied",
                module=LogModule.AUTHORIZATION,
                action="auth.admin_session.denied",
                metadata={"staff_user_id": str(getattr(user, "id", ""))},
            )
            return Response(
                {"error": "Super Admin access is required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        logger.info(
            "Admin session handoff succeeded",
            module=LogModule.AUTHENTICATION,
            action="auth.admin_session.created",
            metadata={"staff_user_id": str(user.id)},
        )
        return Response({"admin_path": "/admin/"}, status=status.HTTP_200_OK)

