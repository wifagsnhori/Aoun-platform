
from datetime import date
from unittest.mock import patch

from django.conf import settings
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model

from organizations.models import Organization
from orphans.models import Orphan
from sponsors.models import Sponsor
from orphan_needs.models import OrphanNeed
from tenants.models import Tenant

from dashboard.views import get_dashboard_data
from dashboard.ai.decision_support import generate_decisions


User = get_user_model()


class DashboardTenantIsolationTests(TestCase):

    def setUp(self):
        self.org1 = Organization.objects.create(
            name="جمعية لوحة التحكم الأولى",
            address="الخرطوم",
            phone="0911111111",
            email="dashboard_org1@example.com",
        )

        self.org2 = Organization.objects.create(
            name="جمعية لوحة التحكم الثانية",
            address="أم درمان",
            phone="0922222222",
            email="dashboard_org2@example.com",
        )

        self.employee = User.objects.create_user(
            username="dashboard_tenant_employee",
            password="TestPassword123",
            role="MANAGER",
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

        self.sponsor1 = Sponsor.objects.create(
            organization=self.org1,
            full_name="كفيل الجمعية الأولى",
            phone="0900000003",
        )

        self.sponsor2 = Sponsor.objects.create(
            organization=self.org2,
            full_name="كفيل الجمعية الثانية",
            phone="0900000004",
        )

        self.shared_sponsor = Sponsor.objects.create(
            organization=self.org2,
            full_name="كفيل مشترك",
            phone="0900000005",
        )

        self.shared_sponsor.organizations.add(self.org1)

        self.request = type(
            "Request",
            (),
            {"user": self.employee},
        )()

    def test_dashboard_contains_only_own_organization_data(self):
        data = get_dashboard_data(self.request)

        self.assertTrue(
            data["orphans"].filter(pk=self.orphan1.pk).exists()
        )

        self.assertFalse(
            data["orphans"].filter(pk=self.orphan2.pk).exists()
        )

        self.assertTrue(
            data["sponsors"].filter(pk=self.sponsor1.pk).exists()
        )

        self.assertFalse(
            data["sponsors"].filter(pk=self.sponsor2.pk).exists()
        )

    def test_dashboard_includes_shared_sponsors(self):
        data = get_dashboard_data(self.request)

        self.assertTrue(
            data["sponsors"].filter(
                pk=self.shared_sponsor.pk
            ).exists()
        )

    def test_decision_support_excludes_other_organization_orphans(self):
        OrphanNeed.objects.create(
            orphan=self.orphan1,
            category="HEALTH",
            description="احتياج صحي للجمعية الأولى",
            status="PENDING",
        )

        OrphanNeed.objects.create(
            orphan=self.orphan2,
            category="HEALTH",
            description="احتياج صحي للجمعية الثانية",
            status="PENDING",
        )

        decisions = generate_decisions(self.org1)

        pending_needs_decision = next(
            (
                item for item in decisions
                if item["title"] == "الاحتياجات المعلقة"
            ),
            None,
        )

        self.assertIsNotNone(pending_needs_decision)
        self.assertEqual(pending_needs_decision["value"], 1)

    def test_decision_support_includes_shared_sponsors(self):
        decisions = generate_decisions(self.org1)

        inactive_decision = next(
            (
                item for item in decisions
                if item["title"] == "الكفلاء غير النشطين"
            ),
            None,
        )

        self.assertIsNotNone(inactive_decision)
        self.assertEqual(inactive_decision["value"], 2)


@override_settings(
    STORAGES={
        **settings.STORAGES,
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class AIAnalysisAccessTests(TestCase):

    def setUp(self):
        self.org1 = Organization.objects.create(
            name="جمعية اختبار التحليل الأولى",
            address="الخرطوم",
            phone="0911111111",
            email="ai_org1@example.com",
        )

        self.org2 = Organization.objects.create(
            name="جمعية اختبار التحليل الثانية",
            address="أم درمان",
            phone="0922222222",
            email="ai_org2@example.com",
        )

        # إنشاء Tenant لكل جمعية حتى يمر TenantMiddleware
        self.tenant1 = Tenant.objects.create(
            organization=self.org1
        )
        self.tenant2 = Tenant.objects.create(
            organization=self.org2
        )

        self.manager = User.objects.create_user(
            username="ai_test_manager",
            password="TestPassword123",
            role="MANAGER",
            organization=self.org1,
        )

        self.admin = User.objects.create_user(
            username="ai_test_admin",
            password="TestPassword123",
            role="ADMIN",
            organization=None,
        )

        self.sponsor = User.objects.create_user(
            username="ai_test_sponsor",
            password="TestPassword123",
            role="SPONSOR",
            organization=None,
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

    def test_anonymous_user_cannot_access_ai_analysis(self):
        response = self.client.get("/ai-analysis/")
        self.assertEqual(response.status_code, 302)

    def test_sponsor_cannot_access_ai_analysis(self):
        self.client.force_login(self.sponsor)
        response = self.client.get("/ai-analysis/")
        self.assertEqual(response.status_code, 403)

    def test_manager_can_access_ai_analysis(self):
        self.client.force_login(self.manager)
        response = self.client.get("/ai-analysis/")
        self.assertEqual(response.status_code, 200)

    def test_admin_can_access_ai_analysis(self):
        self.client.force_login(self.admin)
        response = self.client.get("/ai-analysis/")
        self.assertEqual(response.status_code, 200)

    def test_manager_analysis_uses_only_own_organization(self):
        self.client.force_login(self.manager)

        empty_results = {
            "ml_orphan_display": [],
            "ml_needs_display": [],
            "ml_sponsor_display": [],
            "ml_matching_display": [],
        }

        with patch(
            "dashboard.views.train_orphan_model",
            return_value=None
        ), patch(
            "dashboard.views.train_needs_model",
            return_value=None
        ), patch(
            "dashboard.views.train_sponsor_model",
            return_value=None
        ), patch(
            "dashboard.views.train_matching_model",
            return_value=None
        ), patch(
            "dashboard.views.run_ai_analysis",
            return_value=empty_results
        ) as analysis_mock:

            response = self.client.post(
                "/ai-analysis/",
                {"run_analysis": "1"}
            )

        self.assertEqual(response.status_code, 302)
        analysis_mock.assert_called_once()

        organization, orphans, sponsors, sponsorships = (
            analysis_mock.call_args.args
        )

        self.assertEqual(organization, self.org1)

        self.assertTrue(
            orphans.filter(pk=self.orphan1.pk).exists()
        )

        self.assertFalse(
            orphans.filter(pk=self.orphan2.pk).exists()
        )
