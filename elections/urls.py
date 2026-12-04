from django.urls import path
from elections import views

app_name = 'elections'

urlpatterns = [
    path('', views.admin_overview_view, name='admin_overview'),
    path('elections/', views.election_list_view, name='election_list'),
    path('elections/create/', views.election_create_view, name='election_create'),
    path('elections/<int:pk>/', views.election_detail_view, name='election_detail'),
    path('elections/<int:pk>/edit/', views.election_edit_view, name='election_edit'),
    path('elections/<int:pk>/delete/', views.election_delete_view, name='election_delete'),
    path('elections/<int:pk>/open/', views.election_open_view, name='election_open'),
    path('elections/<int:pk>/publish-results/', views.election_publish_results_view, name='election_publish_results'),
    path('elections/<int:pk>/status/', views.election_status_action_view, name='election_status_action'),
    path('managers/', views.managers_list_view, name='managers_list'),
    path('managers/<int:pk>/remove/', views.remove_manager_view, name='remove_manager'),
    path('judges/', views.judges_list_view, name='judges_list'),
    path('judges/<int:pk>/remove/', views.remove_judge_view, name='remove_judge'),
]
