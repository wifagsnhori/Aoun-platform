from accounts.decorators import role_required

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST

from .models import Payment
from .forms import PaymentForm, PaymentUpdateForm, SponsorPaymentForm

from notifications.models import Notification


# ==========================================
# تحديد المدفوعات حسب المستخدم
# ==========================================

def get_payment_queryset(request):

    if request.user.role == 'ADMIN':
        return Payment.objects.all()

    if request.user.role == 'SPONSOR':

        sponsor = getattr(request.user, 'sponsor_profile', None)

        if not sponsor:
            return Payment.objects.none()

        return Payment.objects.filter(
            sponsorship__sponsor=sponsor
        )

    if not request.user.organization_id:
        return Payment.objects.none()

    return Payment.objects.filter(
        organization=request.user.organization
    )


# ==========================================
# إشعار الكفيل
# ==========================================

def notify_sponsor(payment, title, message):

    sponsor_user = payment.sponsorship.sponsor.user

    if sponsor_user:

        Notification.objects.create(
            user=sponsor_user,
            title=title,
            message=message,
            notification_type='PAYMENT'
        )


# ==========================================
# عرض المدفوعات
# ==========================================

@role_required('ADMIN', 'MANAGER', 'ACCOUNTANT', 'SPONSOR')
def payment_list(request):

    payments = get_payment_queryset(request).select_related(
        'organization',
        'sponsorship',
        'sponsorship__sponsor',
        'sponsorship__orphan'
    ).order_by('-payment_date')

    return render(
        request,
        'payments/payment_list.html',
        {
            'payments': payments
        }
    )


# ==========================================
# تسجيل دفعة نقدية بواسطة موظف الحسابات
# ==========================================

@role_required('ACCOUNTANT')
def payment_create(request):

    if not request.user.organization_id:

        messages.error(
            request,
            'لا توجد جمعية مرتبطة بحسابك.'
        )

        return redirect('payment_list')

    if request.method == 'POST':

        form = PaymentForm(
            request.POST,
            user=request.user
        )

        if form.is_valid():

            payment = form.save(commit=False)

            payment.organization = request.user.organization
            payment.status = 'COMPLETED'
            payment.payment_method = 'CASH'

            payment.save()

            notify_sponsor(
                payment,
                'تم تسجيل دفعة كفالتك',
                'تم تسجيل استلام دفعتك النقدية بنجاح.'
            )

            messages.success(
                request,
                'تم تسجيل الدفعة النقدية بنجاح.'
            )

            return redirect('payment_list')

    else:

        form = PaymentForm(
            user=request.user
        )

    return render(
        request,
        'payments/payment_form.html',
        {
            'form': form
        }
    )


# ==========================================
# رفع إيصال تحويل إلكتروني بواسطة الكفيل
# ==========================================

@role_required('SPONSOR')
def sponsor_payment_create(request):

    sponsor = getattr(
        request.user,
        'sponsor_profile',
        None
    )

    if not sponsor:

        messages.error(
            request,
            'لا يوجد سجل كفيل مرتبط بحسابك.'
        )

        return redirect('home')

    if request.method == 'POST':

        form = SponsorPaymentForm(
            request.POST,
            request.FILES,
            sponsor=sponsor
        )

        if form.is_valid():

            payment = form.save(commit=False)

            payment.organization = payment.sponsorship.organization
            payment.payment_method = 'ELECTRONIC'
            payment.status = 'PENDING'

            payment.save()

            accountants = request.user.__class__.objects.filter(
                organization=payment.organization,
                role='ACCOUNTANT',
                is_active=True
            )

            for accountant in accountants:

                Notification.objects.create(
                    user=accountant,
                    title='تحويل إلكتروني جديد',
                    message=(
                        f'قام الكفيل {sponsor.full_name} '
                        'برفع إيصال تحويل إلكتروني ويحتاج إلى المراجعة.'
                    ),
                    notification_type='PAYMENT'
                )

            messages.success(
                request,
                'تم إرسال إيصال التحويل بنجاح، '
                'والدفعة الآن قيد مراجعة موظف الحسابات.'
            )

            return redirect('payment_list')

    else:

        form = SponsorPaymentForm(
            sponsor=sponsor
        )

    return render(
        request,
        'payments/payment_form.html',
        {
            'form': form
        }
    )


# ==========================================
# تعديل بيانات الدفعة بواسطة موظف الحسابات
# ==========================================

@role_required('ACCOUNTANT')
def payment_update(request, pk):

    payment = get_object_or_404(
        get_payment_queryset(request),
        pk=pk
    )

    if request.method == 'POST':

        form = PaymentUpdateForm(
            request.POST,
            request.FILES,
            instance=payment
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'تم تعديل بيانات الدفعة بنجاح.'
            )

            return redirect('payment_list')

    else:

        form = PaymentUpdateForm(
            instance=payment
        )

    return render(
        request,
        'payments/payment_form.html',
        {
            'form': form,
            'payment': payment
        }
    )


# ==========================================
# اعتماد استلام الدفعة
# ==========================================

@role_required('ACCOUNTANT')
@require_POST
def payment_complete(request, pk):

    payment = get_object_or_404(
        get_payment_queryset(request),
        pk=pk
    )

    if payment.status != 'PENDING':

        messages.warning(
            request,
            'هذه الدفعة تمت معالجتها مسبقاً.'
        )

        return redirect('payment_list')

    payment.status = 'COMPLETED'

    payment.save(
        update_fields=['status']
    )

    notify_sponsor(
        payment,
        'تم تأكيد دفعتك',
        'تحقق موظف الحسابات من وصول المبلغ وتم اعتماد الدفعة بنجاح.'
    )

    messages.success(
        request,
        'تم تأكيد استلام الدفعة بنجاح.'
    )

    return redirect('payment_list')


# ==========================================
# رفض الدفعة
# ==========================================

@role_required('ACCOUNTANT')
@require_POST
def payment_failed(request, pk):

    payment = get_object_or_404(
        get_payment_queryset(request),
        pk=pk
    )

    if payment.status != 'PENDING':

        messages.warning(
            request,
            'هذه الدفعة تمت معالجتها مسبقاً.'
        )

        return redirect('payment_list')

    payment.status = 'FAILED'

    payment.save(
        update_fields=['status']
    )

    notify_sponsor(
        payment,
        'تعذر اعتماد دفعتك',
        'لم يتم اعتماد الدفعة. يرجى التواصل مع الجمعية لمعرفة التفاصيل.'
    )

    messages.warning(
        request,
        'تم رفض الدفعة.'
    )

    return redirect('payment_list')
