from django import forms
from .models import Notification
from accounts.models import User


class NotificationForm(forms.ModelForm):

    recipient_scope = forms.ChoiceField(
        label='جهة الإرسال',
        choices=[],
        initial='SINGLE',
        widget=forms.Select()
    )

    class Meta:
        model = Notification

        fields = [
            'user',
            'title',
            'message',
            'notification_type',
        ]

        labels = {
            'user': 'المستلم',
            'title': 'عنوان الإشعار',
            'message': 'نص الإشعار',
            'notification_type': 'نوع الإشعار',
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['user'].required = False

        if user and user.role == 'ADMIN':

            self.fields['recipient_scope'].choices = [
                ('SINGLE', 'مستخدم محدد'),
                ('ALL_PLATFORM', 'جميع مستخدمي المنصة'),
                ('ALL_MANAGERS', 'جميع مديري الجمعيات'),
            ]

            self.fields['user'].queryset = User.objects.filter(
                is_active=True
            ).exclude(
                pk=user.pk
            )

        elif user and user.role == 'MANAGER':

            self.fields['recipient_scope'].choices = [
                ('SINGLE', 'موظف محدد'),
                ('ALL', 'جميع موظفي الجمعية'),
            ]

            self.fields['user'].queryset = User.objects.filter(
                organization_id=user.organization_id,
                role__in=[
                    'ORPHAN_STAFF',
                    'SPONSORSHIP_Staff',
                    'ACCOUNTANT',
                ],
                is_active=True
            )

        else:
            self.fields['user'].queryset = User.objects.none()

    def clean(self):

        cleaned_data = super().clean()

        scope = cleaned_data.get('recipient_scope')
        recipient = cleaned_data.get('user')

        if scope == 'SINGLE' and not recipient:
            self.add_error(
                'user',
                'يرجى اختيار المستلم.'
            )

        return cleaned_data