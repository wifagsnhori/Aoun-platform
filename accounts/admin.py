from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    fieldsets = UserAdmin.fieldsets + (
        ('معلومات إضافية', {
            'fields': ('role', 'phone', 'organization'),
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ('معلومات إضافية', {
            'fields': ('role', 'phone', 'organization'),
        }),
    )

    list_display = (
        'username',
        'email',
        'role',
        'organization',
        'is_staff',
    )

    list_filter = (
        'role',
        'organization',
        'is_staff',
    )

    search_fields = (
        'username',
        'email',
        'phone',
    )
