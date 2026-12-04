
from django.contrib import admin
from .models import Sponsorship


@admin.register(Sponsorship)
class SponsorshipAdmin(admin.ModelAdmin):

    list_display = (
        'sponsor',
        'orphan',
        'organization',
        'start_date',
        'end_date',
        'status'
    )

    list_filter = (
        'status',
        'organization',
        'start_date'
    )

    search_fields = (
        'sponsor__full_name',
        'orphan__full_name'
    )
