from django import forms

from .models import OrphanNeed
from orphans.models import Orphan


class OrphanNeedForm(forms.ModelForm):

    class Meta:
        model = OrphanNeed
        fields = [
            'orphan',
            'category',
            'description',
            'estimated_cost',
        ]

        labels = {
            'orphan': 'اليتيم',
            'category': 'نوع الاحتياج',
            'description': 'وصف الاحتياج',
            'estimated_cost': 'التكلفة التقديرية',
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

        if user and user.role != 'ADMIN':
            self.fields['orphan'].queryset = Orphan.objects.filter(
                organization_id=user.organization_id
            )

        elif user and user.role == 'ADMIN':
            self.fields['orphan'].queryset = Orphan.objects.all()

    def clean_orphan(self):
        orphan = self.cleaned_data.get('orphan')

        if self.user and self.user.role != 'ADMIN':
            if (
                not self.user.organization_id
                or orphan.organization_id != self.user.organization_id
            ):
                raise forms.ValidationError(
                    'هذا اليتيم لا يتبع جمعيتك.'
                )

        return orphan


class OrphanNeedUpdateForm(OrphanNeedForm):

    class Meta:
        model = OrphanNeed
        fields = [
            'orphan',
            'category',
            'description',
            'estimated_cost',
        ]

        labels = {
            'orphan': 'اليتيم',
            'category': 'نوع الاحتياج',
            'description': 'وصف الاحتياج',
            'estimated_cost': 'التكلفة التقديرية',
        }