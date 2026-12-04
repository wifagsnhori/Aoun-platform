
from django.urls import path
from . import views

urlpatterns = [

    path(
        '',
        views.notification_list,
        name='notification_list'
    ),

    path(
        'add/',
        views.notification_create,
        name='notification_create'
    ),

    path(
        '<int:pk>/read/',
        views.notification_mark_read,
        name='notification_mark_read'
    ),

    path(
        '<int:pk>/delete/',
        views.notification_delete,
        name='notification_delete'
    ),

]
