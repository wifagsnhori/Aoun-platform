from django.test import TestCase

from organizations.models import Organization
from tenants.models import Tenant


class TenantModelTests(TestCase):

    def setUp(self):
        self.organization = Organization.objects.create(
            name="جمعية اختبار عون",
            address="الخرطوم",
            phone="0900000000",
            email="test-tenant@example.com",
        )

    def test_tenant_is_created_for_organization(self):
        tenant = Tenant.objects.create(
            organization=self.organization
        )

        self.assertEqual(
            tenant.organization_id,
            self.organization.id
        )

    def test_one_organization_has_one_tenant(self):
        Tenant.objects.create(
            organization=self.organization
        )

        with self.assertRaises(Exception):
            Tenant.objects.create(
                organization=self.organization
            )

    def test_tenant_is_active_by_default(self):
        tenant = Tenant.objects.create(
            organization=self.organization
        )

        self.assertTrue(tenant.is_active)