

from django.db import models
from django.core.validators import MinValueValidator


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

    def __str__(self):
        return f"{self.sponsor} - {self.orphan}"