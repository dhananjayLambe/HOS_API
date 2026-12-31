import uuid
from datetime import time
from django.db import models
from account.models import User
from django.utils import timezone
from django.core.exceptions import ValidationError


STATUS_CHOICES = [
    ("pending", "Pending Approval"),
    ("approved", "Approved"),
    ("rejected", "Rejected"),
]
ACCESS_STATUS_CHOICES = [
    ("active", "Active"),
    ("inactive", "Inactive"),
]
clinic_logo_upload_path = "clinic/logos/"
clinic_cover_upload_path = "clinic/cover_photos/"

class Clinic(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(
        max_length=20,
        unique=True,
        db_index=True,
        editable=False,
        null=True,   # temporary for migration
        blank=True
    )
    # Basic Information
    name = models.CharField(max_length=255,default='NA') #unique=True
    contact_number_primary = models.CharField(max_length=15,default='NA')  # Mandatory
    contact_number_secondary = models.CharField(max_length=15,default='NA')  # Mandatory
    website_url = models.URLField(max_length=255,default='NA')  # Optional
    email_address = models.EmailField(max_length=255,default='NA')  # Optional)  # Optional
    registration_number = models.CharField(max_length=255,unique=True, null=True, blank=True,default=None)  # Mandatory it should be unique
    gst_number = models.CharField(max_length=15, default='NA')  # Optional

    # Emergency Contact Information
    emergency_contact_name = models.CharField(max_length=255, default='NA')
    emergency_contact_number = models.CharField(max_length=15, default='NA')
    emergency_email_address = models.EmailField(max_length=255, default='NA')
    emergency_instructions_text = models.TextField(blank=True, null=True)
    # Approval workflow
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending") #optional
    rejection_reason = models.TextField(blank=True, null=True)#optinal we can use later
    is_featured = models.BooleanField(default=False, help_text="Featured in search results")
    is_approved = models.BooleanField(default=False)
    kyc_completed = models.BooleanField(default=False)
    kyc_verified = models.BooleanField(default=False)
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_clinics",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    access_status = models.CharField(
        max_length=20,
        choices=ACCESS_STATUS_CHOICES,
        default="inactive",
    )
    access_reason = models.TextField(blank=True, null=True)
    access_changed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clinic_access_changes",
    )
    access_changed_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)  # Mandatory
    updated_at = models.DateTimeField(auto_now=True)  # Mandatory
    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        from account.services.business_id_service import BusinessIDService
        old = Clinic.objects.filter(pk=self.pk).first() if self.pk else None
        if old and old.code and old.code != self.code:
            raise ValidationError("Clinic ID cannot be modified.")
        if not self.code:
            self.code = BusinessIDService.generate_id("CL", 5)
        becoming_approved = self.status == "approved" and (old is None or old.status != "approved")
        if becoming_approved:
            self.is_approved = True
            self.kyc_completed = True
            self.kyc_verified = True
            update_fields = kwargs.get("update_fields")
            if update_fields is not None:
                kwargs["update_fields"] = set(update_fields) | {
                    "is_approved",
                    "kyc_completed",
                    "kyc_verified",
                }
        super().save(*args, **kwargs)

class ClinicProfile(models.Model):
    clinic = models.OneToOneField(Clinic, on_delete=models.CASCADE)
    logo = models.ImageField(upload_to=clinic_logo_upload_path, null=True, blank=True)
    cover_photo = models.ImageField(upload_to=clinic_cover_upload_path, null=True, blank=True)
    about = models.TextField(blank=True, null=True)
    established_year = models.PositiveIntegerField(null=True, blank=True)
    kyc_verified = models.BooleanField(default=False)
    profile_completion = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class ClinicAddress(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.OneToOneField("Clinic", on_delete=models.CASCADE, related_name="address", unique=True)
    address = models.TextField(max_length=255, default='NA')
    address2 = models.TextField(max_length=255, default='NA')
    city = models.CharField(max_length=100, default='NA')
    state = models.CharField(max_length=100, default='NA')
    pincode = models.CharField(max_length=10, default='NA')
    country = models.CharField(max_length=100, default="India")
    latitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    google_place_id = models.CharField(max_length=255, blank=True, null=True)
    google_maps_url = models.URLField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.address}, {self.city}, {self.state}, {self.pincode}"

