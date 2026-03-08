from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    path('employees/', views.employee_list, name='employee_list'),
    path('employees/add/', views.employee_create, name='employee_add'),
    path('employees/edit/<int:pk>/', views.employee_update, name='employee_edit'),
    path('employees/delete/<int:pk>/', views.employee_delete, name='employee_delete'),

    path('attendance/', views.attendance_list, name='attendance_list'),
    path('attendance/add/', views.attendance_create, name='attendance_add'),

    path('payroll-report/', views.payroll_report, name='payroll_report'),
    path('export-payroll-excel/', views.export_payroll_excel, name='export_payroll_excel'),
    path('salary-slip-pdf/<int:pk>/', views.salary_slip_pdf, name='salary_slip_pdf'),
]