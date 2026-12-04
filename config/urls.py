from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path('admin/', admin.site.urls),

    path('', include('dashboard.urls')),

    path('organization/', include('organizations.urls')),
    path('orphans/', include('orphans.urls')),
    path('sponsors/', include('sponsors.urls')),

    path(
        'sponsorship-requests/',
        include('sponsorship_request.urls')
    ),

    path('sponsorships/', include('sponsorships.urls')),
    path('payments/', include('payments.urls')),
    path('needs/', include('orphan_needs.urls')),
    path('notifications/', include('notifications.urls')),
    path('accounts/', include('accounts.urls')),

    # إعدادات المنصة
    path(
        'platform-settings/',
        include('platform_settings.urls')
    ),
]


if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )