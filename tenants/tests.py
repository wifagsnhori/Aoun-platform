
from django.test import TestCase

from organizations.models import Organization
from tenants.models import Tenant
from tenants.context import (
    get_current_tenant_id,
    set_current_tenant,
    reset_current_tenant,
    has_tenant_context,
)


class TenantModelTests(TestCase):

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

    def test_tenant_is_linked_to_correct_organization(self):
        self.assertEqual(
            self.tenant1.organization_id,
            self.organization1.pk
        )

    def test_each_organization_has_separate_tenant(self):
        self.assertNotEqual(
            self.tenant1.pk,
            self.tenant2.pk
        )

    def test_one_organization_has_only_one_tenant(self):
        with self.assertRaises(Exception):
            Tenant.objects.create(
                organization=self.organization1
            )

    def test_tenant_is_active_by_default(self):
        self.assertTrue(self.tenant1.is_active)

    def test_tenant_can_be_deactivated(self):
        self.tenant1.is_active = False
        self.tenant1.save()

        self.tenant1.refresh_from_db()

        self.assertFalse(self.tenant1.is_active)


class TenantContextTests(TestCase):

    def test_context_is_empty_by_default(self):
        self.assertIsNone(
            get_current_tenant_id()
        )

        self.assertFalse(
            has_tenant_context()
        )

    def test_context_stores_tenant_id(self):
        token = set_current_tenant(15)

        try:
            self.assertEqual(
                get_current_tenant_id(),
                15
            )

            self.assertTrue(
                has_tenant_context()
            )

        finally:
            reset_current_tenant(token)

    def test_context_is_reset_after_request(self):
        token = set_current_tenant(20)

        self.assertEqual(
            get_current_tenant_id(),
            20
        )

        reset_current_tenant(token)

        self.assertIsNone(
            get_current_tenant_id()
        )

    def test_context_can_be_changed_and_restored(self):
        first_token = set_current_tenant(10)

        try:
            self.assertEqual(
                get_current_tenant_id(),
                10
            )

            second_token = set_current_tenant(20)

            try:
                self.assertEqual(
                    get_current_tenant_id(),
                    20
                )

            finally:
                reset_current_tenant(second_token)

            self.assertEqual(
                get_current_tenant_id(),
                10
            )

        finally:
            reset_current_tenant(first_token)
