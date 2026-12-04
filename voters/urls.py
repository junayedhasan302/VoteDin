from django.urls import path
from voters import views

app_name = 'voters'

urlpatterns = [
    path('', views.voter_list_view, name='voter_list'),
    path('create/', views.voter_create_view, name='voter_create'),
    path('institutions/', views.institutions_departments_view, name='institutions_departments'),
    path('institutions/<int:pk>/delete/', views.institution_delete_view, name='institution_delete'),
    path('departments/<int:pk>/delete/', views.department_delete_view, name='department_delete'),
    path('<int:pk>/', views.voter_detail_view, name='voter_detail'),
    path('<int:pk>/delete/', views.voter_delete_view, name='voter_delete'),
    path('<int:pk>/verify/', views.voter_verify_action_view, name='voter_verify_action'),
    path('<int:pk>/document/', views.verification_document_view, name='verification_document'),
]
