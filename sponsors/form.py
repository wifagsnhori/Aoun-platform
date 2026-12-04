
from django import forms

from .models import Sponsor
from organizations.models import Organization


class SponsorForm(forms.ModelForm):

    class Meta:
        model = Sponsor

        fields = [
            'full_name',
            'phone',
            'email',
            'organization',
        ]

        labels = {
            'full_name': 'الاسم الكامل للكفيل',
            'phone': 'رقم الهاتف',
            'email': 'البريد الإلكتروني',
            'organization': 'الجمعية',
        }

        widgets = {
            'full_name': forms.TextInput(
                attrs={'placeholder': 'أدخل الاسم الكامل'}
            ),
            'phone': forms.TextInput(
                attrs={'placeholder': 'أدخل رقم الهاتف'}
            ),
            'email': forms.EmailInput(
                attrs={'placeholder': 'أدخل البريد الإلكتروني (اختياري)'}
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.user = user

        if user and user.role != 'ADMIN':

            self.fields['organization'].queryset = (
                Organization.objects.filter(
                    pk=user.organization_id
                )
            )

            self.fields['organization'].initial = (
                user.organization_id
            )

            self.fields['organization'].required = False

            self.fields['organization'].widget = forms.HiddenInput()

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '')
        return ''.join(phone.split())

    def clean(self):
        cleaned_data = super().clean()

        if self.user and self.user.role != 'ADMIN':

            if not self.user.organization_id:
                raise forms.ValidationError(
                    'حسابك غير مرتبط بجمعية.'
                )

            cleaned_data['organization'] = (
                self.user.organization
            )

        elif not cleaned_data.get('organization'):

            self.add_error(
                'organization',
                'يجب اختيار الجمعية.'
            )

        return cleaned_data