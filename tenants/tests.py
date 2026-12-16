
from django.test import TestCase, RequestFactory, Client, override_settings
from django.http import HttpResponse
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser

from organizations.models import Organization
from tenants.models import Tenant
from tenants.context import (
    get_current_tenant_id,
    set_current_tenant,
    reset_current_tenant,
    has_tenant_context,
)
from tenants.middleware import TenantMiddleware
from tenants.admin_middleware import AdminRoleMiddleware


User = get_user_model()


class TenantTestBase(TestCase):

    def setUp(self):
        self.organization1 = Organization.objects.create(
            name="جمعية اختبار عون 1",
            address="الخرطوم",
            phone="0900000001",
            email="tenant1@example.com",
        )

        self.organization2 = Organization.objects.create(
            name="جمعية اختبار عون 2",
            address="أم درمان",
            phone="0900000002",
            email="tenant2@example.com",
        )

        self.tenant1 = Tenant.objects.create(
            organization=self.organization1
        )

        self.tenant2 = Tenant.objects.create(
            organization=self.organization2
        )


class TenantModelTests(TenantTestBase):

    def test_tenant_is_linked_to_correct_organization(self):
        self.assertEqual(
            self.tenant1.organization_id,
            self.organization1.pk
        )

    def test_each_organization_has_separate_tenant(self):
        self.assertNotEqual(self.tenant1.pk, self.tenant2.pk)

    def test_one_organization_has_only_one_tenant(self):
        with self.assertRaises(Exception):
            Tenant.objects.create(organization=self.organization1)

    def test_tenant_is_active_by_default(self):
        self.assertTrue(self.tenant1.is_active)

    def test_tenant_can_be_deactivated(self):
        self.tenant1.is_active = False
        self.tenant1.save()
        self.tenant1.refresh_from_db()
        self.assertFalse(self.tenant1.is_active)


class TenantContextTests(TestCase):

    def test_context_is_empty_by_default(self):
        self.assertIsNone(get_current_tenant_id())
        self.assertFalse(has_tenant_context())

    def test_context_stores_tenant_id(self):
        token = set_current_tenant(15)
        try:
            self.assertEqual(get_current_tenant_id(), 15)
            self.assertTrue(has_tenant_context())
        finally:
            reset_current_tenant(token)

    def test_context_is_reset_after_request(self):
        token = set_current_tenant(20)
        self.assertEqual(get_current_tenant_id(), 20)
        reset_current_tenant(token)
        self.assertIsNone(get_current_tenant_id())

    def test_context_can_be_changed_and_restored(self):
        first_token = set_current_tenant(10)
        try:
            self.assertEqual(get_current_tenant_id(), 10)
            second_token = set_current_tenant(20)
            try:
                self.assertEqual(get_current_tenant_id(), 20)
            finally:
                reset_current_tenant(second_token)
            self.assertEqual(get_current_tenant_id(), 10)
        finally:
            reset_current_tenant(first_token)


class TenantMiddlewareTests(TenantTestBase):

    def setUp(self):
        super().setUp()
        self.factory = RequestFactory()

        self.employee1 = User.objects.create_user(
            username="tenant_employee_1",
            password="TestPassword123",
            role="MANAGER",
            organization=self.organization1,
        )

        self.employee2 = User.objects.create_user(
            username="tenant_employee_2",
            password="TestPassword123",
            role="ACCOUNTANT",
            organization=self.organization2,
        )

        self.admin = User.objects.create_user(
            username="platform_admin",
            password="TestPassword123",
            role="ADMIN",
        )

    def run_middleware(self, user):
        request = self.factory.get("/")
        request.user = user
        captured_tenant = {}

        def get_response(request):
            captured_tenant["id"] = get_current_tenant_id()
            return HttpResponse("OK")

        middleware = TenantMiddleware(get_response)
        response = middleware(request)
        return response, captured_tenant.get("id")

    def test_employee_gets_own_organization_tenant(self):
        response, tenant_id = self.run_middleware(self.employee1)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(tenant_id, self.tenant1.id)

    def test_second_employee_gets_second_tenant(self):
        response, tenant_id = self.run_middleware(self.employee2)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(tenant_id, self.tenant2.id)

    def test_admin_does_not_get_tenant_context(self):
        response, tenant_id = self.run_middleware(self.admin)
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(tenant_id)

    def test_anonymous_user_does_not_get_tenant_context(self):
        response, tenant_id = self.run_middleware(AnonymousUser())
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(tenant_id)

    def test_employee_without_organization_is_forbidden(self):
        employee = User.objects.create_user(
            username="employee_without_org",
            password="TestPassword123",
            role="MANAGER",
        )
        response, tenant_id = self.run_middleware(employee)
        self.assertEqual(response.status_code, 403)
        self.assertIsNone(tenant_id)

    def test_inactive_tenant_is_forbidden(self):
        self.tenant1.is_active = False
        self.tenant1.save()
        response, tenant_id = self.run_middleware(self.employee1)
        self.assertEqual(response.status_code, 403)
        self.assertIsNone(tenant_id)

    def test_suspended_organization_is_forbidden(self):
        self.organization1.status = "SUSPENDED"
        self.organization1.save(update_fields=["status"])

        response, tenant_id = self.run_middleware(self.employee1)

        self.assertEqual(response.status_code, 403)
        self.assertIsNone(tenant_id)

    def test_tenant_context_is_reset_after_request(self):
        self.run_middleware(self.employee1)
        self.assertIsNone(get_current_tenant_id())
        self.assertFalse(has_tenant_context())


