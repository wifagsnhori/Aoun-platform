
from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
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
class OrganizationTenantIsolationTests(TestCase):

    def setUp(self):
        self.org1 = Organization.objects.create(
            name="جمعية الاختبار الأولى",
            address="الخرطوم",
            phone="0911111111",
            email="org_test1@example.com",
        )

        self.org2 = Organization.objects.create(
            name="جمعية الاختبار الثانية",
            address="أم درمان",
            phone="0922222222",
            email="org_test2@example.com",
        )

        Tenant.objects.create(organization=self.org1)
        Tenant.objects.create(organization=self.org2)

        self.admin = User.objects.create_user(
            username="org_test_admin",
            password="TestPassword123",
            role="ADMIN",
            organization=None,
        )

        self.manager1 = User.objects.create_user(
            username="org_test_manager1",
            password="TestPassword123",
            role="MANAGER",
            organization=self.org1,
        )

        self.manager2 = User.objects.create_user(
            username="org_test_manager2",
            password="TestPassword123",
            role="MANAGER",
            organization=self.org2,
        )

    # ==========================================
    # عزل قائمة الجمعيات
    # ==========================================

    def test_admin_can_see_all_organizations(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse("organization_list"))

        self.assertEqual(response.status_code, 200)

        organizations = response.context["organizations"]

        self.assertTrue(organizations.filter(pk=self.org1.pk).exists())
        self.assertTrue(organizations.filter(pk=self.org2.pk).exists())

    def test_manager_sees_only_own_organization(self):
        self.client.force_login(self.manager1)

        response = self.client.get(reverse("organization_list"))

        self.assertEqual(response.status_code, 200)

        organizations = response.context["organizations"]

        self.assertTrue(organizations.filter(pk=self.org1.pk).exists())
        self.assertFalse(organizations.filter(pk=self.org2.pk).exists())

    def test_manager_without_organization_sees_empty_list(self):
        manager = User.objects.create_user(
            username="org_manager_without_org",
            password="TestPassword123",
            role="MANAGER",
            organization=None,
        )

        self.client.force_login(manager)

        response = self.client.get(reverse("organization_list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["organizations"].count(), 0)

    # ==========================================
    # صلاحيات تعديل الجمعيات
    # ==========================================

    def test_manager_can_open_own_organization_update(self):
        self.client.force_login(self.manager1)

        response = self.client.get(
            reverse("organization_update", args=[self.org1.pk])
        )

        self.assertEqual(response.status_code, 200)

    def test_manager_cannot_open_other_organization_update(self):
        self.client.force_login(self.manager1)

        response = self.client.get(
            reverse("organization_update", args=[self.org2.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_manager_cannot_update_other_organization(self):
        self.client.force_login(self.manager1)

        response = self.client.post(
            reverse("organization_update", args=[self.org2.pk]),
            {
                "name": "تم تغيير الاسم",
                "address": "عنوان جديد",
                "phone": "0900000000",
                "email": "changed_org@example.com",
            },
        )

        self.assertEqual(response.status_code, 404)

        self.org2.refresh_from_db()
        self.assertEqual(self.org2.name, "جمعية الاختبار الثانية")

    def test_manager_cannot_create_organization(self):
        self.client.force_login(self.manager1)

        response = self.client.get(reverse("organization_create"))

        self.assertEqual(response.status_code, 403)

    def test_manager_cannot_suspend_organization(self):
        self.client.force_login(self.manager1)

        response = self.client.post(
            reverse("organization_suspend", args=[self.org1.pk])
        )

        self.assertEqual(response.status_code, 403)

        self.org1.refresh_from_db()
        self.assertEqual(self.org1.status, "ACTIVE")

    # ==========================================
    # صلاحيات مدير النظام
    # ==========================================

    def test_admin_can_open_any_organization_details(self):
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse("organization_detail", args=[self.org2.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["organization"].pk,
            self.org2.pk,
        )

    def test_admin_can_open_organization_creation(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse("organization_create"))

        self.assertEqual(response.status_code, 200)

    # ==========================================
    # الصفحة العامة
    # ==========================================

    def test_active_organization_public_page_is_accessible(self):
        response = self.client.get(
            reverse(
                "organization_public_page",
                args=[self.org1.slug],
            )
        )

        self.assertEqual(response.status_code, 200)

    def test_suspended_organization_public_page_is_not_accessible(self):
        self.org1.status = "SUSPENDED"
        self.org1.save(update_fields=["status"])

        response = self.client.get(
            reverse(
                "organization_public_page",
                args=[self.org1.slug],
            )
        )

        self.assertEqual(response.status_code, 404)
