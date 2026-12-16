
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from organizations.models import Organization
from sponsors.models import Sponsor
from sponsors.views import get_sponsor_queryset
from tenants.models import Tenant


class SponsorTenantIsolationTests(TestCase):

    def setUp(self):
        self.org1 = Organization.objects.create(
            name="جمعية الكفلاء الأولى",
            address="الخرطوم",
            phone="0911111111",
            email="sponsor_org1@example.com",
        )

        self.org2 = Organization.objects.create(
            name="جمعية الكفلاء الثانية",
            address="أم درمان",
            phone="0922222222",
            email="sponsor_org2@example.com",
        )

        self.tenant1 = Tenant.objects.create(organization=self.org1)
        self.tenant2 = Tenant.objects.create(organization=self.org2)

        self.employee = User.objects.create_user(
            username="sponsor_staff_test",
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

        self.shared_sponsor = Sponsor.objects.create(
            organization=self.org2,
            full_name="كفيل مشترك",
            phone="0900000003",
        )
        self.shared_sponsor.organizations.add(self.org1)

        self.client.force_login(self.employee)

    def test_employee_sees_only_own_organization_sponsors(self):
        queryset = get_sponsor_queryset(
            type("Request", (), {"user": self.employee})()
        )

        self.assertTrue(queryset.filter(pk=self.sponsor1.pk).exists())
        self.assertFalse(queryset.filter(pk=self.sponsor2.pk).exists())

    def test_employee_can_see_shared_sponsor(self):
        queryset = get_sponsor_queryset(
            type("Request", (), {"user": self.employee})()
        )

        self.assertTrue(
            queryset.filter(pk=self.shared_sponsor.pk).exists()
        )

    def test_employee_cannot_open_other_organization_sponsor(self):
        response = self.client.get(
            reverse("sponsor_update", args=[self.sponsor2.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_employee_cannot_update_other_organization_sponsor(self):
        response = self.client.post(
            reverse("sponsor_update", args=[self.sponsor2.pk]),
            {
                "full_name": "اسم تم تغييره",
                "phone": "0900000002",
                "email": "",
            },
        )

        self.assertEqual(response.status_code, 404)

        self.sponsor2.refresh_from_db()
        self.assertEqual(self.sponsor2.full_name, "كفيل الجمعية الثانية")

    def test_employee_can_view_shared_sponsor_but_cannot_edit_it(self):
        response = self.client.get(
            reverse("sponsor_update", args=[self.shared_sponsor.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_employee_cannot_update_shared_sponsor_from_other_primary_org(self):
        response = self.client.post(
            reverse("sponsor_update", args=[self.shared_sponsor.pk]),
            {
                "full_name": "اسم معدل",
                "phone": "0900000003",
                "email": "",
            },
        )

        self.assertEqual(response.status_code, 404)

        self.shared_sponsor.refresh_from_db()
        self.assertEqual(self.shared_sponsor.full_name, "كفيل مشترك")
