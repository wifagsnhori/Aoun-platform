
from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from accounts.forms import EmployeeCreateForm
from organizations.models import Organization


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

    def test_manager_employee_list_shows_only_own_employees(self):
        response = self.client.get(
            reverse("employee_list")
        )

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
            reverse(
                "employee_update",
                args=[self.employee2.pk]
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_manager_cannot_update_other_organization_employee(self):
        response = self.client.post(
            reverse(
                "employee_update",
                args=[self.employee2.pk]
            ),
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

        self.assertNotEqual(
            self.employee2.first_name,
            "اسم جديد",
        )

        self.assertEqual(
            self.employee2.organization_id,
            self.org2.pk,
        )

    def test_manager_cannot_deactivate_other_organization_employee(self):
        response = self.client.post(
            reverse(
                "employee_toggle_active",
                args=[self.employee2.pk]
            )
        )

        self.assertEqual(response.status_code, 404)

        self.employee2.refresh_from_db()

        self.assertTrue(self.employee2.is_active)

    def test_manager_cannot_access_platform_user_management(self):
        response = self.client.get(
            reverse("user_list")
        )

        self.assertEqual(response.status_code, 403)

    def test_employee_creation_form_does_not_allow_privileged_roles(self):
        form = EmployeeCreateForm()

        allowed_roles = [
            value
            for value, label in form.fields["role"].choices
        ]

        self.assertIn("ORPHAN_STAFF", allowed_roles)
        self.assertIn("SPONSORSHIP_Staff", allowed_roles)
        self.assertIn("ACCOUNTANT", allowed_roles)

        self.assertNotIn("ADMIN", allowed_roles)
        self.assertNotIn("MANAGER", allowed_roles)
        self.assertNotIn("SPONSOR", allowed_roles)
