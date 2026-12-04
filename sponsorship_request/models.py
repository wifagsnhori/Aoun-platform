

import uuid

from django.db import models
from django.core.validators import MinValueValidator


class SponsorshipRequest(models.Model):

    STATUS_CHOICES = [
        ('PENDING', 'قيد المراجعة'),
        ('APPROVED', 'مقبول'),
        ('REJECTED', 'مرفوض'),
        ('CANCELLED', 'ملغي'),
    ]

    GENDER_PREFERENCE_CHOICES = [
        ('MALE', 'ذكر'),
        ('FEMALE', 'أنثى'),
        ('ANY', 'لا تفضيل'),
    ]

    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.PROTECT,
        related_name='sponsorship_requests',
        verbose_name='الجمعية'
    )

    orphan = models.ForeignKey(
        'orphans.Orphan',
        on_delete=models.PROTECT,
        related_name='sponsorship_requests',
        verbose_name='اليتيم'
    )

    sponsor = models.ForeignKey(
        'sponsors.Sponsor',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sponsorship_requests',
        verbose_name='الكفيل'
    )

    applicant_name = models.CharField(
        max_length=200,
        verbose_name='اسم مقدم الطلب'
    )

    applicant_phone = models.CharField(
        max_length=20,
        verbose_name='رقم الهاتف'
    )

    applicant_email = models.EmailField(
        blank=True,
        verbose_name='البريد الإلكتروني'
    )

    applicant_address = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='العنوان'
    )

    monthly_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(1)],
        verbose_name='المبلغ الشهري بالجنيه السوداني'
    )

    preferred_age_min = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name='أقل عمر مفضل'
    )

    preferred_age_max = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name='أكبر عمر مفضل'
    )

    preferred_gender = models.CharField(
        max_length=10,
        choices=GENDER_PREFERENCE_CHOICES,
        blank=True,
        verbose_name='الجنس المفضل'
    )

    request_number = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        verbose_name='رقم الطلب'
    )

    follow_up_token_hash = models.CharField(
        max_length=128,
        blank=True,
        editable=False,
        verbose_name='رمز المتابعة المشفر'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING',
        verbose_name='حالة الطلب'
    )

    request_date = models.DateTimeField(
        auto_now_add=True,
        verbose_name='تاريخ الطلب'
    )

    notes = models.TextField(
        blank=True,
        verbose_name='ملاحظات إضافية'
    )

    rejection_reason = models.TextField(
        blank=True,
        verbose_name='سبب الرفض'
    )

    def clean(self):
        super().clean()

        if (
            self.preferred_age_min is not None
            and self.preferred_age_max is not None
            and self.preferred_age_min > self.preferred_age_max
        ):
            from django.core.exceptions import ValidationError

            raise ValidationError({
                'preferred_age_max': 'أكبر عمر يجب ألا يقل عن أقل عمر.'
            })

        if self.orphan_id and self.organization_id:
            if self.orphan.organization_id != self.organization_id:
                from django.core.exceptions import ValidationError

                raise ValidationError({
                    'orphan': 'اليتيم لا يتبع للجمعية المحددة.'
                })

    def __str__(self):
        return f"طلب {self.applicant_name} - {self.request_number}"