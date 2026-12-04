from django.urls import path
from . import views

urlpatterns = [
    path(
        '',
        views.platform_settings_view,
        name='platform_settings'
    ),
]