
from django.contrib import admin
from .models import SponsorshipRequest


@admin.register(SponsorshipRequest)
class SponsorshipRequestAdmin(admin.ModelAdmin):

    list_display = (
        'applicant_name',
        'applicant_phone',
        'orphan',
        'organization',
        'status',
        'request_date'
    )

    list_filter = (
        'status',
        'organization',
        'request_date'
    )

    search_fields = (
        'applicant_name',
        'applicant_phone',
        'orphan__full_name'
    )

    readonly_fields = (
        'status',
        'request_number',
        'follow_up_token_hash',
        'request_date'
    )