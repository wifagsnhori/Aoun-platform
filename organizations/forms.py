
from django import forms
from .models import Organization


class OrganizationForm(forms.ModelForm):

    class Meta:
        model = Organization

        fields = [
            'name',
            'address',
            'phone',
            'email',
            'status',
            'description',
            'logo',
            'cover_image',
            'vision',
            'mission',
            'website',
        ]

        labels = {
            'name': 'اسم الجمعية',
            'address': 'عنوان الجمعية',
            'phone': 'رقم الهاتف',
            'email': 'البريد الإلكتروني',
            'status': 'حالة الجمعية',
            'description': 'نبذة عن الجمعية',
            'logo': 'شعار الجمعية',
            'cover_image': 'صورة الغلاف',
            'vision': 'رؤية الجمعية',
            'mission': 'رسالة الجمعية',
            'website': 'الموقع الإلكتروني',
        }

        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'vision': forms.Textarea(attrs={'rows': 3}),
            'mission': forms.Textarea(attrs={'rows': 3}),
        }


class OrganizationManagerForm(forms.ModelForm):

    class Meta:
        model = Organization

        fields = [
            'name',
            'address',
            'phone',
            'email',
            'description',
            'logo',
            'cover_image',
            'vision',
            'mission',
            'website',
        ]

        labels = {
            'name': 'اسم الجمعية',
            'address': 'عنوان الجمعية',
            'phone': 'رقم الهاتف',
            'email': 'البريد الإلكتروني',
            'description': 'نبذة عن الجمعية',
            'logo': 'شعار الجمعية',
            'cover_image': 'صورة الغلاف',
            'vision': 'رؤية الجمعية',
            'mission': 'رسالة الجمعية',
            'website': 'الموقع الإلكتروني',
        }

        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'vision': forms.Textarea(attrs={'rows': 3}),
            'mission': forms.Textarea(attrs={'rows': 3}),
        }