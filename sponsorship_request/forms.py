
from decimal import Decimal, InvalidOperation

from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Exists, OuterRef

from .models import SponsorshipRequest
from orphans.models import Orphan
from organizations.models import Organization
from sponsorships.models import Sponsorship
from sponsors.models import Sponsor

from dashboard.ai.sponsor_matching import (
    calculate_age,
    get_available_orphans,
)


def get_sponsor_profile(user):
    """العثور على سجل الكفيل دون الاعتماد على الوصول العكسي للعلاقة."""

    if not user or not user.is_authenticated:
        return None

    sponsor = Sponsor.objects.filter(
        user_id=user.pk
    ).first()

    if sponsor:
        return sponsor

    phone = (user.phone or '').strip()

    if not phone:
        return None

    matching_sponsors = Sponsor.objects.filter(phone=phone)

    if matching_sponsors.count() != 1:
        return None

    sponsor = matching_sponsors.first()

    if sponsor.user_id not in (None, user.pk):
        return None

    return sponsor


class OrphanSelect(forms.Select):

    def create_option(
        self, name, value, label, selected, index,
        subindex=None, attrs=None
    ):
        option = super().create_option(
            name,
            value,
            label,
            selected,
            index,
            subindex=subindex,
            attrs=attrs
        )

        orphan = getattr(value, 'instance', None)

        if orphan and orphan.pk:
            option['attrs']['data-organization'] = str(
                orphan.organization_id
            )
            option['attrs']['data-age'] = str(
                calculate_age(orphan.date_of_birth)
            )
            option['attrs']['data-gender'] = orphan.gender

        return option


