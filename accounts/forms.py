
from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


# ==========================================
# خيارات حالة الحساب
# ==========================================

ACCOUNT_STATUS_CHOICES = [
    ('True', 'نشط'),
    ('False', 'غير نشط'),
]


def account_status_field():
    return forms.TypedChoiceField(
        label='حالة الحساب',
        choices=ACCOUNT_STATUS_CHOICES,
        coerce=lambda value: value == 'True',
        widget=forms.Select(),
        initial=True,
    )


# ==========================================
# الأدوار المسموح بها في إنشاء حسابات المستخدمين
# ==========================================

ADMIN_CREATABLE_ROLES = [
    ('ADMIN', 'مدير النظام'),
    ('MANAGER', 'مدير الجمعية'),
    ('ORPHAN_STAFF', 'موظف إدارة الأيتام'),
    ('SPONSORSHIP_Staff', 'موظف الكفالات'),
    ('ACCOUNTANT', 'موظف الحسابات'),
]

EMPLOYEE_ROLES = [
    ('ORPHAN_STAFF', 'موظف إدارة الأيتام'),
    ('SPONSORSHIP_Staff', 'موظف الكفالات'),
    ('ACCOUNTANT', 'موظف الحسابات'),
]


# ==========================================
# إنشاء حساب مستخدم - مدير النظام
# ==========================================

class UserCreateForm(UserCreationForm):

    is_active = account_status_field()

    class Meta:
        model = User

        fields = [
            'username',
            'first_name',
            'last_name',
            'email',
            'phone',
            'role',
            'organization',
            'is_active',
        ]

        labels = {
            'username': 'اسم المستخدم',
            'first_name': 'الاسم الأول',
            'last_name': 'اسم العائلة',
            'email': 'البريد الإلكتروني',
            'phone': 'رقم الهاتف',
            'role': 'نوع المستخدم',
            'organization': 'الجمعية',
            'is_active': 'حالة الحساب',
        }

        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-control'}),
            'organization': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['role'].choices = ADMIN_CREATABLE_ROLES

        self.fields['password1'].label = 'كلمة المرور'
        self.fields['password2'].label = 'تأكيد كلمة المرور'

        self.fields['password1'].widget.attrs.update({
            'class': 'form-control'
        })

        self.fields['password2'].widget.attrs.update({
            'class': 'form-control'
        })

    def clean(self):
        cleaned_data = super().clean()

        role = cleaned_data.get('role')
        organization = cleaned_data.get('organization')

        if role in [
            'MANAGER',
            'ORPHAN_STAFF',
            'SPONSORSHIP_Staff',
            'ACCOUNTANT',
        ] and not organization:
            raise forms.ValidationError(
                'يجب تحديد الجمعية لهذا المستخدم.'
            )

        # مدير النظام لا يتبع لأي جمعية
        if role == 'ADMIN':
            cleaned_data['organization'] = None

        return cleaned_data


# ==========================================
# تعديل حساب مستخدم - مدير النظام
# ==========================================

class UserUpdateForm(forms.ModelForm):

    is_active = account_status_field()

    class Meta:
        model = User

        fields = [
            'first_name',
            'last_name',
            'email',
            'phone',
            'role',
            'organization',
            'is_active',
        ]

        labels = {
            'first_name': 'الاسم الأول',
            'last_name': 'اسم العائلة',
            'email': 'البريد الإلكتروني',
            'phone': 'رقم الهاتف',
            'role': 'نوع المستخدم',
            'organization': 'الجمعية',
            'is_active': 'حالة الحساب',
        }

        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-control'}),
            'organization': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.role == 'SPONSOR':
            self.fields['role'].choices = [
                ('SPONSOR', 'الكفيل'),
            ]
        else:
            self.fields['role'].choices = ADMIN_CREATABLE_ROLES

        if self.instance and self.instance.pk and not self.is_bound:
            self.initial['is_active'] = (
                'True' if self.instance.is_active else 'False'
            )

    def clean(self):
        cleaned_data = super().clean()

        role = cleaned_data.get('role')
        organization = cleaned_data.get('organization')

        if role in [
            'MANAGER',
            'ORPHAN_STAFF',
            'SPONSORSHIP_Staff',
            'ACCOUNTANT',
        ] and not organization:
            raise forms.ValidationError(
                'يجب تحديد الجمعية لهذا المستخدم.'
            )

        # مدير النظام لا يتبع لأي جمعية
        if role == 'ADMIN':
            cleaned_data['organization'] = None

        # حساب الكفيل لا يرتبط مباشرة بجمعية
        if role == 'SPONSOR':
            cleaned_data['organization'] = None

        return cleaned_data


