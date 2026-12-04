
from django.urls import path
from . import views

urlpatterns = [

    # تسجيل الدخول والخروج
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # إدارة المستخدمين - مدير النظام
    path('users/', views.user_list, name='user_list'),
    path('users/create/', views.user_create, name='user_create'),
    path('users/find-sponsor/', views.find_sponsor, name='find_sponsor'),
    path('users/<int:pk>/edit/', views.user_update, name='user_update'),
    path('users/<int:pk>/toggle/', views.user_toggle_active, name='user_toggle_active'),

    # إدارة موظفي الجمعيات
    path('employees/', views.employee_list, name='employee_list'),
    path('employees/create/', views.employee_create, name='employee_create'),
    path('employees/<int:pk>/edit/', views.employee_update, name='employee_update'),
    path('employees/<int:pk>/toggle/', views.employee_toggle_active, name='employee_toggle_active'),

    # الملف الشخصي وكلمة المرور
    path('profile/', views.profile, name='profile'),
    path('change-password/', views.change_password, name='change_password'),

]

