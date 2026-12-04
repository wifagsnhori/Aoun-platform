
from django.contrib import admin
from .models import Organization


# Register your models here.
@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'email', 'status')
    list_filter = ('status',)
    search_fields = ('name', 'email',)

