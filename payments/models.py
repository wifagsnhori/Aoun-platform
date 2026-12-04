from django.db import models


class Payment(models.Model):

    PAYMENT_METHOD_CHOICES = [
        ('CASH', 'نقداً'),
        ('ELECTRONIC', 'تحويل بنكي')
    ]

    STATUS_CHOICES = [
        ('PENDING', 'قيد الإنتظار'),
        ('COMPLETED', 'مكتملة'),
        ('FAILED', 'فاشلة')
    ]

    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.PROTECT,
        related_name='payments'
    )

    sponsorship = models.ForeignKey(
        'sponsorships.Sponsorship',
        on_delete=models.PROTECT,
        related_name='payments'
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    payment_date = models.DateField()

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING'
    )

    transaction_reference = models.CharField(
        max_length=100,
        blank=True
    )

    payment_receipt = models.ImageField(
        upload_to='payment_receipts/',
        blank=True,
        null=True
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.amount} - {self.sponsorship}"