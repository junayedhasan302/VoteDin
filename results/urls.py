from django.urls import path
from results import views

app_name = 'results'

urlpatterns = [
    path('admin/', views.admin_results_overview_view, name='admin_results_overview'),
    path('reports/', views.admin_reports_view, name='admin_reports'),
    path('voter/', views.voter_results_list_view, name='voter_results_list'),
    path('<slug:slug>/', views.election_results_detail_view, name='election_results_detail'),
    path('<slug:slug>/export/csv/', views.export_csv_view, name='export_csv'),
    path('<slug:slug>/export/pdf/', views.export_pdf_view, name='export_pdf'),
    path('<slug:slug>/print/', views.printable_report_view, name='printable_report'),
]
