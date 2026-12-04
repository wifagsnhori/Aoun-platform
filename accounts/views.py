from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST, require_GET
from django.http import JsonResponse

from accounts.models import User
from accounts.decorators import role_required

from sponsors.models import Sponsor

from .forms import (
    UserCreateForm,
    UserUpdateForm,
    ProfileForm,
    EmployeeCreateForm,
    EmployeeUpdateForm,
)


# ==========================================
# تسجيل الدخول
# ==========================================

def login_view(request):

    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('home')

        messages.error(
            request,
            'اسم المستخدم أو كلمة المرور غير صحيحة.'
        )

    else:
        form = AuthenticationForm(request)

    return render(
        request,
        'accounts/login.html',
        {'form': form}
    )


# ==========================================
# تسجيل الخروج
# ==========================================

@login_required
@require_POST
def logout_view(request):

    logout(request)

    return redirect('login')


# ==========================================
# إدارة جميع المستخدمين - مدير النظام
# ==========================================

@role_required('ADMIN')
def user_list(request):

    users = User.objects.select_related(
        'organization'
    ).all().order_by('-date_joined')

    return render(
        request,
        'accounts/user_list.html',
        {'users': users}
    )


@role_required('ADMIN')
def user_create(request):

    if request.method == 'POST':
        form = UserCreateForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'تم إنشاء حساب المستخدم بنجاح.'
            )

            return redirect('user_list')

    else:
        form = UserCreateForm()

    return render(
        request,
        'accounts/user_form.html',
        {'form': form}
    )


@role_required('ADMIN')
def user_update(request, pk):

    user = get_object_or_404(User, pk=pk)

    if request.method == 'POST':
        form = UserUpdateForm(
            request.POST,
            instance=user
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'تم تحديث بيانات المستخدم بنجاح.'
            )

            return redirect('user_list')

    else:
        form = UserUpdateForm(instance=user)

    return render(
        request,
        'accounts/user_form.html',
        {
            'form': form,
            'edit_mode': True,
            'target_user': user,
        }
    )


@role_required('ADMIN')
@require_POST
def user_toggle_active(request, pk):

    user = get_object_or_404(User, pk=pk)

    if user == request.user:
        messages.error(
            request,
            'لا يمكنك إيقاف حسابك الحالي.'
        )

        return redirect('user_list')

    user.is_active = not user.is_active
    user.save(update_fields=['is_active'])

    messages.success(
        request,
        'تم تحديث حالة الحساب.'
    )

    return redirect('user_list')


# ==========================================
# البحث التلقائي عن الكفيل بالاسم
# ==========================================

@role_required('ADMIN')
@require_GET
def find_sponsor(request):

    first_name = request.GET.get(
        'first_name', ''
    ).strip()

    last_name = request.GET.get(
        'last_name', ''
    ).strip()

    if not first_name or not last_name:
        return JsonResponse({
            'status': 'incomplete',
            'message': 'أدخلي الاسم الأول واسم العائلة.'
        })

    matched_sponsors = []

    for sponsor in Sponsor.objects.all():

        name_parts = sponsor.full_name.strip().split()

        if len(name_parts) < 2:
            continue

        sponsor_first_name = name_parts[0]
        sponsor_last_name = name_parts[-1]

        if (
            sponsor_first_name.casefold() == first_name.casefold()
            and sponsor_last_name.casefold() == last_name.casefold()
        ):
            matched_sponsors.append(sponsor)

    if not matched_sponsors:
        return JsonResponse({
            'status': 'not_found',
            'message': 'لا يوجد كفيل مسجل بهذا الاسم.'
        })

    if len(matched_sponsors) > 1:
        return JsonResponse({
            'status': 'multiple',
            'message': 'يوجد أكثر من كفيل بنفس الاسم، يرجى مراجعة السجلات.'
        })

    sponsor = matched_sponsors[0]

    if sponsor.user_id:
        return JsonResponse({
            'status': 'linked',
            'message': 'هذا الكفيل لديه حساب مستخدم بالفعل.'
        })

    return JsonResponse({
        'status': 'found',
        'phone': sponsor.phone,
        'email': sponsor.email or '',
        'message': 'تم العثور على بيانات الكفيل.'
    })


