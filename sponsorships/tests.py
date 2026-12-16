
from datetime import date

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from organizations.models import Organization
from orphans.models import Orphan
from sponsors.models import Sponsor
from sponsorships.models import Sponsorship
from sponsorships.views import get_sponsorship_queryset
from tenants.models import Tenant


class SponsorshipTenantIsolationTests(TestCase):

    def setUp(self):
        self.org1 = Organization.objects.create(
            name="جمعية الكفالات الأولى",
            address="الخرطوم",
            phone="0911111111",
            email="sponsorship_org1@example.com",
        )

        self.org2 = Organization.objects.create(
            name="جمعية الكفالات الثانية",
            address="أم درمان",
            phone="0922222222",
            email="sponsorship_org2@example.com",
        )

        # إنشاء مستأجر مستقل لكل جمعية
        self.tenant1 = Tenant.objects.create(
            organization=self.org1
        )

        self.tenant2 = Tenant.objects.create(
            organization=self.org2
        )

        self.employee = User.objects.create_user(
            username="sponsorship_staff_test",
            password="TestPassword123",
            role="SPONSORSHIP_Staff",
            organization=self.org1,
        )

        self.sponsor1 = Sponsor.objects.create(
            organization=self.org1,
            full_name="كفيل الجمعية الأولى",
            phone="0900000001",
        )

        self.sponsor2 = Sponsor.objects.create(
            organization=self.org2,
            full_name="كفيل الجمعية الثانية",
            phone="0900000002",
        )

        self.orphan1 = Orphan.objects.create(
            organization=self.org1,
            full_name="يتيم الكفالة الأولى",
            date_of_birth=date(2015, 1, 1),
            gender="MALE",
            guardian_name="ولي الأمر الأول",
            guardian_phone="0900000011",
            address="الخرطوم",
        )

        self.orphan2 = Orphan.objects.create(
            organization=self.org2,
            full_name="يتيم الكفالة الثانية",
            date_of_birth=date(2016, 1, 1),
            gender="FEMALE",
            guardian_name="ولي الأمر الثاني",
            guardian_phone="0900000022",
            address="أم درمان",
        )

        self.sponsorship1 = Sponsorship.objects.create(
            organization=self.org1,
            sponsor=self.sponsor1,
            orphan=self.orphan1,
            monthly_amount=5000,
            start_date=date(2026, 1, 1),
            status="ACTIVE",
        )

        self.sponsorship2 = Sponsorship.objects.create(
            organization=self.org2,
            sponsor=self.sponsor2,
            orphan=self.orphan2,
            monthly_amount=6000,
            start_date=date(2026, 1, 1),
            status="ACTIVE",
        )

        self.client.force_login(self.employee)

    def test_employee_queryset_contains_only_own_sponsorships(self):
        queryset = get_sponsorship_queryset(
            type("Request", (), {"user": self.employee})()
        )

        self.assertTrue(
            queryset.filter(pk=self.sponsorship1.pk).exists()
        )

        self.assertFalse(
            queryset.filter(pk=self.sponsorship2.pk).exists()
        )

    def test_employee_cannot_open_other_organization_sponsorship(self):
        response = self.client.get(
            reverse(
                "sponsorship_update",
                args=[self.sponsorship2.pk]
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_employee_cannot_update_other_organization_sponsorship(self):
        response = self.client.post(
            reverse(
                "sponsorship_update",
                args=[self.sponsorship2.pk]
            ),
            {
                "monthly_amount": "9000",
                "start_date": "2026-01-01",
                "end_date": "",
                "status": "ACTIVE",
            },
        )

        self.assertEqual(response.status_code, 404)

        self.sponsorship2.refresh_from_db()

        self.assertEqual(
            self.sponsorship2.monthly_amount,
            6000,
        )

    def test_employee_cannot_end_other_organization_sponsorship(self):
        response = self.client.post(
            reverse(
                "sponsorship_end",
                args=[self.sponsorship2.pk]
            )
        )

        self.assertEqual(response.status_code, 404)

        self.sponsorship2.refresh_from_db()

        self.assertEqual(
            self.sponsorship2.status,
            "ACTIVE"
        )

    def test_employee_cannot_suspend_other_organization_sponsorship(self):
        response = self.client.post(
            reverse(
                "sponsorship_suspend",
                args=[self.sponsorship2.pk]
            )
        )

        self.assertEqual(response.status_code, 404)

        self.sponsorship2.refresh_from_db()

        self.assertEqual(
            self.sponsorship2.status,
            "ACTIVE"
        )
