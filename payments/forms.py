
from django import forms

from .models import Payment
from sponsorships.models import Sponsorship


class PaymentForm(forms.ModelForm):

    class Meta:
        model = Payment

        fields = [
            'sponsorship',
            'amount',
            'payment_date',
            'payment_method',
            'notes',
        ]

        labels = {
            'sponsorship': 'الكفالة',
            'amount': 'المبلغ بالجنيه السوداني',
            'payment_date': 'تاريخ الدفع',
            'payment_method': 'طريقة الدفع',
            'notes': 'ملاحظات',
        }

        widgets = {
            'payment_date': forms.DateInput(
                attrs={'type': 'date'}
            ),
            'amount': forms.NumberInput(
                attrs={'min': '1', 'step': '0.01'}
            ),
            'notes': forms.Textarea(
                attrs={'rows': 3}
            ),
        }

    def __init__(self, *args, user=None, organization=None, **kwargs):
        super().__init__(*args, **kwargs)

        if user and user.role != 'ADMIN':
            organization = user.organization

        self.organization = organization

        self.fields['sponsorship'].queryset = (
            Sponsorship.objects.filter(
                organization=organization,
                status='ACTIVE'
            )
        ) if organization else Sponsorship.objects.none()

    def clean(self):
        cleaned_data = super().clean()

        sponsorship = cleaned_data.get('sponsorship')
        payment_method = cleaned_data.get('payment_method')

        if sponsorship:
            if not self.organization:
                raise forms.ValidationError(
                    'لا توجد جمعية محددة لتسجيل الدفعة.'
                )

            if sponsorship.organization_id != self.organization.pk:
                raise forms.ValidationError(
                    'الكفالة لا تتبع لجمعيتك.'
                )

            if sponsorship.status != 'ACTIVE':
                raise forms.ValidationError(
                    'لا يمكن تسجيل دفعة لكفالة غير نشطة.'
                )

        if payment_method == 'ELECTRONIC':
            raise forms.ValidationError(
                'التحويل الإلكتروني يجب أن يقدمه الكفيل مع إيصال التحويل.'
            )

        return cleaned_data


class PaymentUpdateForm(forms.ModelForm):

    class Meta:
        model = Payment

        fields = [
            'amount',
            'payment_date',
            'status',
            'notes',
        ]

        labels = {
            'amount': 'المبلغ بالجنيه السوداني',
            'payment_date': 'تاريخ الدفع',
            'status': 'حالة الدفعة',
            'notes': 'ملاحظات',
        }

        widgets = {
            'payment_date': forms.DateInput(
                attrs={'type': 'date'}
            ),
            'amount': forms.NumberInput(
                attrs={'min': '1', 'step': '0.01'}
            ),
            'notes': forms.Textarea(
                attrs={'rows': 3}
            ),
        }


class SponsorPaymentForm(forms.ModelForm):

    class Meta:
        model = Payment

        fields = [
            'sponsorship',
            'amount',
            'payment_date',
            'payment_receipt',
            'transaction_reference',
            'notes',
        ]

        labels = {
            'sponsorship': 'الكفالة',
            'amount': 'المبلغ بالجنيه السوداني',
            'payment_date': 'تاريخ التحويل',
            'payment_receipt': 'إيصال التحويل',
            'transaction_reference': 'رقم العملية',
            'notes': 'ملاحظات',
        }

        widgets = {
            'payment_date': forms.DateInput(
                attrs={'type': 'date'}
            ),
            'amount': forms.NumberInput(
                attrs={'min': '1', 'step': '0.01'}
            ),
            'notes': forms.Textarea(
                attrs={'rows': 3}
            ),
        }

    def __init__(self, *args, sponsor=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.sponsor = sponsor

        self.fields['sponsorship'].queryset = (
            Sponsorship.objects.filter(
                sponsor=sponsor,
                status='ACTIVE'
            )
        ) if sponsor else Sponsorship.objects.none()

        self.fields['payment_receipt'].required = True

    def clean(self):
        cleaned_data = super().clean()

        sponsorship = cleaned_data.get('sponsorship')

        if sponsorship:
            if not self.sponsor:
                raise forms.ValidationError(
                    'لا يوجد حساب كفيل مرتبط بالطلب.'
                )

            if sponsorship.sponsor_id != self.sponsor.pk:
                raise forms.ValidationError(
                    'هذه الكفالة لا تتبع حسابك.'
                )

        return cleaned_data
