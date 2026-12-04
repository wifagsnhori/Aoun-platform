
from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from organizations.models import Organization
from orphans.models import Orphan
from orphan_needs.models import OrphanNeed
from sponsors.models import Sponsor
from sponsorship_request.models import SponsorshipRequest
from sponsorships.models import Sponsorship
from payments.models import Payment


class Command(BaseCommand):

    help = "إنشاء البيانات التجريبية لمنصة عون"

    @transaction.atomic
    def handle(self, *args, **options):

        self.stdout.write("بدء تجهيز بيانات منصة عون...")

        # حذف البيانات التجريبية السابقة بالترتيب الصحيح
        Payment.objects.all().delete()
        Sponsorship.objects.all().delete()
        SponsorshipRequest.objects.all().delete()
        OrphanNeed.objects.all().delete()
        Orphan.objects.all().delete()
        Sponsor.objects.all().delete()

        # أسماء الجمعيات
        organizations_data = [
            ("جمعية الرحمة لرعاية الأيتام", "بحري"),
            ("جمعية التكافل الاجتماعي", "أم درمان"),
            ("جمعية الأمل الخيرية", "بحري"),
            ("جمعية النور لرعاية الأسرة", "أم درمان"),
            ("جمعية الإحسان", "بحري"),
            ("جمعية البر والتواصل", "أم درمان"),
            ("جمعية المستقبل الخيرية", "بحري"),
            ("جمعية العطاء", "أم درمان"),
            ("جمعية الرحاب", "بحري"),
            ("جمعية السلام", "أم درمان"),
            ("جمعية الوفاء", "بحري"),
        ]

        organizations = list(
            Organization.objects.order_by("id")[:11]
        )

        for index, (name, city) in enumerate(organizations_data):

            if index < len(organizations):
                org = organizations[index]
            else:
                org = Organization()

            org.name = name
            org.address = (
                f"{city} - ولاية الخرطوم - السودان"
            )
            org.phone = f"091{2000000 + index:07d}"
            org.email = f"organization{index + 1}@example.com"
            org.status = "ACTIVE"
            org.save()

        organizations = list(
            Organization.objects.order_by("id")[:11]
        )

        # أسماء الأيتام
        first_names = [
            "محمد", "أحمد", "مريم", "سارة", "عبد الرحمن",
            "آمنة", "يوسف", "فاطمة", "مصعب", "رحمة",
            "عمر", "إسراء", "مصطفى", "نور", "تسنيم"
        ]

        family_names = [
            "محمد", "أحمد", "حسن", "إبراهيم", "عثمان",
            "علي", "عبد الله", "النور", "إسماعيل",
            "سليمان", "موسى"
        ]

        guardian_names = [
            "خديجة", "زينب", "عائشة", "سعاد", "سمية",
            "نفيسة", "أسماء", "حليمة", "بخيتة", "فاطمة",
            "آمنة", "مريم", "صفية", "رقية", "نوال"
        ]

        orphan_list = []

        today = date.today()

        # إنشاء 165 يتيماً وولي أمر
        for i in range(165):

            first = first_names[i % 15]
            family = family_names[i // 15]

            full_name = f"{first} {family}"

            guardian = (
                f"{guardian_names[i % 15]} "
                f"{family_names[i // 15]}"
            )

            gender = "MALE" if i % 2 == 0 else "FEMALE"

            age = 6 + ((i * 7) % 13)

            birth_date = date(
                today.year - age,
                min(today.month, 12),
                min(today.day, 28)
            )

            city = (
                "الخرطوم بحري"
                if i % 2 == 0
                else "أم درمان"
            )

            neighborhoods = (
                ["شمبات", "الحلفايا", "الدروشاب",
                 "كافوري", "الصافية"]
                if i % 2 == 0
                else ["الثورة", "العباسية", "الموردة",
                      "الفتيحاب", "بيت المال"]
            )

            orphan = Orphan.objects.create(
                organization=organizations[i % 11],
                full_name=full_name,
                date_of_birth=birth_date,
                gender=gender,
                guardian_name=guardian,
                guardian_phone=f"091{3000000 + i:07d}",
                address=f"{city} - {neighborhoods[i % 5]}",
                status="ACTIVE"
            )

            orphan_list.append(orphan)

        # إنشاء احتياجين لكل يتيم
        categories = [
            ("EDUCATION", "الحاجة إلى مصروفات دراسية ومستلزمات تعليمية"),
            ("HEALTH", "الحاجة إلى متابعة صحية وأدوية"),
            ("FOOD", "الحاجة إلى مواد غذائية شهرية"),
            ("LIVING", "الحاجة إلى ملابس ومستلزمات معيشية"),
            ("OTHER", "احتياجات أساسية إضافية")
        ]

        for i, orphan in enumerate(orphan_list):

            for j in range(2):

                category, description = categories[
                    (i + j) % len(categories)
                ]

                OrphanNeed.objects.create(
                    orphan=orphan,
                    category=category,
                    description=description,
                    estimated_cost=Decimal(
                        str(25000 + ((i * 1300 + j * 7000) % 60000))
                    ),
                    status="PENDING"
                )

        # أسماء 20 كفيلاً
        sponsor_names = [
            "عبد الله محمد أحمد",
            "محمد عثمان حسن",
            "أحمد علي إبراهيم",
            "خالد عبد الرحمن",
            "مصطفى عمر أحمد",
            "طارق حسن محمد",
            "ياسر النور علي",
            "إبراهيم سليمان",
            "معتز عبد الله",
            "عمر أحمد عثمان",
            "سارة محمد حسن",
            "مريم عبد الرحمن",
            "آمنة علي أحمد",
            "فاطمة عثمان",
            "رحمة إبراهيم",
            "نور الدين حسن",
            "يوسف محمد علي",
            "سلمى عبد الله",
            "أنس عمر",
            "شهد أحمد"
        ]

        sponsors = []

        for i, name in enumerate(sponsor_names):

            sponsor = Sponsor.objects.create(
                user=None,
                organization=organizations[i % 11],
                full_name=name,
                phone=f"091{4000000 + i:07d}",
                email=f"sponsor{i + 1}@example.com"
            )

            sponsor.organizations.add(
                organizations[i % 11]
            )

            sponsors.append(sponsor)

        # إنشاء 20 طلب كفالة
        requests = []

        for i in range(20):

            sponsor = sponsors[i]

            orphan = orphan_list[i]

            request = SponsorshipRequest.objects.create(
                organization=orphan.organization,
                orphan=orphan,
                sponsor=sponsor,
                applicant_name=sponsor.full_name,
                applicant_phone=sponsor.phone,
                applicant_email=sponsor.email or "",
                applicant_address="الخرطوم - السودان",
                monthly_amount=Decimal(
                    str(50000 + (i % 5) * 10000)
                ),
                preferred_age_min=6,
                preferred_age_max=18,
                preferred_gender="ANY",
                status="APPROVED" if i < 12 else "PENDING",
                notes="طلب كفالة تجريبي للعرض"
            )

            requests.append(request)

        # إنشاء 12 كفالة فعلية
        sponsorships = []

        for i in range(12):

            request = requests[i]

            sponsorship = Sponsorship.objects.create(
                organization=request.organization,
                sponsor=sponsors[i],
                orphan=request.orphan,
                request=request,
                monthly_amount=request.monthly_amount,
                start_date=today - timedelta(days=30 * (i + 1)),
                status="ACTIVE"
            )

            sponsorships.append(sponsorship)

        # إنشاء 12 دفعة تجريبية
        for i, sponsorship in enumerate(sponsorships):

            Payment.objects.create(
                organization=sponsorship.organization,
                sponsorship=sponsorship,
                amount=sponsorship.monthly_amount,
                payment_date=today - timedelta(days=i * 5),
                payment_method=(
                    "CASH" if i % 2 == 0 else "ELECTRONIC"
                ),
                status=(
                    "COMPLETED" if i % 3 != 0 else "PENDING"
                ),
                transaction_reference=(
                    f"AOUN-TEST-{i + 1:04d}"
                ),
                notes="دفعة تجريبية لمنصة عون"
            )

        self.stdout.write(
            self.style.SUCCESS(
                "\nتم تجهيز قاعدة بيانات عون بنجاح!"
            )
        )

        self.stdout.write("الجمعيات: 11")
        self.stdout.write("الأيتام: 165")
        self.stdout.write("أولياء الأمور: 165")
        self.stdout.write("الكفلاء: 20")
        self.stdout.write("الاحتياجات: 330")
        self.stdout.write("طلبات الكفالة: 20")
        self.stdout.write("الكفالات: 12")
        self.stdout.write("المدفوعات: 12")

