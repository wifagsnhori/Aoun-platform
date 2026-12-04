from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST

from .models import Orphan
from .forms import OrphanForm

from accounts.decorators import role_required


# تحديد الأيتام حسب الجمعية
def get_orphan_queryset(request):

    if request.user.role == 'ADMIN':
        return Orphan.objects.all()

    if not request.user.organization:
        return Orphan.objects.none()

    return Orphan.objects.filter(
        organization=request.user.organization
    )


# البحث عن يتيم مكرر
def check_duplicate_orphan(orphan, organization, exclude_pk=None):

    queryset = Orphan.objects.filter(
        full_name__iexact=orphan.full_name.strip(),
        date_of_birth=orphan.date_of_birth,
        guardian_phone=orphan.guardian_phone.strip()
    )

    if exclude_pk:
        queryset = queryset.exclude(pk=exclude_pk)

    same_org = queryset.filter(
        organization=organization
    ).exists()

    other_org = queryset.exclude(
        organization=organization
    ).exists()

    return same_org, other_org


# عرض قائمة الأيتام
@role_required('ADMIN', 'MANAGER', 'ORPHAN_STAFF')
def orphan_list(request):

    orphans = get_orphan_queryset(request)

    return render(
        request,
        'orphans/orphan_list.html',
        {'orphans': orphans}
    )


# تسجيل يتيم جديد - موظف الأيتام فقط
@role_required('ORPHAN_STAFF')
def orphan_create(request):

    if not request.user.organization:
        messages.error(request, 'لا توجد جمعية مرتبطة بحسابك.')
        return redirect('orphan_list')

    if request.method == 'POST':

        form = OrphanForm(
            request.POST,
            user=request.user
        )

        if form.is_valid():

            orphan = form.save(commit=False)
            orphan.organization = request.user.organization

            same_org, other_org = check_duplicate_orphan(
                orphan,
                orphan.organization
            )

            if same_org:
                messages.error(
                    request,
                    'هذا اليتيم مسجل مسبقاً في جمعيتكم. '
                    'يرجى مراجعة البيانات.'
                )

            elif other_org:
                messages.warning(
                    request,
                    'توجد احتمالية لتكرار هذا اليتيم في جمعية أخرى. '
                    'يرجى مراجعة مدير النظام قبل إتمام التسجيل.'
                )

            else:
                orphan.save()

                messages.success(
                    request,
                    'تم تسجيل اليتيم بنجاح.'
                )

                return redirect('orphan_list')

    else:
        form = OrphanForm(user=request.user)

    return render(
        request,
        'orphans/orphan_form.html',
        {
            'form': form,
            'title': 'تسجيل يتيم جديد'
        }
    )


# تعديل بيانات يتيم - موظف الأيتام فقط
@role_required('ORPHAN_STAFF')
def orphan_update(request, pk):

    orphan = get_object_or_404(
        get_orphan_queryset(request),
        pk=pk
    )

    if request.method == 'POST':

        form = OrphanForm(
            request.POST,
            instance=orphan,
            user=request.user
        )

        if form.is_valid():

            updated_orphan = form.save(commit=False)
            updated_orphan.organization = request.user.organization

            same_org, other_org = check_duplicate_orphan(
                updated_orphan,
                updated_orphan.organization,
                exclude_pk=orphan.pk
            )

            if same_org:
                messages.error(
                    request,
                    'لا يمكن التعديل لأن البيانات تطابق سجلاً آخر '
                    'داخل الجمعية.'
                )

            elif other_org:
                messages.warning(
                    request,
                    'توجد احتمالية لتكرار بيانات اليتيم في جمعية أخرى. '
                    'يرجى مراجعة مدير النظام.'
                )

            else:
                updated_orphan.save()

                messages.success(
                    request,
                    'تم تعديل بيانات اليتيم بنجاح.'
                )

                return redirect('orphan_list')

    else:
        form = OrphanForm(
            instance=orphan,
            user=request.user
        )

    return render(
        request,
        'orphans/orphan_form.html',
        {
            'form': form,
            'title': 'تعديل بيانات اليتيم'
        }
    )


# إيقاف اليتيم - موظف الأيتام فقط
@role_required('ORPHAN_STAFF')
@require_POST
def orphan_deactivate(request, pk):

    orphan = get_object_or_404(
        get_orphan_queryset(request),
        pk=pk
    )

    orphan.status = 'INACTIVE'
    orphan.save()

    messages.success(
        request,
        'تم إيقاف سجل اليتيم بنجاح.'
    )

    return redirect('orphan_list')
