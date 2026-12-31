"""Public doctor onboarding endpoints."""

from __future__ import annotations

import json

from django.conf import settings
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from doctor.models import doctor
from doctor.services.onboarding_service import (
    phone_from_resume_token,
    save_draft,
    send_onboarding_otp,
    serialize_application,
    specialty_master,
    submit_application,
    verify_onboarding_otp,
)


def _payload_from_request(request) -> tuple[dict, dict]:
    data = request.data.dict() if hasattr(request.data, "dict") else dict(request.data)
    for key in ("education", "additional_specializations"):
        raw = data.get(key)
        if isinstance(raw, str) and raw:
            data[key] = json.loads(raw)
    for flag in ("terms_conditions_accepted", "data_storage_consent", "digital_signature_consent"):
        if flag in data:
            data[flag] = str(data[flag]).lower() in {"1", "true", "yes", "on"}
    files = request.FILES
    return data, files


class DoctorOnboardingSpecialtyView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({"status": "success", "data": specialty_master()})


class DoctorOnboardingSendOTPView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        phone = str(request.data.get("phone_number") or "").strip()
        if not phone.isdigit() or len(phone) != 10:
            return Response({"error": "Enter a valid 10-digit mobile number."}, status=400)
        otp = send_onboarding_otp(phone)
        payload = {"status": "otp_sent", "message": "OTP generated and sent successfully."}
        if settings.DEBUG:
            payload["OTP"] = otp
        return Response(payload)


class DoctorOnboardingVerifyOTPView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        phone = str(request.data.get("phone_number") or "").strip()
        otp = str(request.data.get("otp") or "").strip()
        try:
            token = verify_onboarding_otp(phone, otp)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=401)
        existing = doctor.objects.filter(user__username=phone).first()
        return Response(
            {
                "status": "otp_verified",
                "resume_token": token,
                "application": serialize_application(existing) if existing else None,
            }
        )


class DoctorOnboardingDraftView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request):
        token = request.data.get("resume_token") or request.headers.get("X-Resume-Token")
        try:
            phone = phone_from_resume_token(str(token or ""))
            data, files = _payload_from_request(request)
            doctor_obj = save_draft(phone=phone, data=data, files=files)
        except Exception as exc:
            return Response({"status": "error", "message": str(exc)}, status=400)
        return Response({"status": "success", "data": serialize_application(doctor_obj)})


class DoctorOnboardingSubmitView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request):
        token = request.data.get("resume_token") or request.headers.get("X-Resume-Token")
        try:
            phone = phone_from_resume_token(str(token or ""))
            data, files = _payload_from_request(request)
            doctor_obj = submit_application(phone=phone, data=data, files=files)
        except Exception as exc:
            return Response({"status": "error", "message": str(exc)}, status=400)
        return Response(
            {
                "status": "success",
                "message": "Application submitted and pending Super Admin review.",
                "data": serialize_application(doctor_obj),
            },
            status=status.HTTP_201_CREATED,
        )


class DoctorOnboardingResumeView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        token = request.data.get("resume_token") or ""
        try:
            phone = phone_from_resume_token(str(token))
        except Exception:
            return Response({"error": "Resume session expired. Verify OTP again."}, status=401)
        doctor_obj = doctor.objects.filter(user__username=phone).first()
        if doctor_obj is None:
            return Response({"status": "success", "data": None})
        return Response({"status": "success", "data": serialize_application(doctor_obj)})
