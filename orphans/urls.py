from django.urls import path
from . import views

urlpatterns = [
    path('', views.orphan_list, name='orphan_list'),

    path('add/', views.orphan_create, name='orphan_create'),

    path('<int:pk>/edit/', views.orphan_update, name='orphan_update'),

    path('<int:pk>/deactivate/', views.orphan_deactivate, name='orphan_deactivate'),
]

