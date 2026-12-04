

from django.db import models
from django.utils.text import slugify
from django.utils.crypto import get_random_string


class Organization(models.Model):

    STATUS_CHOICES = [
        ('ACTIVE', 'نشطة'),
        ('SUSPENDED', 'موقوفة'),
    ]

    name = models.CharField(max_length=200)

    # رابط الصفحة العامة للجمعية
    slug = models.SlugField(
        max_length=220,
        unique=True,
        blank=True,
        null=True
    )

    address = models.CharField(max_length=255)
    phone = models.CharField(max_length=20)
    email = models.EmailField(unique=True)

    # معلومات الواجهة العامة
    description = models.TextField(
        blank=True,
        verbose_name='نبذة عن الجمعية'
    )

    logo = models.ImageField(
        upload_to='organizations/logos/',
        blank=True,
        null=True,
        verbose_name='شعار الجمعية'
    )

    cover_image = models.ImageField(
        upload_to='organizations/covers/',
        blank=True,
        null=True,
        verbose_name='صورة الغلاف'
    )

    vision = models.TextField(
        blank=True,
        verbose_name='رؤية الجمعية'
    )

    mission = models.TextField(
        blank=True,
        verbose_name='رسالة الجمعية'
    )

    website = models.URLField(
        blank=True,
        verbose_name='الموقع الإلكتروني'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='ACTIVE'
    )

    def save(self, *args, **kwargs):

        if not self.slug:
            base_slug = slugify(self.name, allow_unicode=True)

            if not base_slug:
                base_slug = 'organization'

            self.slug = base_slug

            while Organization.objects.filter(
                slug=self.slug
            ).exclude(pk=self.pk).exists():

                self.slug = f"{base_slug}-{get_random_string(5).lower()}"

        super().save(*args, **kwargs)

    def __str__(self):
        return self.name