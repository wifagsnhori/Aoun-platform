
from django.urls import path
from . import views


urlpatterns = [

    # عرض طلبات الكفالة
    path('', views.request_list, name='request_list'),

    # تقديم طلب كفالة بالطريقة المعتادة
    path('add/', views.request_create, name='request_create'),

    # تقديم طلب كفالة من الصفحة العامة لجمعية محددة
    path(
        'public/<str:slug>/add/',
        views.public_request_create,
        name='public_request_create'
    ),

    # المطابقة الذكية من الصفحة العامة للجمعية
    path(
        'public/<str:slug>/matching_orphans/',
        views.public_matching_orphans,
        name='public_matching_orphans'
    ),

    # متابعة طلب الكفالة
    path('track/', views.request_track, name='request_track'),

    # تحديث حالة الطلب
    path(
        '<int:pk>/status/<str:status>/',
        views.request_update_status,
        name='request_update_status'
    ),

    # المطابقة الذكية بالطريقة المعتادة
    path(
        'matching_orphans/',
        views.matching_orphans,
        name='matching_orphans'
    ),

]

