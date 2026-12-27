from django.db import IntegrityError, transaction
from rest_framework import mixins, status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication

from account.permissions import IsDoctor
from utils.utils import is_swagger_schema_generation
from consultations_core.api.serializers.clinical_template import ClinicalTemplateSerializer
from consultations_core.models.clinical_templates import ClinicalTemplate
from consultations_core.services.clinical_template_fingerprint import (
    DUPLICATE_TEMPLATE_DETAIL,
    find_duplicate_clinical_template,
    lock_doctor_templates,
)


class ClinicalTemplateViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = ClinicalTemplateSerializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated, IsDoctor]
    pagination_class = None

    def get_queryset(self):
        if is_swagger_schema_generation(self):
            return ClinicalTemplate.objects.none()
        qs = ClinicalTemplate.objects.filter(
            doctor=self.request.user.doctor,
            is_active=True,
        ).order_by("-created_at")
        consultation_type = self.request.query_params.get("type")
        if consultation_type:
            qs = qs.filter(consultation_type=consultation_type)
        search = (self.request.query_params.get("search") or "").strip()
        if search:
            qs = qs.filter(name__icontains=search)
        return qs

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["request"] = self.request
        return ctx

    def perform_create(self, serializer):
        serializer.save(doctor=self.request.user.doctor)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        doctor = request.user.doctor
        lock_doctor_templates(doctor)
        duplicate = find_duplicate_clinical_template(
            doctor=doctor,
            consultation_type=serializer.validated_data.get("consultation_type"),
            template_data=serializer.validated_data.get("template_data"),
        )
        if duplicate is not None:
            raise ValidationError({"detail": DUPLICATE_TEMPLATE_DETAIL})
        try:
            self.perform_create(serializer)
        except IntegrityError:
            raise ValidationError(
                {
                    "name": [
                        "A clinical template with this name already exists for this doctor."
                    ]
                }
            )
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
