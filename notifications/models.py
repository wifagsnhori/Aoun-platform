from django.db import models


class Notification(models.Model):

    TYPE_CHOICES = [
        ('REQUEST', 'طلب كفالة'),
        ('PAYMENT', 'مدفوعات'),
        ('SPONSORSHIP', 'كفالة'),
        ('NEED', 'احتياجات يتيم'),
        ('GENERAL', 'إشعار عام'),
    ]

    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='notifications'
    )

    title = models.CharField(max_length=200)
    message = models.TextField()

    notification_type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        default='GENERAL'
    )

    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title