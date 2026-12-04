from django.urls import path
from core import views

app_name = 'core'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('dashboard/', views.dashboard_router, name='dashboard_router'),
    path('health/', views.health_check_view, name='health_check'),
    path('live/summary/', views.live_summary_view, name='live_summary'),
    path('preferences/theme/', views.set_theme_view, name='set_theme'),
    path('preferences/language/', views.set_language_view, name='set_language'),
    path('search/', views.global_search_view, name='global_search'),
]
