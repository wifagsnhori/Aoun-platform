
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from organizations.models import Organization
from notifications.models import Notification
from notifications.forms import NotificationForm
from notifications.views import get_notification_queryset


class NotificationTenantIsolationTests(TestCase):

    def setUp(self):
        self.org1 = Organization.objects.create(
            name="جمعية الإشعارات الأولى",
            address="الخرطوم",
            phone="0911111111",
            email="notification_org1@example.com",
        )

        self.org2 = Organization.objects.create(
            name="جمعية الإشعارات الثانية",
            address="أم درمان",
            phone="0922222222",
            email="notification_org2@example.com",
        )

        self.manager = User.objects.create_user(
            username="notification_manager",
            password="TestPassword123",
            role="MANAGER",
            organization=self.org1,
        )

        self.employee1 = User.objects.create_user(
            username="notification_employee1",
            password="TestPassword123",
            role="ORPHAN_STAFF",
            organization=self.org1,
        )

        self.employee2 = User.objects.create_user(
            username="notification_employee2",
            password="TestPassword123",
            role="ACCOUNTANT",
            organization=self.org1,
        )

        self.outsider = User.objects.create_user(
            username="notification_outsider",
            password="TestPassword123",
            role="ORPHAN_STAFF",
            organization=self.org2,
        )

        self.manager_notification = Notification.objects.create(
            user=self.manager,
            title="إشعار المدير",
            message="إشعار خاص بالمدير",
            notification_type="GENERAL",
        )

        self.outsider_notification = Notification.objects.create(
            user=self.outsider,
            title="إشعار الجمعية الثانية",
            message="إشعار خاص بالجمعية الثانية",
            notification_type="GENERAL",
        )

    def test_user_queryset_contains_only_own_notifications(self):
        queryset = get_notification_queryset(
            type("Request", (), {"user": self.manager})()
        )

        self.assertTrue(
            queryset.filter(pk=self.manager_notification.pk).exists()
        )

        self.assertFalse(
            queryset.filter(pk=self.outsider_notification.pk).exists()
        )

    def test_user_cannot_read_other_user_notification(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse(
                "notification_mark_read",
                args=[self.outsider_notification.pk],
            )
        )

        self.assertEqual(response.status_code, 404)

        self.outsider_notification.refresh_from_db()
        self.assertFalse(self.outsider_notification.is_read)

    def test_user_cannot_delete_other_user_notification(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse(
                "notification_delete",
                args=[self.outsider_notification.pk],
            )
        )

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            Notification.objects.filter(
                pk=self.outsider_notification.pk
            ).exists()
        )

    def test_user_can_mark_own_notification_as_read(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse(
                "notification_mark_read",
                args=[self.manager_notification.pk],
            )
        )

        self.assertEqual(response.status_code, 302)

        self.manager_notification.refresh_from_db()
        self.assertTrue(self.manager_notification.is_read)

    def test_user_can_delete_own_notification(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse(
                "notification_delete",
                args=[self.manager_notification.pk],
            )
        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(
            Notification.objects.filter(
                pk=self.manager_notification.pk
            ).exists()
        )

    def test_manager_form_shows_only_own_organization_employees(self):
        form = NotificationForm(user=self.manager)
        queryset = form.fields["user"].queryset

        self.assertTrue(
            queryset.filter(pk=self.employee1.pk).exists()
        )

        self.assertTrue(
            queryset.filter(pk=self.employee2.pk).exists()
        )

        self.assertFalse(
            queryset.filter(pk=self.outsider.pk).exists()
        )

    def test_manager_can_send_to_all_own_organization_employees(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse("notification_create"),
            {
                "recipient_scope": "ALL",
                "title": "إشعار موظفي الجمعية",
                "message": "يرجى متابعة العمل.",
                "notification_type": "GENERAL",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            Notification.objects.filter(
                user=self.employee1,
                title="إشعار موظفي الجمعية",
            ).exists()
        )

        self.assertTrue(
            Notification.objects.filter(
                user=self.employee2,
                title="إشعار موظفي الجمعية",
            ).exists()
        )

        self.assertFalse(
            Notification.objects.filter(
                user=self.outsider,
                title="إشعار موظفي الجمعية",
            ).exists()
        )

    def test_manager_cannot_send_to_employee_in_another_organization(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse("notification_create"),
            {
                "recipient_scope": "SINGLE",
                "user": self.outsider.pk,
                "title": "محاولة إرسال خارج الجمعية",
                "message": "اختبار العزل.",
                "notification_type": "GENERAL",
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            Notification.objects.filter(
                title="محاولة إرسال خارج الجمعية"
            ).exists()
        )
