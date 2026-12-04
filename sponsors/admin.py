
from django.contrib import admin
from .models import Sponsor

# Register your models here.

@admin.register(Sponsor)
class SponsorAdmin(admin.ModelAdmin):
    list_display = (
        'full_name',
        'phone',
        'email',
        'created_at'
    )

    search_fields = (
        'full_name',
        'phone',
        'email'
    )
