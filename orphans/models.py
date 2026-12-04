from django.db import models

# Create your models here.

class Orphan(models.Model):
    GENDER_CHOICES = [
        ('MALE', "Male"),
        ('FEMALE', 'Female'),
    ]

    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('INACTIVE', 'Inactive'),
    ]

    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.PROTECT,
        related_name='orphans'
    )

    full_name = models.CharField(max_length=200)
    date_of_birth = models.DateField()

    gender = models.CharField(
        max_length=10,
        choices=GENDER_CHOICES
    )

    guardian_name = models.CharField(max_length=200)
    guardian_phone = models.CharField(max_length=20)
    address = models.CharField(max_length=255)

    status = models.CharField(
        max_length=20,
        choices=[
            ('ACTIVE', 'نشط'),
            ('INACTIVE', 'غير نشط '),
        ],
        default='ACTIVE'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name