class SponsorshipRequestForm(forms.ModelForm):

    class Meta:
        model = SponsorshipRequest

        fields = [
            'organization',
            'orphan',
            'applicant_name',
            'applicant_phone',
            'applicant_email',
            'applicant_address',
            'monthly_amount',
            'preferred_age_min',
            'preferred_age_max',
            'preferred_gender',
            'notes',
        ]

        labels = {
            'organization': 'الجمعية',
            'orphan': 'اليتيم المطلوب كفالته',
            'applicant_name': 'الاسم الكامل',
            'applicant_phone': 'رقم الهاتف',
            'applicant_email': 'البريد الإلكتروني',
            'applicant_address': 'المدينة / العنوان (اختياري)',
            'monthly_amount': 'المبلغ الشهري الذي تستطيع دفعه (جنيه سوداني)',
            'preferred_age_min': 'أقل عمر مفضل',
            'preferred_age_max': 'أكبر عمر مفضل',
            'preferred_gender': 'الجنس المفضل',
            'notes': 'ملاحظات إضافية',
        }

        widgets = {
            'organization': forms.Select(attrs={
                'class': 'form-control',
                'id': 'id_organization'
            }),
            'orphan': OrphanSelect(attrs={
                'class': 'form-control',
                'id': 'id_orphan'
            }),
            'monthly_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'step': '0.01',
                'placeholder': 'أدخل المبلغ بالجنيه السوداني'
            }),
            'preferred_age_min': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'placeholder': 'اختياري'
            }),
            'preferred_age_max': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'placeholder': 'اختياري'
            }),
            'preferred_gender': forms.Select(attrs={
                'class': 'form-control'
            }),
            'applicant_address': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'المدينة أو العنوان - اختياري'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'اكتب أي معلومات إضافية'
            }),
        }

    def __init__(
        self,
        *args,
        user=None,
        public_organization=None,
        **kwargs
    ):
        super().__init__(*args, **kwargs)

        self.user = user
        self.public_organization = public_organization

        self.sponsor_profile = None
        self.sponsor_profile_ambiguous = False

        self.fields['organization'].required = False
        self.fields['orphan'].required = True

        self.fields['organization'].empty_label = 'اختر الجمعية'
        self.fields['orphan'].empty_label = 'اختر اليتيم'

        self.fields['preferred_age_min'].required = False
        self.fields['preferred_age_max'].required = False
        self.fields['preferred_gender'].required = False

        self.fields['applicant_email'].required = False
        self.fields['applicant_address'].required = False
        self.fields['notes'].required = False

        self.fields['preferred_gender'].choices = [
            ('', 'لا يوجد تفضيل'),
            ('MALE', 'ذكر'),
            ('FEMALE', 'أنثى'),
            ('ANY', 'لا فرق'),
        ]

        self.fields['organization'].queryset = (
            Organization.objects.filter(status='ACTIVE')
        )

        active_sponsorships = Sponsorship.objects.filter(
            orphan_id=OuterRef('pk'),
            status='ACTIVE'
        )

        available_orphans = Orphan.objects.filter(
            status='ACTIVE'
        ).annotate(
            has_active_sponsorship=Exists(active_sponsorships)
        ).filter(
            has_active_sponsorship=False
        ).select_related(
            'organization'
        ).order_by('full_name')

        # تحديد الجمعية حسب مصدر الطلب
        selected_organization = None

        if self.public_organization:
            selected_organization = self.public_organization

        elif (
            user
            and user.is_authenticated
            and user.role != 'ADMIN'
        ):
            if user.organization_id:
                selected_organization = user.organization

        elif self.is_bound:
            organization_id = self.data.get('organization')

            if organization_id:
                selected_organization = Organization.objects.filter(
                    pk=organization_id,
                    status='ACTIVE'
                ).first()

        # بيانات الكفيل المسجل
        if (
            user
            and user.is_authenticated
            and user.role == 'SPONSOR'
        ):
            self.sponsor_profile = get_sponsor_profile(user)

            if self.sponsor_profile:
                sponsor = self.sponsor_profile

                applicant_values = {
                    'applicant_name': sponsor.full_name,
                    'applicant_phone': sponsor.phone,
                    'applicant_email': sponsor.email or '',
                }

            else:
                phone = (user.phone or '').strip()

                if phone:
                    self.sponsor_profile_ambiguous = (
                        Sponsor.objects.filter(phone=phone).count() > 1
                    )

                applicant_values = {
                    'applicant_name': (
                        user.get_full_name() or user.username
                    ),
                    'applicant_phone': phone,
                    'applicant_email': user.email or '',
                }

            for field_name, value in applicant_values.items():
                self.fields[field_name].initial = value
                self.fields[field_name].disabled = True

            # الكفيل يجب أن يحدد الجمعية
            self.fields['organization'].required = (
                self.public_organization is None
            )

        # تقييد الموظفين بالجمعية المرتبطة بحساباتهم
        elif (
            user
            and user.is_authenticated
            and user.role != 'ADMIN'
        ):
            if not user.organization_id:
                available_orphans = Orphan.objects.none()

                self.fields['organization'].queryset = (
                    Organization.objects.none()
                )
            else:
                self.fields['organization'].queryset = (
                    Organization.objects.filter(
                        pk=user.organization_id,
                        status='ACTIVE'
                    )
                )

                self.fields['organization'].initial = (
                    user.organization_id
                )

                self.fields['organization'].widget = forms.HiddenInput()

                available_orphans = available_orphans.filter(
                    organization_id=user.organization_id
                )

        # تثبيت الجمعية القادمة من الصفحة العامة
        if self.public_organization:
            self.fields['organization'].queryset = (
                Organization.objects.filter(
                    pk=self.public_organization.pk
                )
            )

            self.fields['organization'].initial = (
                self.public_organization.pk
            )

            self.fields['organization'].disabled = True
            self.fields['organization'].widget = forms.HiddenInput()

            available_orphans = available_orphans.filter(
                organization_id=self.public_organization.pk
            )

        # منع الزائر والكفيل من عرض أيتام المنصة قبل تحديد الجمعية
        requires_organization = (
            not user
            or not user.is_authenticated
            or user.role == 'SPONSOR'
        )

        if (
            requires_organization
            and not self.public_organization
            and not selected_organization
        ):
            available_orphans = Orphan.objects.none()

        # تصفية الأيتام حسب نتائج المطابقة
        if self.is_bound:
            try:
                amount_value = self.data.get('monthly_amount', '')
                monthly_amount = Decimal(amount_value or '0')

                age_min_value = self.data.get('preferred_age_min')
                age_max_value = self.data.get('preferred_age_max')

                preferred_age_min = (
                    int(age_min_value) if age_min_value else None
                )

                preferred_age_max = (
                    int(age_max_value) if age_max_value else None
                )

                preferred_gender = self.data.get('preferred_gender')

                organization = selected_organization

                if (
                    monthly_amount > 0
                    and (
                        organization is not None
                        or (
                            user
                            and user.is_authenticated
                            and user.role == 'ADMIN'
                        )
                    )
                ):
                    matching_orphans = get_available_orphans(
                        monthly_amount=monthly_amount,
                        preferred_age_min=preferred_age_min,
                        preferred_age_max=preferred_age_max,
                        preferred_gender=preferred_gender,
                        organization=organization
                    )

                    matching_ids = [
                        item['orphan'].pk
                        for item in matching_orphans
                    ]

                    available_orphans = available_orphans.filter(
                        pk__in=matching_ids
                    )

                elif requires_organization:
                    available_orphans = Orphan.objects.none()

            except (ValueError, TypeError, InvalidOperation):
                available_orphans = Orphan.objects.none()

        self.fields['orphan'].queryset = available_orphans

    def clean(self):
        cleaned_data = super().clean()

        organization = cleaned_data.get('organization')
        orphan = cleaned_data.get('orphan')

        if self.public_organization:
            organization = self.public_organization
            cleaned_data['organization'] = organization

        if not orphan:
            self.add_error(
                'orphan',
                'يجب اختيار اليتيم المطلوب كفالته.'
            )
            return cleaned_data

        if self.user and self.user.is_authenticated:
            if self.user.role == 'SPONSOR':

                if self.sponsor_profile_ambiguous:
                    self.add_error(
                        None,
                        'يوجد أكثر من سجل كفيل بنفس رقم هاتف حسابك. '
                        'يرجى مراجعة السجلات قبل تقديم الطلب.'
                    )
                    return cleaned_data

                if self.sponsor_profile:
                    sponsor = self.sponsor_profile

                    cleaned_data['applicant_name'] = sponsor.full_name
                    cleaned_data['applicant_phone'] = sponsor.phone
                    cleaned_data['applicant_email'] = sponsor.email or ''

                else:
                    cleaned_data['applicant_name'] = (
                        self.user.get_full_name() or self.user.username
                    )

                    cleaned_data['applicant_phone'] = (
                        self.user.phone or ''
                    ).strip()

                    cleaned_data['applicant_email'] = (
                        self.user.email or ''
                    )

                    if not cleaned_data['applicant_phone']:
                        self.add_error(
                            None,
                            'رقم الهاتف غير مسجل في حسابك. '
                            'يرجى تحديث بيانات الحساب أولاً.'
                        )
                        return cleaned_data

            elif self.user.role != 'ADMIN':
                if not self.user.organization_id:
                    self.add_error(
                        None,
                        'لا توجد جمعية مرتبطة بحسابك.'
                    )
                    return cleaned_data

                organization = self.user.organization
                cleaned_data['organization'] = organization

        # الزائر والكفيل يجب أن يحددا جمعية
        requires_organization = (
            not self.user
            or not self.user.is_authenticated
            or self.user.role == 'SPONSOR'
        )

        if requires_organization and not organization:
            self.add_error(
                'organization',
                'يرجى اختيار الجمعية أولاً.'
            )
            return cleaned_data

        if self.public_organization:
            organization = self.public_organization
            cleaned_data['organization'] = organization

        if not organization:
            organization = orphan.organization
            cleaned_data['organization'] = organization

        if orphan.organization_id != organization.id:
            self.add_error(
                'orphan',
                'اليتيم لا يتبع للجمعية المحددة.'
            )

        if Sponsorship.objects.filter(
            orphan=orphan,
            status='ACTIVE'
        ).exists():
            self.add_error(
                'orphan',
                'هذا اليتيم لديه كفالة نشطة بالفعل.'
            )

        monthly_amount = cleaned_data.get('monthly_amount')

        if monthly_amount is not None and monthly_amount <= 0:
            self.add_error(
                'monthly_amount',
                'يجب إدخال مبلغ أكبر من صفر.'
            )

        age_min = cleaned_data.get('preferred_age_min')
        age_max = cleaned_data.get('preferred_age_max')

        if (
            age_min is not None
            and age_max is not None
            and age_min > age_max
        ):
            self.add_error(
                'preferred_age_max',
                'أكبر عمر يجب ألا يقل عن أقل عمر.'
            )

        orphan_age = calculate_age(orphan.date_of_birth)

        if age_min is not None and orphan_age < age_min:
            self.add_error(
                'orphan',
                'عمر اليتيم أقل من العمر الذي حددته.'
            )

        if age_max is not None and orphan_age > age_max:
            self.add_error(
                'orphan',
                'عمر اليتيم أكبر من العمر الذي حددته.'
            )

        preferred_gender = cleaned_data.get('preferred_gender')

        if (
            preferred_gender
            and preferred_gender != 'ANY'
            and orphan.gender != preferred_gender
        ):
            self.add_error(
                'orphan',
                'نوع اليتيم لا يطابق تفضيلاتك.'
            )

        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)

        if self.user and self.user.is_authenticated:
            if self.user.role == 'SPONSOR':

                sponsor = self.sponsor_profile

                if not sponsor:
                    phone = (self.user.phone or '').strip()

                    matching_sponsors = Sponsor.objects.filter(
                        phone=phone
                    )

                    if matching_sponsors.count() > 1:
                        raise ValidationError(
                            'يوجد أكثر من سجل كفيل بنفس رقم الهاتف.'
                        )

                    sponsor = matching_sponsors.first()

                    if sponsor and sponsor.user_id not in (
                        None, self.user.pk
                    ):
                        raise ValidationError(
                            'سجل الكفيل مرتبط بحساب مستخدم آخر.'
                        )

                    if not sponsor:
                        sponsor = Sponsor.objects.create(
                            organization=instance.organization,
                            full_name=instance.applicant_name,
                            phone=phone,
                            email=instance.applicant_email or ''
                        )

                if sponsor.user_id is None:
                    sponsor.user = self.user
                    sponsor.save(update_fields=['user'])

                sponsor.organizations.add(instance.organization)

                instance.sponsor = sponsor

        if commit:
            instance.save()

        return instance
