from django.urls import path
from candidates import views

app_name = 'candidates'

urlpatterns = [
    path('', views.candidate_list_view, name='candidate_list'),
    path('create/', views.candidate_create_view, name='candidate_create'),
    path('<int:pk>/edit/', views.candidate_edit_view, name='candidate_edit'),
    path('<int:pk>/delete/', views.candidate_delete_view, name='candidate_delete'),
]
