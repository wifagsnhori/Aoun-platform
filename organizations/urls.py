
from django.urls import path
from . import views

urlpatterns = [

    # الواجهة العامة للجمعية
    path(
        'public/<str:slug>/',
        views.organization_public_page,
        name='organization_public_page'
    ),

    # إدارة الجمعيات
    path(
        '',
        views.organization_list,
        name='organization_list'
    ),

    path(
        'add/',
        views.organization_create,
        name='organization_create'
    ),

    path(
        '<int:pk>/',
        views.organization_detail,
        name='organization_detail'
    ),

    path(
        '<int:pk>/edit/',
        views.organization_update,
        name='organization_update'
    ),

    path(
        '<int:pk>/suspend/',
        views.organization_suspend,
        name='organization_suspend'
    ),
]