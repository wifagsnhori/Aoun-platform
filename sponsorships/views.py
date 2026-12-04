
from accounts.decorators import role_required

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST

from .models import Sponsorship
from .forms import SponsorshipUpdateForm


# ==========================================
# تحديد الكفالات حسب صلاحية المستخدم والجمعية
# ==========================================

def get_sponsorship_queryset(request):

    if request.user.role == 'ADMIN':
        return Sponsorship.objects.all()

    if not request.user.organization_id:
        return Sponsorship.objects.none()

    return Sponsorship.objects.filter(
        organization=request.user.organization
    )


# ==========================================
# عرض الكفالات
# ==========================================

@role_required('ADMIN', 'MANAGER', 'SPONSORSHIP_Staff')
def sponsorship_list(request):

    sponsorships = get_sponsorship_queryset(request).select_related(
        'organization',
        'sponsor',
        'orphan',
        'request'
    ).order_by('-created_at')

    return render(
        request,
        'sponsorships/sponsorship_list.html',
        {
            'sponsorships': sponsorships
        }
    )


# ==========================================
# مسار قديم لإنشاء كفالة من طلب مقبول
# ==========================================
# لم نعد ننشئ الكفالة من هنا؛
# لأنها تُنشأ تلقائياً عند قبول الطلب.

@role_required('SPONSORSHIP_Staff')
def sponsorship_create_from_request(request, request_id):

    messages.info(
        request,
        'تُنشأ الكفالة تلقائياً عند قبول طلب الكفالة.'
    )

    return redirect('sponsorship_list')


# ==========================================
# تعديل بيانات الكفالة
# ==========================================

@role_required('SPONSORSHIP_Staff')
def sponsorship_update(request, pk):

    sponsorship = get_object_or_404(
        get_sponsorship_queryset(request),
        pk=pk
    )

    if request.method == 'POST':

        form = SponsorshipUpdateForm(
            request.POST,
            instance=sponsorship
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'تم تعديل بيانات الكفالة بنجاح.'
            )

            return redirect('sponsorship_list')

    else:

        form = SponsorshipUpdateForm(
            instance=sponsorship
        )

    return render(
        request,
        'sponsorships/sponsorship_form.html',
        {
            'form': form,
            'sponsorship': sponsorship
        }
    )


# ==========================================
# إنهاء الكفالة
# ==========================================

@role_required('SPONSORSHIP_Staff')
@require_POST
def sponsorship_end(request, pk):

    sponsorship = get_object_or_404(
        get_sponsorship_queryset(request),
        pk=pk
    )

    if sponsorship.status in ['ACTIVE', 'SUSPENDED']:

        sponsorship.status = 'ENDED'

        sponsorship.save(
            update_fields=['status']
        )

        messages.success(
            request,
            'تم إنهاء الكفالة بنجاح.'
        )

    else:

        messages.warning(
            request,
            'الكفالة منتهية بالفعل.'
        )

    return redirect('sponsorship_list')


# ==========================================
# إيقاف الكفالة
# ==========================================

@role_required('SPONSORSHIP_Staff')
@require_POST
def sponsorship_suspend(request, pk):

    sponsorship = get_object_or_404(
        get_sponsorship_queryset(request),
        pk=pk
    )

    if sponsorship.status == 'ACTIVE':

        sponsorship.status = 'SUSPENDED'

        sponsorship.save(
            update_fields=['status']
        )

        messages.success(
            request,
            'تم إيقاف الكفالة بنجاح.'
        )

    else:

        messages.warning(
            request,
            'لا يمكن إيقاف هذه الكفالة.'
        )

    return redirect('sponsorship_list')
