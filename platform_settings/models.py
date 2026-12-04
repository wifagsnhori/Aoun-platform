from django.db import models

# Create your models here.
from django.db import models


class PlatformSettings(models.Model):

    platform_name = models.CharField(
        max_length=200,
        default='عون',
        verbose_name='اسم المنصة'
    )

    slogan = models.CharField(
        max_length=300,
        default='منصة ذكية لإدارة كفالة الأيتام',
        verbose_name='وصف المنصة'
    )

    logo = models.ImageField(
        upload_to='platform/',
        blank=True,
        null=True,
        verbose_name='شعار المنصة'
    )

    organization_name = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='الجهة المشرفة'
    )

    phone = models.CharField(
        max_length=30,
        blank=True,
        verbose_name='رقم الهاتف'
    )

    email = models.EmailField(
        blank=True,
        verbose_name='البريد الإلكتروني'
    )

    address = models.CharField(
        max_length=300,
        blank=True,
        verbose_name='العنوان'
    )

    about = models.TextField(
        blank=True,
        verbose_name='نبذة عن المنصة'
    )

    copyright_text = models.CharField(
        max_length=300,
        default='جميع الحقوق محفوظة © 2026',
        verbose_name='حقوق الملكية'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='آخر تحديث'
    )

    def __str__(self):
        return self.platform_name

    class Meta:
        verbose_name = 'إعدادات المنصة'
        verbose_name_plural = 'إعدادات المنصة'