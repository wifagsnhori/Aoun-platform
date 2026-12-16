
from datetime import date

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from organizations.models import Organization
from orphans.models import Orphan
from orphans.views import get_orphan_queryset
from tenants.models import Tenant


User = get_user_model()


class OrphanTenantIsolationTests(TestCase):

    def setUp(self):
        self.org1 = Organization.objects.create(
            name="جمعية الاختبار الأولى",
            address="الخرطوم",
            phone="0911111111",
            email="org1_orphan_test@example.com",
        )

        self.org2 = Organization.objects.create(
            name="جمعية الاختبار الثانية",
            address="أم درمان",
            phone="0922222222",
            email="org2_orphan_test@example.com",
        )

        # إنشاء مستأجر مستقل لكل جمعية.
        self.tenant1 = Tenant.objects.create(
            organization=self.org1
        )

        self.tenant2 = Tenant.objects.create(
            organization=self.org2
        )

        self.employee = User.objects.create_user(
            username="orphan_staff_isolation",
            password="TestPassword123",
            role="ORPHAN_STAFF",
            organization=self.org1,
        )

        self.orphan1 = Orphan.objects.create(
            organization=self.org1,
            full_name="يتيم الجمعية الأولى",
            date_of_birth=date(2015, 1, 1),
            gender="MALE",
            guardian_name="ولي الأمر الأول",
            guardian_phone="0900000001",
            address="الخرطوم",
        )

        self.orphan2 = Orphan.objects.create(
            organization=self.org2,
            full_name="يتيم الجمعية الثانية",
            date_of_birth=date(2016, 1, 1),
            gender="FEMALE",
            guardian_name="ولي الأمر الثاني",
            guardian_phone="0900000002",
            address="أم درمان",
        )

        self.client.force_login(self.employee)

    def test_employee_queryset_contains_only_own_orphans(self):
        queryset = get_orphan_queryset(
            type("Request", (), {"user": self.employee})()
        )

        self.assertTrue(
            queryset.filter(pk=self.orphan1.pk).exists()
        )

        self.assertFalse(
            queryset.filter(pk=self.orphan2.pk).exists()
        )

    def test_employee_cannot_open_other_organization_orphan_edit(self):
        response = self.client.get(
            reverse("orphan_update", args=[self.orphan2.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_employee_cannot_update_other_organization_orphan(self):
        response = self.client.post(
            reverse("orphan_update", args=[self.orphan2.pk]),
            {
                "full_name": "اسم تم تغييره",
                "date_of_birth": "2016-01-01",
                "gender": "FEMALE",
                "guardian_name": "ولي الأمر الثاني",
                "guardian_phone": "0900000002",
                "address": "أم درمان",
            },
        )

        self.assertEqual(response.status_code, 404)

        self.orphan2.refresh_from_db()

        self.assertEqual(
            self.orphan2.full_name,
            "يتيم الجمعية الثانية",
        )

    def test_employee_cannot_deactivate_other_organization_orphan(self):
        response = self.client.post(
            reverse("orphan_deactivate", args=[self.orphan2.pk])
        )

        self.assertEqual(response.status_code, 404)

        self.orphan2.refresh_from_db()

        self.assertEqual(self.orphan2.status, "ACTIVE")
