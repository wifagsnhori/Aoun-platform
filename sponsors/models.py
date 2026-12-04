
from django.db import models


class Sponsor(models.Model):

    user = models.OneToOneField(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sponsor_profile',
        verbose_name='حساب المستخدم'
    )

    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.PROTECT,
        related_name='sponsors',
        verbose_name='الجمعية'
    )

    organizations = models.ManyToManyField(
        'organizations.Organization',
        related_name='shared_sponsors',
        blank=True,
        verbose_name='الجمعيات'
    )

    full_name = models.CharField(
        max_length=200,
        verbose_name='الاسم الكامل'
    )

    phone = models.CharField(
        max_length=20,
        verbose_name='رقم الهاتف'
    )

    email = models.EmailField(
        blank=True,
        null=True,
        verbose_name='البريد الإلكتروني'
    )

    created_at = models.DateField(auto_now_add=True)

    def __str__(self):
        return self.full_name