from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, redirect
from django.contrib import messages

from accounts.decorators import role_required
from .models import PlatformSettings
from .forms import PlatformSettingsForm


@role_required('ADMIN')
def platform_settings_view(request):

    settings, created = PlatformSettings.objects.get_or_create(
        pk=1,
        defaults={
            'platform_name': 'عون',
            'slogan': 'منصة ذكية لإدارة كفالة الأيتام',
        }
    )

    if request.method == 'POST':

        form = PlatformSettingsForm(
            request.POST,
            request.FILES,
            instance=settings
        )

        if form.is_valid():
            saved_settings = form.save(commit=False)
            saved_settings.pk = 1
            saved_settings.save()

            messages.success(
                request,
                'تم حفظ إعدادات المنصة بنجاح.'
            )

            return redirect('platform_settings')

    else:

        form = PlatformSettingsForm(
            instance=settings
        )

    return render(
        request,
        'platform_settings/settings_form.html',
        {
            'form': form,
            'settings': settings,
        }
    )