
from django.urls import path
from . import views

urlpatterns = [

    path('', views.need_list,
        name='need_list'),

    path('add/', views.need_create,
        name='need_create'),

    path('<int:pk>/edit/',
        views.need_update,
        name='need_update'),

    path('<int:pk>/provide/',
        views.need_provide,
        name='need_provide'),

]

