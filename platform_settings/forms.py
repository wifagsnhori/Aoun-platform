from django import forms
from .models import PlatformSettings


class PlatformSettingsForm(forms.ModelForm):

    class Meta:
        model = PlatformSettings

        fields = [
            'platform_name',
            'slogan',
            'logo',
            'organization_name',
            'phone',
            'email',
            'address',
            'about',
            'copyright_text',
        ]

        widgets = {
            'platform_name': forms.TextInput(attrs={
                'class': 'form-control',
            }),

            'slogan': forms.TextInput(attrs={
                'class': 'form-control',
            }),

            'logo': forms.ClearableFileInput(attrs={
                'class': 'form-control',
            }),

            'organization_name': forms.TextInput(attrs={
                'class': 'form-control',
            }),

            'phone': forms.TextInput(attrs={
                'class': 'form-control',
            }),

            'email': forms.EmailInput(attrs={
                'class': 'form-control',
            }),

            'address': forms.TextInput(attrs={
                'class': 'form-control',
            }),

            'about': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
            }),

            'copyright_text': forms.TextInput(attrs={
                'class': 'form-control',
            }),
        }