class AdminRoleMiddlewareTests(TenantTestBase):

    def setUp(self):
        super().setUp()
        self.factory = RequestFactory()

        self.admin = User.objects.create_user(
            username="admin_test",
            password="TestPassword123",
            role="ADMIN",
        )

        self.manager = User.objects.create_user(
            username="manager_test",
            password="TestPassword123",
            role="MANAGER",
            organization=self.organization1,
        )

        self.employee = User.objects.create_user(
            username="employee_test",
            password="TestPassword123",
            role="ACCOUNTANT",
            organization=self.organization1,
        )

        self.sponsor = User.objects.create_user(
            username="sponsor_test",
            password="TestPassword123",
            role="SPONSOR",
        )

    def check_admin_access(self, user):
        request = self.factory.get("/admin/")
        request.user = user
        middleware = AdminRoleMiddleware(
            lambda request: HttpResponse("OK")
        )
        return middleware(request)

    def test_admin_can_access_admin_panel(self):
        response = self.check_admin_access(self.admin)
        self.assertEqual(response.status_code, 200)

    def test_manager_cannot_access_admin_panel(self):
        response = self.check_admin_access(self.manager)
        self.assertEqual(response.status_code, 403)

    def test_employee_cannot_access_admin_panel(self):
        response = self.check_admin_access(self.employee)
        self.assertEqual(response.status_code, 403)

    def test_sponsor_cannot_access_admin_panel(self):
        response = self.check_admin_access(self.sponsor)
        self.assertEqual(response.status_code, 403)


@override_settings(
    STORAGES={
        **__import__('django.conf').conf.settings.STORAGES,
        'staticfiles': {
            'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
        },
    }
)
class AdminIntegrationTests(TenantTestBase):

    def setUp(self):
        super().setUp()
        self.client = Client()

        self.admin = User.objects.create_user(
            username='real_admin_test',
            password='TestPassword123',
            role='ADMIN',
            is_staff=True,
            is_superuser=True,
        )

        self.manager = User.objects.create_user(
            username='real_manager_test',
            password='TestPassword123',
            role='MANAGER',
            organization=self.organization1,
            is_staff=True,
        )

        self.employee = User.objects.create_user(
            username='real_employee_test',
            password='TestPassword123',
            role='ACCOUNTANT',
            organization=self.organization1,
            is_staff=True,
        )

        self.sponsor = User.objects.create_user(
            username='real_sponsor_test',
            password='TestPassword123',
            role='SPONSOR',
            is_staff=True,
        )

    def test_platform_admin_can_access_admin(self):
        self.client.force_login(self.admin)
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 200)

    def test_manager_is_blocked_even_if_staff(self):
        self.client.force_login(self.manager)
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 403)

    def test_employee_is_blocked_even_if_staff(self):
        self.client.force_login(self.employee)
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 403)

    def test_sponsor_is_blocked_even_if_staff(self):
        self.client.force_login(self.sponsor)
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 403)

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 302)
