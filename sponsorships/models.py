
from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError


class Sponsorship(models.Model):

    STATUS_CHOICES = [
        ('ACTIVE', 'نشطة'),
        ('ENDED', 'منتهية'),
        ('SUSPENDED', 'موقوفة'),
    ]

    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.PROTECT,
        related_name='sponsorships'
    )

    sponsor = models.ForeignKey(
        'sponsors.Sponsor',
        on_delete=models.PROTECT,
        related_name='sponsorships'
    )

    orphan = models.ForeignKey(
        'orphans.Orphan',
        on_delete=models.PROTECT,
        related_name='sponsorships'
    )

    request = models.OneToOneField(
        'sponsorship_request.SponsorshipRequest',
        on_delete=models.PROTECT,
        related_name='sponsorship',
        null=True,
        blank=True
    )

    monthly_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(1)],
        verbose_name='المبلغ الشهري بالجنيه السوداني'
    )

    start_date = models.DateField(
        verbose_name='تاريخ بداية الكفالة'
    )

    end_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='تاريخ نهاية الكفالة'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='ACTIVE'
    )

    created_at = models.DateField(auto_now_add=True)

    def clean(self):
        super().clean()
        errors = {}

        if self.organization_id and self.orphan_id:
            if self.orphan.organization_id != self.organization_id:
                errors['orphan'] = (
                    'اليتيم لا يتبع للجمعية المحددة.'
                )

        if self.organization_id and self.sponsor_id:
            sponsor_belongs = (
                self.sponsor.organization_id == self.organization_id
                or self.sponsor.organizations.filter(
                    pk=self.organization_id
                ).exists()
            )

            if not sponsor_belongs:
                errors['sponsor'] = (
                    'الكفيل غير مرتبط بهذه الجمعية.'
                )

        if self.organization_id and self.request_id:
            if self.request.organization_id != self.organization_id:
                errors['request'] = (
                    'طلب الكفالة لا يتبع لهذه الجمعية.'
                )

            if (
                self.orphan_id
                and self.request.orphan_id != self.orphan_id
            ):
                errors['request'] = (
                    'اليتيم لا يطابق اليتيم الموجود في الطلب.'
                )

            if (
                self.request.sponsor_id
                and self.request.sponsor_id != self.sponsor_id
            ):
                errors['sponsor'] = (
                    'الكفيل لا يطابق الكفيل المرتبط بطلب الكفالة.'
                )

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.sponsor} - {self.orphan}"
