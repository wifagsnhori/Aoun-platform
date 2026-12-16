
from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from accounts.forms import (
    EmployeeCreateForm,
    UserCreateForm,
    UserUpdateForm,
)
from organizations.models import Organization
from tenants.models import Tenant


@override_settings(
    STORAGES={
        **settings.STORAGES,
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class EmployeeTenantIsolationTests(TestCase):

    def setUp(self):
        self.org1 = Organization.objects.create(
            name="جمعية الموظفين الأولى",
            address="الخرطوم",
            phone="0911111111",
            email="employees_org1@example.com",
        )

        self.org2 = Organization.objects.create(
            name="جمعية الموظفين الثانية",
            address="أم درمان",
            phone="0922222222",
            email="employees_org2@example.com",
        )

        # إنشاء مستأجر نشط لكل جمعية
        self.tenant1 = Tenant.objects.create(organization=self.org1)
        self.tenant2 = Tenant.objects.create(organization=self.org2)

        self.manager = User.objects.create_user(
            username="employees_manager_test",
            password="TestPassword123",
            role="MANAGER",
            organization=self.org1,
        )

        self.employee1 = User.objects.create_user(
            username="employees_org1_staff",
            password="TestPassword123",
            role="ORPHAN_STAFF",
            organization=self.org1,
        )

        self.employee2 = User.objects.create_user(
            username="employees_org2_staff",
            password="TestPassword123",
            role="ACCOUNTANT",
            organization=self.org2,
        )

        self.client.force_login(self.manager)

    # ==========================================
    # اختبارات عزل الموظفين
    # ==========================================

    def test_manager_employee_list_shows_only_own_employees(self):
        response = self.client.get(reverse("employee_list"))

        self.assertEqual(response.status_code, 200)

        employees = response.context["employees"]

        self.assertTrue(
            employees.filter(pk=self.employee1.pk).exists()
        )

        self.assertFalse(
            employees.filter(pk=self.employee2.pk).exists()
        )

    def test_manager_cannot_open_other_organization_employee(self):
        response = self.client.get(
            reverse("employee_update", args=[self.employee2.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_manager_cannot_update_other_organization_employee(self):
        response = self.client.post(
            reverse("employee_update", args=[self.employee2.pk]),
            {
                "first_name": "اسم جديد",
                "last_name": "موظف",
                "email": "",
                "phone": "0900000000",
                "role": "ACCOUNTANT",
                "is_active": "True",
            },
        )

        self.assertEqual(response.status_code, 404)

        self.employee2.refresh_from_db()

        self.assertNotEqual(self.employee2.first_name, "اسم جديد")
        self.assertEqual(self.employee2.organization_id, self.org2.pk)

    def test_manager_cannot_deactivate_other_organization_employee(self):
        response = self.client.post(
            reverse("employee_toggle_active", args=[self.employee2.pk])
        )

        self.assertEqual(response.status_code, 404)

        self.employee2.refresh_from_db()

        self.assertTrue(self.employee2.is_active)

    def test_manager_cannot_access_platform_user_management(self):
        response = self.client.get(reverse("user_list"))

        self.assertEqual(response.status_code, 403)

    def test_employee_creation_form_does_not_allow_privileged_roles(self):
        form = EmployeeCreateForm()

        allowed_roles = [
            value for value, label in form.fields["role"].choices
        ]

        self.assertIn("ORPHAN_STAFF", allowed_roles)
        self.assertIn("SPONSORSHIP_Staff", allowed_roles)
        self.assertIn("ACCOUNTANT", allowed_roles)

        self.assertNotIn("ADMIN", allowed_roles)
        self.assertNotIn("MANAGER", allowed_roles)
        self.assertNotIn("SPONSOR", allowed_roles)

    # ==========================================
    # اختبارات إنشاء وتعديل حسابات النظام
    # ==========================================

    def test_admin_creation_removes_organization(self):
        form = UserCreateForm(data={
            "username": "new_platform_admin",
            "first_name": "مدير",
            "last_name": "النظام",
            "email": "admin_test@example.com",
            "phone": "0900000001",
            "role": "ADMIN",
            "organization": self.org1.pk,
            "is_active": "True",
            "password1": "StrongPass123!A",
            "password2": "StrongPass123!A",
        })

        self.assertTrue(form.is_valid(), form.errors)

        admin_user = form.save()

        self.assertEqual(admin_user.role, "ADMIN")
        self.assertIsNone(admin_user.organization_id)

    def test_admin_can_be_created_without_organization(self):
        form = UserCreateForm(data={
            "username": "admin_without_org",
            "first_name": "مدير",
            "last_name": "النظام",
            "email": "admin_no_org@example.com",
            "phone": "0900000002",
            "role": "ADMIN",
            "organization": "",
            "is_active": "True",
            "password1": "StrongPass123!A",
            "password2": "StrongPass123!A",
        })

        self.assertTrue(form.is_valid(), form.errors)

        admin_user = form.save()

        self.assertIsNone(admin_user.organization_id)

    def test_employee_creation_requires_organization(self):
        form = UserCreateForm(data={
            "username": "staff_without_org",
            "first_name": "موظف",
            "last_name": "تجريبي",
            "email": "staff_no_org@example.com",
            "phone": "0900000003",
            "role": "ORPHAN_STAFF",
            "organization": "",
            "is_active": "True",
            "password1": "StrongPass123!A",
            "password2": "StrongPass123!A",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("__all__", form.errors)

    def test_changing_employee_to_admin_removes_old_organization(self):
        form = UserUpdateForm(
            data={
                "first_name": "موظف",
                "last_name": "تجريبي",
                "email": "",
                "phone": "0900000004",
                "role": "ADMIN",
                "organization": self.org1.pk,
                "is_active": "True",
            },
            instance=self.employee1,
        )

        self.assertTrue(form.is_valid(), form.errors)

        updated_user = form.save()

        self.assertEqual(updated_user.role, "ADMIN")
        self.assertIsNone(updated_user.organization_id)

    def test_changing_admin_to_employee_requires_organization(self):
        admin_user = User.objects.create_user(
            username="admin_to_staff_test",
            password="TestPassword123",
            role="ADMIN",
            organization=None,
        )

        form = UserUpdateForm(
            data={
                "first_name": "مدير",
                "last_name": "النظام",
                "email": "",
                "phone": "0900000005",
                "role": "ORPHAN_STAFF",
                "organization": "",
                "is_active": "True",
            },
            instance=admin_user,
        )

        self.assertFalse(form.is_valid())
        self.assertIn("__all__", form.errors)
