from accounts.decorators import role_required

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST

from .models import OrphanNeed
from .forms import OrphanNeedForm, OrphanNeedUpdateForm


# تحديد الاحتياجات حسب صلاحية المستخدم
def get_need_queryset(request):

    if request.user.role == 'ADMIN':
        return OrphanNeed.objects.all()

    if not request.user.organization:
        return OrphanNeed.objects.none()

    return OrphanNeed.objects.filter(
        orphan__organization=request.user.organization
    )


# عرض قائمة الاحتياجات
@role_required('ADMIN', 'ORPHAN_STAFF')
def need_list(request):

    needs = get_need_queryset(request).select_related(
        'orphan',
        'orphan__organization'
    ).order_by('-created_at')

    return render(
        request,
        'orphan_needs/need_list.html',
        {'needs': needs}
    )


# إضافة احتياج - موظف الأيتام فقط
@role_required('ORPHAN_STAFF')
def need_create(request):

    if not request.user.organization:
        messages.error(request, 'لا توجد جمعية مرتبطة بحسابك.')
        return redirect('need_list')

    if request.method == 'POST':

        form = OrphanNeedForm(
            request.POST,
            user=request.user
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'تم تسجيل الاحتياج بنجاح'
            )

            return redirect('need_list')

    else:

        form = OrphanNeedForm(user=request.user)

    return render(
        request,
        'orphan_needs/need_form.html',
        {'form': form}
    )


# تعديل احتياج - موظف الأيتام فقط
@role_required('ORPHAN_STAFF')
def need_update(request, pk):

    need = get_object_or_404(
        get_need_queryset(request),
        pk=pk
    )

    if request.method == 'POST':

        form = OrphanNeedUpdateForm(
            request.POST,
            instance=need,
            user=request.user
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'تم تعديل بيانات الاحتياج'
            )

            return redirect('need_list')

    else:

        form = OrphanNeedUpdateForm(
            instance=need,
            user=request.user
        )

    return render(
        request,
        'orphan_needs/need_form.html',
        {'form': form}
    )


# تغيير حالة الاحتياج - موظف الأيتام فقط
@role_required('ORPHAN_STAFF')
@require_POST
def need_provide(request, pk):

    need = get_object_or_404(
        get_need_queryset(request),
        pk=pk
    )

    if need.status == 'PENDING':

        need.status = 'PROVIDED'
        need.save()

        messages.success(
            request,
            'تم تحديث الاحتياج إلى تم توفيره'
        )

    else:

        messages.warning(
            request,
            'هذا الاحتياج تم توفيره بالفعل'
        )

    return redirect('need_list')
