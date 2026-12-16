
from datetime import date

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

from organizations.models import Organization
from orphans.models import Orphan
from orphan_needs.models import OrphanNeed
from orphan_needs.forms import OrphanNeedForm, OrphanNeedUpdateForm


User = get_user_model()


class OrphanNeedTenantIsolationTests(TestCase):

    def setUp(self):
        self.org1 = Organization.objects.create(
            name="جمعية الاختبار الأولى",
            address="الخرطوم",
            phone="0911111111",
            email="org1_test@example.com",
        )

        self.org2 = Organization.objects.create(
            name="جمعية الاختبار الثانية",
            address="أم درمان",
            phone="0922222222",
            email="org2_test@example.com",
        )

        self.employee = User.objects.create_user(
            username="orphan_employee_test",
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

        self.need1 = OrphanNeed.objects.create(
            orphan=self.orphan1,
            category="EDUCATION",
            description="احتياج تعليمي",
            estimated_cost=1000,
        )

        self.need2 = OrphanNeed.objects.create(
            orphan=self.orphan2,
            category="HEALTH",
            description="احتياج صحي",
            estimated_cost=2000,
        )

    def test_employee_sees_only_own_orphans(self):
        form = OrphanNeedForm(user=self.employee)

        orphan_ids = list(
            form.fields["orphan"].queryset.values_list(
                "id", flat=True
            )
        )

        self.assertIn(self.orphan1.id, orphan_ids)
        self.assertNotIn(self.orphan2.id, orphan_ids)

    def test_employee_cannot_submit_other_organization_orphan(self):
        form = OrphanNeedForm(
            data={
                "orphan": self.orphan2.id,
                "category": "EDUCATION",
                "description": "احتياج تعليمي",
                "estimated_cost": "1000",
            },
            user=self.employee,
        )

        self.assertFalse(form.is_valid())

    def test_employee_can_submit_own_organization_orphan(self):
        form = OrphanNeedForm(
            data={
                "orphan": self.orphan1.id,
                "category": "EDUCATION",
                "description": "احتياج تعليمي",
                "estimated_cost": "1000",
            },
            user=self.employee,
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_employee_without_organization_sees_no_orphans(self):
        employee = User.objects.create_user(
            username="employee_without_org_test",
            password="TestPassword123",
            role="ORPHAN_STAFF",
        )

        form = OrphanNeedForm(user=employee)

        self.assertFalse(
            form.fields["orphan"].queryset.exists()
        )

    def test_admin_can_select_orphans_from_all_organizations(self):
        admin = User.objects.create_user(
            username="admin_tenant_test",
            password="TestPassword123",
            role="ADMIN",
        )

        form = OrphanNeedForm(user=admin)

        orphan_ids = list(
            form.fields["orphan"].queryset.values_list(
                "id", flat=True
            )
        )

        self.assertIn(self.orphan1.id, orphan_ids)
        self.assertIn(self.orphan2.id, orphan_ids)

    def test_employee_cannot_access_other_organization_need_update(self):
        self.client.force_login(self.employee)

        response = self.client.get(
            reverse(
                "need_update",
                kwargs={"pk": self.need2.id}
            )
        )

        self.assertIn(response.status_code, [403, 404])

    def test_update_form_does_not_allow_status_change(self):
        form = OrphanNeedUpdateForm(
            data={
                "orphan": self.orphan1.id,
                "category": "EDUCATION",
                "description": "تعديل وصف الاحتياج",
                "estimated_cost": "1500",
                "status": "PROVIDED",
            },
            instance=self.need1,
            user=self.employee,
        )

        self.assertTrue(form.is_valid(), form.errors)
        self.assertNotIn("status", form.fields)

        updated_need = form.save()

        self.assertEqual(updated_need.status, "PENDING")
