

from django import forms
from .models import Orphan
from organizations.models import Organization


class OrphanForm(forms.ModelForm):

    class Meta:
        model = Orphan
        fields = [
            'organization',
            'full_name',
            'date_of_birth',
            'gender',
            'guardian_name',
            'guardian_phone',
            'address',
            'status',
        ]

        labels = {
            'organization': 'الجمعية',
            'full_name': 'اسم اليتيم',
            'date_of_birth': 'تاريخ الميلاد',
            'gender': 'الجنس',
            'guardian_name': 'اسم ولي الأمر',
            'guardian_phone': 'رقم هاتف ولي الأمر',
            'address': 'العنوان',
            'status': 'الحالة',
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

        if user and user.role != 'ADMIN':
            self.fields['organization'].queryset = Organization.objects.filter(
                pk=user.organization_id
            )
            self.fields['organization'].initial = user.organization_id
            self.fields['organization'].required = False
            self.fields['organization'].widget = forms.HiddenInput()

    def clean(self):
        cleaned_data = super().clean()

        if self.user and self.user.role != 'ADMIN':
            if not self.user.organization_id:
                raise forms.ValidationError('حسابك غير مرتبط بجمعية.')

            cleaned_data['organization'] = self.user.organization

        return cleaned_data

