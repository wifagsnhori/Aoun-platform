
from django.contrib import admin
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):

    exclude = ('payment_receipt',)

    list_display = (
        'sponsorship',
        'organization',
        'amount',
        'payment_date',
        'payment_method',
        'status'
    )

    list_filter = (
        'organization',
        'status',
        'payment_date',
        'payment_method'
    )

    search_fields = (
        'transaction_reference',
        'sponsorship__sponsor__full_name',
        'sponsorship__orphan__full_name'
    )