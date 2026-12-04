

from django.urls import path
from . import views


urlpatterns = [

    # عرض المدفوعات
    path(
        '',
        views.payment_list,
        name='payment_list'
    ),

    # تسجيل دفعة نقدية بواسطة موظف الحسابات
    path(
        'add/',
        views.payment_create,
        name='payment_create'
    ),

    # رفع إيصال تحويل إلكتروني بواسطة الكفيل
    path(
        'sponsor/add/',
        views.sponsor_payment_create,
        name='sponsor_payment_create'
    ),

    # تعديل بيانات الدفعة
    path(
        '<int:pk>/edit/',
        views.payment_update,
        name='payment_update'
    ),

    # اعتماد الدفعة
    path(
        '<int:pk>/complete/',
        views.payment_complete,
        name='payment_complete'
    ),

    # رفض الدفعة
    path(
        '<int:pk>/failed/',
        views.payment_failed,
        name='payment_failed'
    ),

]