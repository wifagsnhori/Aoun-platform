
from django.contrib import admin
from .models import OrphanNeed

# Register your models here.

@admin.register(OrphanNeed)
class OrphanNeedAdmin(admin.ModelAdmin):
    list_display = (
        'orphan',
        'category',
        'estimated_cost',
        'status',
        'created_at'
    )

    list_filter = (
        'category',
        'status',
    )

    search_fields = (
        'orphan__full_name',
        'description'
    )