class ClinicSpecialization(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey("Clinic", on_delete=models.CASCADE, related_name="specializations")
    specialization_name = models.CharField(max_length=255, default='NA')
    description = models.TextField(blank=True, null=True, default='NA')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('clinic', 'specialization_name')
    def __str__(self):
        return f"{self.specialization_name} - {self.clinic.name}"


class ClinicSchedule(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name="schedules")
    day_of_week = models.CharField(
        max_length=10,
        choices=[
            ('Monday', 'Monday'),
            ('Tuesday', 'Tuesday'),
            ('Wednesday', 'Wednesday'),
            ('Thursday', 'Thursday'),
            ('Friday', 'Friday'),
            ('Saturday', 'Saturday'),
            ('Sunday', 'Sunday'),
        ]
    )

    is_closed = models.BooleanField(default=False)

    open_time = models.TimeField(null=True, blank=True)
    close_time = models.TimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('clinic', 'day_of_week')


class ClinicHoliday(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    clinic = models.ForeignKey(
        "Clinic",
        on_delete=models.CASCADE,
        related_name="holidays"
    )

    # Holiday Type
    is_full_day = models.BooleanField(default=True)

    # Date Range
    start_date = models.DateField()
    end_date = models.DateField()

    # Optional partial-day closure
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)

    # Reason
    title = models.CharField(max_length=255)  # e.g. Diwali, Maintenance
    description = models.TextField(blank=True, null=True)

    # Approval & Visibility
    is_active = models.BooleanField(default=True)
    is_approved = models.BooleanField(default=True)

    created_by = models.ForeignKey(
        "account.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["start_date"]
        indexes = [
            models.Index(fields=["clinic", "start_date", "end_date"]),
        ]

    def clean(self):
        if self.end_date < self.start_date:
            raise ValidationError("End date cannot be before start date.")

        if not self.is_full_day:
            if not self.start_time or not self.end_time:
                raise ValidationError(
                    "Start time and end time are required for partial-day holidays."
                )
            if self.end_time <= self.start_time:
                raise ValidationError("End time must be after start time.")

    def __str__(self):
        return f"{self.title} ({self.start_date} → {self.end_date})"

class ClinicService(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.OneToOneField(Clinic, on_delete=models.CASCADE, related_name="services")

    # General Service Settings
    checkup_available = models.BooleanField(default=False)  # General check-up availability
    consultation_available = models.BooleanField(default=False)  # Consultation availability
    daycare_available = models.BooleanField(default=False)  # Daycare service availability
    followup_available = models.BooleanField(default=False)  # Follow-up service availability

    # Fees
    consultation_fees = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True)  # Consultation fees
    followup_fees = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True)  # Follow-up fees
    daycare_fees = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True)  # Daycare fees

    # Case Paper Management
    case_paper_validity = models.PositiveIntegerField(blank=True, null=True, help_text="Validity in months")  
    case_paper_fees = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True, help_text="Fees for issuing new case paper")

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)  # Timestamp for creation
    updated_at = models.DateTimeField(auto_now=True)  # Timestamp for last update

    def __str__(self):
        return f"Services for {self.clinic.name}"

class ClinicServiceList(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name="service_list")
    service_name = models.CharField(max_length=255)  # Name of the service
    service_description = models.TextField(blank=True, null=True)  # Description of the service
    service_fee = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True)  # Fee for the service
    duration = models.PositiveIntegerField(blank=True, null=True, help_text="Duration of service in minutes")  # Duration in minutes

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.service_name} - {self.clinic.name}"

class ClinicAdminProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='clinic_admin_profile')
    clinic = models.OneToOneField(Clinic, on_delete=models.CASCADE, related_name='admin_profile')

    # KYA = Know Your Admin fields
    kya_completed = models.BooleanField(default=False)
    kya_verified = models.BooleanField(default=False)
    approval_date = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Clinic Admin: {self.user.get_full_name()} for {self.clinic.name}"


'''
class ClinicBilling(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name="billing")
    patient = models.ForeignKey(patient, on_delete=models.CASCADE)  # Assumes a Patient model exists
    service = models.ForeignKey(ClinicServiceList, on_delete=models.CASCADE)  # Service availed
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_status = models.CharField(max_length=20, choices=[('paid', 'Paid'), ('unpaid', 'Unpaid'), ('pending', 'Pending')])
    payment_method = models.CharField(
        max_length=20,
        choices=[
            ('cash', 'Cash'),
            ('upi', 'UPI'),
            ('card', 'Card'),
            ('online', 'Online Transfer'),
            ('cheque', 'Cheque'),
            ('other', 'Other'),
        ],
        default='cash',
    )  # Payment method used
    payment_date = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Bill for {self.patient} at {self.clinic.name} - Amount: {self.amount} ({self.payment_method})"

class ClinicInsurance(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name="insurance")
    patient = models.ForeignKey(patient, on_delete=models.CASCADE)  # Assumes a Patient model exists
    insurance_provider = models.CharField(max_length=255)
    policy_number = models.CharField(max_length=100)
    coverage_details = models.TextField(blank=True, null=True)
    start_date = models.DateField()
    end_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Insurance for {self.patient} - {self.insurance_provider}"

class ClinicConsumables(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name="consumables")
    patient = models.ForeignKey(patient, on_delete=models.CASCADE, related_name="consumables", blank=True, null=True)  # The patient who received the consumables
    item_name = models.CharField(max_length=255)  # Name of the consumable item
    item_description = models.TextField(blank=True, null=True)  # Additional details about the item
    quantity_used = models.PositiveIntegerField()  # Quantity provided to the patient
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)  # Cost per unit
    total_cost = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)  # Computed total cost
    usage_date = models.DateTimeField(auto_now_add=True)  # When the consumable was used
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        # Automatically calculate total_cost if unit_cost and quantity_used are provided
        if self.unit_cost and self.quantity_used:
            self.total_cost = self.unit_cost * self.quantity_used
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.item_name} - {self.quantity_used} used for {self.patient or 'Unknown Patient'}"

class ClinicFeedback(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE, related_name="feedback")
    patient = models.ForeignKey(patient, on_delete=models.CASCADE)  # Assumes a Patient model exists
    rating = models.IntegerField(choices=[(1, 'Poor'), (2, 'Fair'), (3, 'Good'), (4, 'Very Good'), (5, 'Excellent')])
    feedback_text = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Feedback from {self.patient} - Rating: {self.rating}"
'''