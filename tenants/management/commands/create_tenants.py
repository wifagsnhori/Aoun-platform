
from django.core.management.base import BaseCommand
from django.db import transaction

from organizations.models import Organization
from tenants.models import Tenant


class Command(BaseCommand):
    help = "إنشاء مستأجر لكل جمعية موجودة في المنصة"

    @transaction.atomic
    def handle(self, *args, **options):
        organizations = Organization.objects.all().order_by("id")

        created_count = 0
        existing_count = 0

        for organization in organizations:
            tenant, created = Tenant.objects.get_or_create(
                organization=organization,
                defaults={
                    "is_active": organization.status == "ACTIVE"
                },
            )

            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f"تم إنشاء مستأجر للجمعية: {organization.name}"
                    )
                )
            else:
                existing_count += 1

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                f"اكتمل الفحص: {created_count} مستأجر جديد، "
                f"{existing_count} مستأجر موجود مسبقاً."
            )
        )
