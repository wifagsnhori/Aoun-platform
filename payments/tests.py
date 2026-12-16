
from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from organizations.models import Organization
from orphans.models import Orphan
from sponsors.models import Sponsor
from sponsorships.models import Sponsorship
from payments.models import Payment
from payments.forms import PaymentForm
from payments.views import get_payment_queryset
from tenants.models import Tenant


class PaymentTenantIsolationTests(TestCase):

    def setUp(self):
        self.org1 = Organization.objects.create(
            name="جمعية المدفوعات الأولى",
            address="الخرطوم",
            phone="0911111111",
            email="payment_org1@example.com",
        )
        self.org2 = Organization.objects.create(
            name="جمعية المدفوعات الثانية",
            address="أم درمان",
            phone="0922222222",
            email="payment_org2@example.com",
        )

        self.tenant1 = Tenant.objects.create(organization=self.org1)
        self.tenant2 = Tenant.objects.create(organization=self.org2)

        self.accountant = User.objects.create_user(
            username="payment_accountant_test",
            password="TestPassword123",
            role="ACCOUNTANT",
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
            full_name="يتيم المدفوعات الأول",
            date_of_birth=date(2015, 1, 1),
            gender="MALE",
            guardian_name="ولي الأمر الأول",
            guardian_phone="0900000011",
            address="الخرطوم",
        )
        self.orphan2 = Orphan.objects.create(
            organization=self.org2,
            full_name="يتيم المدفوعات الثاني",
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

        self.payment1 = Payment.objects.create(
            organization=self.org1,
            sponsorship=self.sponsorship1,
            amount=Decimal("5000"),
            payment_date=date(2026, 1, 10),
            payment_method="CASH",
            status="COMPLETED",
        )
        self.payment2 = Payment.objects.create(
            organization=self.org2,
            sponsorship=self.sponsorship2,
            amount=Decimal("6000"),
            payment_date=date(2026, 1, 10),
            payment_method="ELECTRONIC",
            status="PENDING",
        )

        self.client.force_login(self.accountant)

    def test_accountant_queryset_contains_only_own_payments(self):
        queryset = get_payment_queryset(
            type("Request", (), {"user": self.accountant})()
        )

        self.assertTrue(queryset.filter(pk=self.payment1.pk).exists())
        self.assertFalse(queryset.filter(pk=self.payment2.pk).exists())

    def test_accountant_cannot_open_other_organization_payment(self):
        response = self.client.get(
            reverse("payment_update", args=[self.payment2.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_accountant_cannot_update_other_organization_payment(self):
        response = self.client.post(
            reverse("payment_update", args=[self.payment2.pk]),
            {
                "amount": "9000",
                "payment_date": "2026-01-10",
                "status": "COMPLETED",
                "notes": "محاولة تعديل",
            },
        )

        self.assertEqual(response.status_code, 404)

        self.payment2.refresh_from_db()
        self.assertEqual(self.payment2.amount, Decimal("6000"))
        self.assertEqual(self.payment2.status, "PENDING")

    def test_accountant_cannot_complete_other_organization_payment(self):
        response = self.client.post(
            reverse("payment_complete", args=[self.payment2.pk])
        )

        self.assertEqual(response.status_code, 404)

        self.payment2.refresh_from_db()
        self.assertEqual(self.payment2.status, "PENDING")

    def test_accountant_cannot_fail_other_organization_payment(self):
        response = self.client.post(
            reverse("payment_failed", args=[self.payment2.pk])
        )

        self.assertEqual(response.status_code, 404)

        self.payment2.refresh_from_db()
        self.assertEqual(self.payment2.status, "PENDING")

    def test_payment_form_shows_only_own_organization_sponsorships(self):
        form = PaymentForm(user=self.accountant)
        queryset = form.fields["sponsorship"].queryset

        self.assertTrue(queryset.filter(pk=self.sponsorship1.pk).exists())
        self.assertFalse(queryset.filter(pk=self.sponsorship2.pk).exists())

    def test_accountant_cannot_change_payment_status_through_update_form(self):
        response = self.client.post(
            reverse("payment_update", args=[self.payment1.pk]),
            {
                "amount": "7000",
                "payment_date": "2026-01-10",
                "status": "PENDING",
                "notes": "تعديل بيانات فقط",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.payment1.refresh_from_db()
        self.assertEqual(self.payment1.status, "COMPLETED")
        self.assertEqual(self.payment1.amount, Decimal("7000"))

    def test_accountant_can_edit_processed_payment_data(self):
        response = self.client.post(
            reverse("payment_update", args=[self.payment1.pk]),
            {
                "amount": "8000",
                "payment_date": "2026-01-15",
                "notes": "تم تعديل البيانات",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.payment1.refresh_from_db()
        self.assertEqual(self.payment1.amount, Decimal("8000"))
        self.assertEqual(self.payment1.status, "COMPLETED")