# ==========================================
# الملف الشخصي
# ==========================================

class ProfileForm(forms.ModelForm):

    class Meta:
        model = User

        fields = [
            'first_name',
            'last_name',
            'email',
            'phone',
        ]

        labels = {
            'first_name': 'الاسم الأول',
            'last_name': 'اسم العائلة',
            'email': 'البريد الإلكتروني',
            'phone': 'رقم الهاتف',
        }

        widgets = {
            'first_name': forms.TextInput(
                attrs={
                    'placeholder': 'أدخل الاسم الأول',
                    'class': 'form-control',
                }
            ),
            'last_name': forms.TextInput(
                attrs={
                    'placeholder': 'أدخل اسم العائلة',
                    'class': 'form-control',
                }
            ),
            'email': forms.EmailInput(
                attrs={
                    'placeholder': 'أدخل البريد الإلكتروني',
                    'class': 'form-control',
                }
            ),
            'phone': forms.TextInput(
                attrs={
                    'placeholder': 'أدخل رقم الهاتف',
                    'class': 'form-control',
                }
            ),
        }


# ==========================================
# إنشاء حساب موظف - مدير الجمعية
# ==========================================

class EmployeeCreateForm(UserCreationForm):

    class Meta:
        model = User

        fields = [
            'username',
            'first_name',
            'last_name',
            'email',
            'phone',
            'role',
        ]

        labels = {
            'username': 'اسم المستخدم',
            'first_name': 'الاسم الأول',
            'last_name': 'اسم العائلة',
            'email': 'البريد الإلكتروني',
            'phone': 'رقم الهاتف',
            'role': 'الوظيفة',
        }

        widgets = {
            'username': forms.TextInput(attrs={
                'placeholder': 'أدخل اسم المستخدم',
                'class': 'form-control',
            }),
            'first_name': forms.TextInput(attrs={
                'placeholder': 'أدخل الاسم الأول',
                'class': 'form-control',
            }),
            'last_name': forms.TextInput(attrs={
                'placeholder': 'أدخل اسم العائلة',
                'class': 'form-control',
            }),
            'email': forms.EmailInput(attrs={
                'placeholder': 'أدخل البريد الإلكتروني',
                'class': 'form-control',
            }),
            'phone': forms.TextInput(attrs={
                'placeholder': 'أدخل رقم الهاتف',
                'class': 'form-control',
            }),
            'role': forms.Select(attrs={
                'class': 'form-control',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['role'].choices = EMPLOYEE_ROLES

        self.fields['password1'].label = 'كلمة المرور'
        self.fields['password2'].label = 'تأكيد كلمة المرور'

        self.fields['password1'].widget.attrs.update({
            'class': 'form-control'
        })

        self.fields['password2'].widget.attrs.update({
            'class': 'form-control'
        })


# ==========================================
# تعديل بيانات الموظف - مدير الجمعية
# ==========================================

class EmployeeUpdateForm(forms.ModelForm):

    is_active = account_status_field()

    class Meta:
        model = User

        fields = [
            'first_name',
            'last_name',
            'email',
            'phone',
            'role',
            'is_active',
        ]

        labels = {
            'first_name': 'الاسم الأول',
            'last_name': 'اسم العائلة',
            'email': 'البريد الإلكتروني',
            'phone': 'رقم الهاتف',
            'role': 'الوظيفة',
            'is_active': 'حالة الحساب',
        }

        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['role'].choices = EMPLOYEE_ROLES

        if self.instance and self.instance.pk and not self.is_bound:
            self.initial['is_active'] = (
                'True' if self.instance.is_active else 'False'
            )
