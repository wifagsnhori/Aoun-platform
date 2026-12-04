from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):

    ROLE_CHOICES = [
        ('ADMIN', 'مدير النظام'),
        ('MANAGER', 'مدير الجمعية'),
        ('ORPHAN_STAFF', 'موظف إدارة الأيتام'),
        ('SPONSORSHIP_Staff', 'موظف الكفالات'),
        ('ACCOUNTANT', 'موظف الحسابات'),
        ('SPONSOR', 'الكفيل'),
    ]

    role = models.CharField(
        max_length=30,
        choices=ROLE_CHOICES
    )

    phone = models.CharField(
        max_length=20,
        blank=True,
        null=True
    )

    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='users'
    )

    def __str__(self):
        return self.username