# ==========================================
# إدارة موظفي الجمعية
# ==========================================

EMPLOYEE_ROLES = [
    'ORPHAN_STAFF',
    'SPONSORSHIP_Staff',
    'ACCOUNTANT',
]


@role_required('ADMIN', 'MANAGER')
def employee_list(request):

    employees = User.objects.filter(
        role__in=EMPLOYEE_ROLES
    ).select_related('organization')

    if request.user.role == 'MANAGER':
        employees = employees.filter(
            organization=request.user.organization
        )

    employees = employees.order_by('-date_joined')

    return render(
        request,
        'accounts/employee_list.html',
        {'employees': employees}
    )


@role_required('MANAGER')
def employee_create(request):

    if not request.user.organization_id:
        messages.error(
            request,
            'حسابك غير مرتبط بجمعية.'
        )
        return redirect('home')

    if request.method == 'POST':
        form = EmployeeCreateForm(request.POST)

        if form.is_valid():
            employee = form.save(commit=False)

            employee.organization = request.user.organization
            employee.save()

            messages.success(
                request,
                'تم إنشاء حساب الموظف بنجاح.'
            )

            return redirect('employee_list')

    else:
        form = EmployeeCreateForm()

    return render(
        request,
        'accounts/employee_form.html',
        {'form': form}
    )


@role_required('MANAGER')
def employee_update(request, pk):

    employee = get_object_or_404(
        User,
        pk=pk,
        organization=request.user.organization,
        role__in=EMPLOYEE_ROLES
    )

    if request.method == 'POST':
        form = EmployeeUpdateForm(
            request.POST,
            instance=employee
        )

        if form.is_valid():
            updated_employee = form.save(commit=False)

            updated_employee.organization = request.user.organization
            updated_employee.save()

            messages.success(
                request,
                'تم تعديل بيانات الموظف بنجاح.'
            )

            return redirect('employee_list')

    else:
        form = EmployeeUpdateForm(instance=employee)

    return render(
        request,
        'accounts/employee_form.html',
        {
            'form': form,
            'edit_mode': True,
            'employee': employee,
        }
    )


@role_required('MANAGER')
@require_POST
def employee_toggle_active(request, pk):

    employee = get_object_or_404(
        User,
        pk=pk,
        organization=request.user.organization,
        role__in=EMPLOYEE_ROLES
    )

    if employee == request.user:
        messages.error(
            request,
            'لا يمكنك إيقاف حسابك الحالي.'
        )

        return redirect('employee_list')

    employee.is_active = not employee.is_active

    employee.save(update_fields=['is_active'])

    messages.success(
        request,
        'تم تحديث حالة الموظف.'
    )

    return redirect('employee_list')


# ==========================================
# الملف الشخصي
# ==========================================

@login_required
def profile(request):

    if request.method == 'POST':
        form = ProfileForm(
            request.POST,
            instance=request.user
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'تم تحديث الملف الشخصي بنجاح.'
            )

            return redirect('profile')

    else:
        form = ProfileForm(instance=request.user)

    return render(
        request,
        'accounts/profile.html',
        {'form': form}
    )


# ==========================================
# تغيير كلمة المرور
# ==========================================

@login_required
def change_password(request):

    if request.method == 'POST':
        form = PasswordChangeForm(
            user=request.user,
            data=request.POST
        )

        if form.is_valid():
            user = form.save()

            update_session_auth_hash(
                request,
                user
            )

            messages.success(
                request,
                'تم تغيير كلمة المرور بنجاح.'
            )

            return redirect('profile')

    else:
        form = PasswordChangeForm(user=request.user)

    return render(
        request,
        'accounts/change_password.html',
        {'form': form}
    )


