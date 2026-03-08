import calendar
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from openpyxl import Workbook
from xhtml2pdf import pisa
from django.template.loader import get_template

from .models import Employee, Attendance
from .forms import EmployeeForm, AttendanceForm


def is_admin(user):
    return user.is_staff or user.is_superuser


@login_required
@user_passes_test(is_admin)
def home(request):
    employee_count = Employee.objects.count()
    attendance_count = Attendance.objects.count()
    return render(request, 'home.html', {
        'employee_count': employee_count,
        'attendance_count': attendance_count,
    })


@login_required
@user_passes_test(is_admin)
def employee_list(request):
    employees = Employee.objects.all()
    return render(request, 'payroll/employee_list.html', {'employees': employees})


@login_required
@user_passes_test(is_admin)
def employee_create(request):
    if request.method == 'POST':
        form = EmployeeForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Employee added successfully.')
            return redirect('employee_list')
    else:
        form = EmployeeForm()
    return render(request, 'payroll/employee_form.html', {'form': form, 'title': 'Add Employee'})


@login_required
@user_passes_test(is_admin)
def employee_update(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    if request.method == 'POST':
        form = EmployeeForm(request.POST, instance=employee)
        if form.is_valid():
            form.save()
            messages.success(request, 'Employee updated successfully.')
            return redirect('employee_list')
    else:
        form = EmployeeForm(instance=employee)
    return render(request, 'payroll/employee_form.html', {'form': form, 'title': 'Edit Employee'})


@login_required
@user_passes_test(is_admin)
def employee_delete(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    if request.method == 'POST':
        employee.delete()
        messages.success(request, 'Employee deleted successfully.')
        return redirect('employee_list')
    return render(request, 'payroll/employee_confirm_delete.html', {'employee': employee})


@login_required
@user_passes_test(is_admin)
def attendance_list(request):
    attendance_records = Attendance.objects.select_related('employee').all()
    return render(request, 'payroll/attendance_list.html', {'attendance_records': attendance_records})


@login_required
@user_passes_test(is_admin)
def attendance_create(request):
    if request.method == 'POST':
        form = AttendanceForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Attendance marked successfully.')
            return redirect('attendance_list')
    else:
        form = AttendanceForm()
    return render(request, 'payroll/attendance_form.html', {'form': form})


def calculate_salary(employee, month, year):
    total_days = calendar.monthrange(year, month)[1]

    present_days = Attendance.objects.filter(
        employee=employee,
        date__year=year,
        date__month=month,
        status='Present'
    ).count()

    absent_days = Attendance.objects.filter(
        employee=employee,
        date__year=year,
        date__month=month,
        status='Absent'
    ).count()

    gross_salary = Decimal(employee.basic_salary) + Decimal(employee.hra) + Decimal(employee.allowance)
    per_day_salary = gross_salary / Decimal(total_days)
    net_salary = (per_day_salary * Decimal(present_days)) - Decimal(employee.deductions)

    if net_salary < 0:
        net_salary = Decimal('0.00')

    return {
        'employee': employee,
        'present_days': present_days,
        'absent_days': absent_days,
        'gross_salary': gross_salary,
        'net_salary': round(net_salary, 2),
        'month': month,
        'year': year,
        'total_days': total_days,
    }


@login_required
@user_passes_test(is_admin)
def payroll_report(request):
    month = request.GET.get('month')
    year = request.GET.get('year')

    payroll_data = []

    if month and year:
        month = int(month)
        year = int(year)

        employees = Employee.objects.all()
        for employee in employees:
            payroll_data.append(calculate_salary(employee, month, year))

    return render(request, 'payroll/payroll_report.html', {
        'payroll_data': payroll_data,
        'selected_month': month,
        'selected_year': year,
    })


@login_required
@user_passes_test(is_admin)
def export_payroll_excel(request):
    month = int(request.GET.get('month'))
    year = int(request.GET.get('year'))

    wb = Workbook()
    ws = wb.active
    ws.title = "Payroll"

    ws.append([
        'Employee Code', 'Employee Name', 'Department', 'Present Days',
        'Absent Days', 'Gross Salary', 'Net Salary'
    ])

    employees = Employee.objects.all()
    for employee in employees:
        data = calculate_salary(employee, month, year)
        ws.append([
            employee.employee_code,
            employee.name,
            employee.department,
            data['present_days'],
            data['absent_days'],
            float(data['gross_salary']),
            float(data['net_salary']),
        ])

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename=payroll_{month}_{year}.xlsx'
    wb.save(response)
    return response


@login_required
@user_passes_test(is_admin)
def salary_slip_pdf(request, pk):
    month = int(request.GET.get('month'))
    year = int(request.GET.get('year'))

    employee = get_object_or_404(Employee, pk=pk)
    data = calculate_salary(employee, month, year)

    template = get_template('payroll/salary_slip_pdf.html')
    html = template.render({'data': data})

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename=salary_slip_{employee.employee_code}_{month}_{year}.pdf'

    pisa.CreatePDF(html, dest=response)
    return response