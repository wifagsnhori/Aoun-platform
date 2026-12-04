
from django.urls import path
from . import views


urlpatterns = [

    path(
        '',
        views.sponsorship_list,
        name='sponsorship_list'
    ),

    path(
        'from-request/<int:request_id>/',
        views.sponsorship_create_from_request,
        name='sponsorship_create_from_request'
    ),

    path(
        '<int:pk>/edit/',
        views.sponsorship_update,
        name='sponsorship_update'
    ),

    path(
        '<int:pk>/end/',
        views.sponsorship_end,
        name='sponsorship_end'
    ),

    path(
        '<int:pk>/suspend/',
        views.sponsorship_suspend,
        name='sponsorship_suspend'
    ),

]