
from django import forms

from .models import Sponsorship
from orphans.models import Orphan


class SponsorshipCreateForm(forms.ModelForm):

    class Meta:
        model = Sponsorship
        fields = [
            'orphan',
            'monthly_amount',
            'start_date',
            'end_date',
        ]

        labels = {
            'orphan': 'اليتيم',
            'monthly_amount': 'المبلغ الشهري بالجنيه السوداني',
            'start_date': 'تاريخ بداية الكفالة',
            'end_date': 'تاريخ نهاية الكفالة',
        }

        widgets = {
            'orphan': forms.Select(attrs={'class': 'form-control'}),
            'monthly_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'step': '0.01'
            }),
            'start_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'end_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
        }

    def __init__(
        self,
        *args,
        organization=None,
        select_orphan=False,
        **kwargs
    ):
        super().__init__(*args, **kwargs)

        self.organization = organization
        self.select_orphan = select_orphan

        if select_orphan:
            self.fields['orphan'].required = True

            if organization:
                self.fields['orphan'].queryset = (
                    Orphan.objects.filter(
                        organization=organization,
                        status='ACTIVE'
                    ).exclude(
                        sponsorships__status='ACTIVE'
                    ).distinct()
                )
            else:
                self.fields['orphan'].queryset = Orphan.objects.none()
        else:
            self.fields.pop('orphan')

    def clean_orphan(self):
        orphan = self.cleaned_data.get('orphan')

        if self.select_orphan:
            if not self.organization:
                raise forms.ValidationError(
                    'لا توجد جمعية محددة لإنشاء الكفالة.'
                )

            if not orphan:
                raise forms.ValidationError(
                    'يرجى اختيار اليتيم.'
                )

            if orphan.organization_id != self.organization.pk:
                raise forms.ValidationError(
                    'اليتيم لا يتبع للجمعية المحددة.'
                )

            if orphan.sponsorships.filter(status='ACTIVE').exists():
                raise forms.ValidationError(
                    'هذا اليتيم لديه كفالة نشطة بالفعل.'
                )

        return orphan

    def clean_monthly_amount(self):
        amount = self.cleaned_data.get('monthly_amount')

        if amount is not None and amount <= 0:
            raise forms.ValidationError(
                'يجب أن يكون المبلغ الشهري أكبر من صفر.'
            )

        return amount


class SponsorshipUpdateForm(forms.ModelForm):

    class Meta:
        model = Sponsorship

        fields = [
            'monthly_amount',
            'start_date',
            'end_date',
            'status',
        ]

        labels = {
            'monthly_amount': 'المبلغ الشهري بالجنيه السوداني',
            'start_date': 'تاريخ بداية الكفالة',
            'end_date': 'تاريخ نهاية الكفالة',
            'status': 'حالة الكفالة',
        }

        widgets = {
            'monthly_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'step': '0.01'
            }),
            'start_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'end_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
        }

    def clean_monthly_amount(self):
        amount = self.cleaned_data.get('monthly_amount')

        if amount is not None and amount <= 0:
            raise forms.ValidationError(
                'يجب أن يكون المبلغ الشهري أكبر من صفر.'
            )

        return amount
