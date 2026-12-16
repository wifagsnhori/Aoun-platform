
from collections import defaultdict

from django.core.management.base import BaseCommand

from orphans.models import Orphan


class Command(BaseCommand):
    help = "فحص سجلات الأيتام المكررة دون تعديل البيانات"

    def handle(self, *args, **options):
        records = Orphan.objects.all().only(
            "id",
            "organization_id",
            "full_name",
            "date_of_birth",
            "guardian_phone",
        )

        groups = defaultdict(list)

        for orphan in records.iterator():
            key = (
                orphan.full_name.strip().casefold(),
                orphan.date_of_birth,
                orphan.guardian_phone.strip(),
            )
            groups[key].append(orphan)

        duplicates = [
            items for items in groups.values()
            if len(items) > 1
        ]

        self.stdout.write("")
        self.stdout.write("نتيجة فحص تكرار الأيتام")
        self.stdout.write("-------------------------")
        self.stdout.write(
            f"إجمالي سجلات الأيتام: {records.count()}"
        )
        self.stdout.write(
            f"مجموعات السجلات المتكررة: {len(duplicates)}"
        )

        if not duplicates:
            self.stdout.write(
                self.style.SUCCESS(
                    "لم يتم العثور على سجلات مكررة."
                )
            )
            return

        for index, group in enumerate(duplicates, start=1):
            ids = [item.id for item in group]
            organizations = sorted({
                item.organization_id for item in group
            })

            self.stdout.write(
                f"المجموعة {index}: "
                f"سجلات IDs={ids} | "
                f"الجمعيات IDs={organizations}"
            )

        self.stdout.write(
            self.style.WARNING(
                "الفحص فقط؛ لم يتم تعديل أو حذف أي سجل."
            )
        )
