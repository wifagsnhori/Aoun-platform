from django.db import models


class OrphanNeed(models.Model):

    CATEGORY_CHOICES = [
        ('EDUCATION', 'تعليم'),
        ('HEALTH', 'صحة'),
        ('FOOD', 'غذاء'),
        ('LIVING', 'معيشة'),
        ('OTHER', 'أخرى'),
    ]

    STATUS_CHOICES = [
        ('PENDING', 'قيد الانتظار'),
        ('PROVIDED', 'تم توفيره'),
    ]

    orphan = models.ForeignKey(
        'orphans.Orphan',
        on_delete=models.CASCADE,
        related_name='needs',
        null=True,
        blank=True
    )

    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES
    )

    description = models.TextField()

    estimated_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_category_display()} - {self.orphan}"