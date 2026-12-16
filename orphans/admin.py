
from django.contrib import admin
from .models import Orphan


@admin.register(Orphan)
class OrphanAdmin(admin.ModelAdmin):

    list_display = (
        'full_name',
        'organization',
        'gender',
        'date_of_birth',
        'status',
    )

    list_filter = (
        'organization',
        'gender',
        'status',
    )

    search_fields = (
        'full_name',
        'guardian_name',
        'guardian_phone',
    )
