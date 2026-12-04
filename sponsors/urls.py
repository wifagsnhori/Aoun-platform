
from django.urls import path
from . import views

urlpatterns = [
    path('', views.sponsor_list, name='sponsor_list'),
    path('add/', views.sponsor_create, name='sponsor_create'),
    path('<int:pk>/edit/', views.sponsor_update, name='sponsor_update'),
]