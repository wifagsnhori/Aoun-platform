from .models import PlatformSettings


def platform_settings(request):

    settings = PlatformSettings.objects.filter(
        pk=1
    ).first()

    if not settings:
        settings = {
            'platform_name': 'عون',
            'slogan': 'منصة ذكية لإدارة كفالة الأيتام',
            'logo': None,
            'organization_name': '',
            'phone': '',
            'email': '',
            'address': '',
            'about': '',
            'copyright_text': 'جميع الحقوق محفوظة © 2026',
        }

    return {
        'platform_settings': settings
    }