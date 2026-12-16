
from datetime import date

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from organizations.models import Organization
from orphans.models import Orphan
from sponsorship_request.models import SponsorshipRequest
from sponsorship_request.forms import SponsorshipRequestForm
from sponsorship_request.views import get_request_queryset
from tenants.models import Tenant


class SponsorshipRequestTenantIsolationTests(TestCase):

    def setUp(self):
        self.org1 = Organization.objects.create(
            name="جمعية الطلبات الأولى",
            address="الخرطوم",
            phone="0911111111",
            email="request_org1@example.com",
        )

        self.org2 = Organization.objects.create(
            name="جمعية الطلبات الثانية",
            address="أم درمان",
            phone="0922222222",
            email="request_org2@example.com",
        )

        self.tenant1 = Tenant.objects.create(
            organization=self.org1
        )

        self.tenant2 = Tenant.objects.create(
            organization=self.org2
        )

        self.employee = User.objects.create_user(
            username="request_staff_test",
            password="TestPassword123",
            role="SPONSORSHIP_Staff",
            organization=self.org1,
        )

        self.sponsor = User.objects.create_user(
            username="request_sponsor_test",
            password="TestPassword123",
            role="SPONSOR",
            phone="0900000099",
        )

        self.orphan1 = Orphan.objects.create(
            organization=self.org1,
            full_name="يتيم الطلب الأول",
            date_of_birth=date(2015, 1, 1),
            gender="MALE",
            guardian_name="ولي الأمر الأول",
            guardian_phone="0900000001",
            address="الخرطوم",
        )

        self.orphan2 = Orphan.objects.create(
            organization=self.org2,
            full_name="يتيم الطلب الثاني",
            date_of_birth=date(2016, 1, 1),
            gender="FEMALE",
            guardian_name="ولي الأمر الثاني",
            guardian_phone="0900000002",
            address="أم درمان",
        )

        self.request1 = SponsorshipRequest.objects.create(
            organization=self.org1,
            orphan=self.orphan1,
            applicant_name="مقدم الطلب الأول",
            applicant_phone="0900000011",
            monthly_amount=5000,
        )

        self.request2 = SponsorshipRequest.objects.create(
            organization=self.org2,
            orphan=self.orphan2,
            applicant_name="مقدم الطلب الثاني",
            applicant_phone="0900000022",
            monthly_amount=6000,
        )

        self.client.force_login(self.employee)

    def test_employee_queryset_contains_only_own_requests(self):
        queryset = get_request_queryset(
            type("Request", (), {"user": self.employee})()
        )

        self.assertTrue(
            queryset.filter(pk=self.request1.pk).exists()
        )

        self.assertFalse(
            queryset.filter(pk=self.request2.pk).exists()
        )

    def test_employee_cannot_open_other_organization_request(self):
        response = self.client.post(
            reverse(
                "request_update_status",
                args=[self.request2.pk, "APPROVED"]
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_employee_form_shows_only_own_organization_orphans(self):
        form = SponsorshipRequestForm(user=self.employee)

        orphan_queryset = form.fields["orphan"].queryset

        self.assertTrue(
            orphan_queryset.filter(pk=self.orphan1.pk).exists()
        )

        self.assertFalse(
            orphan_queryset.filter(pk=self.orphan2.pk).exists()
        )

    def test_employee_form_limits_organization_selection(self):
        form = SponsorshipRequestForm(user=self.employee)

        organization_queryset = form.fields["organization"].queryset

        self.assertTrue(
            organization_queryset.filter(pk=self.org1.pk).exists()
        )

        self.assertFalse(
            organization_queryset.filter(pk=self.org2.pk).exists()
        )

    def test_employee_ajax_matching_ignores_other_organization_parameter(self):
        response = self.client.get(
            reverse("matching_orphans"),
            {
                "monthly_amount": "5000",
                "organization": self.org2.pk,
            }
        )

        self.assertEqual(response.status_code, 200)

        results = response.json()["results"]
        result_ids = [item["id"] for item in results]

        self.assertIn(self.orphan1.pk, result_ids)
        self.assertNotIn(self.orphan2.pk, result_ids)

    def test_public_ajax_matching_returns_only_page_organization(self):
        self.client.logout()

        response = self.client.get(
            reverse(
                "public_matching_orphans",
                args=[self.org1.slug]
            ),
            {"monthly_amount": "5000"}
        )

        self.assertEqual(response.status_code, 200)

        results = response.json()["results"]
        result_ids = [item["id"] for item in results]

        self.assertIn(self.orphan1.pk, result_ids)
        self.assertNotIn(self.orphan2.pk, result_ids)

        for item in results:
            self.assertEqual(
                set(item.keys()),
                {"id", "label", "age", "gender", "organization"}
            )

    def test_employee_cannot_query_public_matching_for_other_org(self):
        response = self.client.get(
            reverse(
                "public_matching_orphans",
                args=[self.org2.slug]
            ),
            {"monthly_amount": "5000"}
        )

        self.assertEqual(response.status_code, 403)

    def test_guest_matching_requires_organization(self):
        self.client.logout()

        response = self.client.get(
            reverse("matching_orphans"),
            {"monthly_amount": "5000"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["results"], [])

    def test_sponsor_matching_requires_organization(self):
        self.client.force_login(self.sponsor)

        response = self.client.get(
            reverse("matching_orphans"),
            {"monthly_amount": "5000"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["results"], [])

    def test_sponsor_matching_returns_only_selected_organization(self):
        self.client.force_login(self.sponsor)

        response = self.client.get(
            reverse("matching_orphans"),
            {
                "monthly_amount": "5000",
                "organization": self.org2.pk,
            }
        )

        self.assertEqual(response.status_code, 200)

        results = response.json()["results"]
        result_ids = [item["id"] for item in results]

        self.assertNotIn(self.orphan1.pk, result_ids)

        for item in results:
            self.assertEqual(
                item["organization"],
                self.org2.name
            )
