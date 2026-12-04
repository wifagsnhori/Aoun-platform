from django.urls import path
from . import views

urlpatterns = [
    path('', views.public_home, name='public_home'),
    path('dashboard/', views.home, name='home'),
    path('ai-analysis/', views.ai_analysis, name='ai_analysis'),
    path('reports/', views.reports, name='reports'),
]

