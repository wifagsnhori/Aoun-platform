
from accounts.decorators import role_required

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.db import transaction

from .models import Notification
from .forms import NotificationForm
from accounts.models import User


# الإشعارات الخاصة بالمستخدم الحالي
def get_notification_queryset(request):
    return Notification.objects.filter(user=request.user)


# عرض الإشعارات
@role_required(
    'ADMIN', 'MANAGER', 'ORPHAN_STAFF',
    'SPONSORSHIP_Staff', 'ACCOUNTANT', 'SPONSOR'
)
def notification_list(request):

    notifications = get_notification_queryset(
        request
    ).order_by('-created_at')

    return render(
        request,
        'notifications/notification_list.html',
        {'notifications': notifications}
    )


# إنشاء إشعار جديد
@role_required('ADMIN', 'MANAGER')
def notification_create(request):

    if request.user.role == 'MANAGER' and not request.user.organization_id:
        messages.error(request, 'لا توجد جمعية مرتبطة بحسابك.')
        return redirect('notification_list')

    if request.method == 'POST':

        form = NotificationForm(
            request.POST,
            user=request.user
        )

        if form.is_valid():

            scope = form.cleaned_data['recipient_scope']
            recipient = form.cleaned_data['user']

            title = form.cleaned_data['title']
            message_text = form.cleaned_data['message']
            notification_type = form.cleaned_data['notification_type']

            # ==================================
            # مدير النظام
            # ==================================

            if request.user.role == 'ADMIN':

                if scope == 'ALL_PLATFORM':

                    recipients = User.objects.filter(
                        is_active=True
                    ).exclude(
                        pk=request.user.pk
                    )

                elif scope == 'ALL_MANAGERS':

                    recipients = User.objects.filter(
                        role='MANAGER',
                        is_active=True
                    )

                elif scope == 'SINGLE' and recipient:

                    recipients = User.objects.filter(
                        pk=recipient.pk,
                        is_active=True
                    )

                else:
                    messages.error(
                        request,
                        'اختيار المستلمين غير صحيح.'
                    )
                    return redirect('notification_create')

            # ==================================
            # مدير الجمعية
            # ==================================

            elif request.user.role == 'MANAGER':

                if scope == 'ALL':

                    recipients = User.objects.filter(
                        organization_id=request.user.organization_id,
                        role__in=[
                            'ORPHAN_STAFF',
                            'SPONSORSHIP_Staff',
                            'ACCOUNTANT',
                        ],
                        is_active=True
                    )

                elif scope == 'SINGLE' and recipient:

                    if (
                        recipient.organization_id != request.user.organization_id
                        or recipient.role not in [
                            'ORPHAN_STAFF',
                            'SPONSORSHIP_Staff',
                            'ACCOUNTANT',
                        ]
                        or not recipient.is_active
                    ):
                        messages.error(
                            request,
                            'لا يمكنك إرسال إشعار خارج نطاق جمعيتك.'
                        )
                        return redirect('notification_create')

                    recipients = User.objects.filter(
                        pk=recipient.pk,
                        is_active=True
                    )

                else:
                    messages.error(
                        request,
                        'اختيار المستلمين غير صحيح.'
                    )
                    return redirect('notification_create')

            else:
                return redirect('notification_list')

            # ==================================
            # تنفيذ الإرسال
            # ==================================

            if not recipients.exists():

                messages.warning(
                    request,
                    'لا يوجد مستخدمون نشطون لإرسال الإشعار إليهم.'
                )

                return redirect('notification_create')

            with transaction.atomic():

                Notification.objects.bulk_create([
                    Notification(
                        user=employee,
                        title=title,
                        message=message_text,
                        notification_type=notification_type
                    )
                    for employee in recipients
                ])

            messages.success(
                request,
                'تم إرسال الإشعار بنجاح.'
            )

            return redirect('notification_list')

    else:

        form = NotificationForm(
            user=request.user
        )

    return render(
        request,
        'notifications/notification_form.html',
        {'form': form}
    )


# تحديد الإشعار كمقروء
@role_required(
    'ADMIN', 'MANAGER', 'ORPHAN_STAFF',
    'SPONSORSHIP_Staff', 'ACCOUNTANT', 'SPONSOR'
)
@require_POST
def notification_mark_read(request, pk):

    notification = get_object_or_404(
        get_notification_queryset(request),
        pk=pk
    )

    notification.is_read = True

    notification.save(
        update_fields=['is_read']
    )

    messages.success(
        request,
        'تم تحديد الإشعار كمقروء.'
    )

    return redirect('notification_list')


# حذف الإشعار
@role_required(
    'ADMIN', 'MANAGER', 'ORPHAN_STAFF',
    'SPONSORSHIP_Staff', 'ACCOUNTANT', 'SPONSOR'
)
@require_POST
def notification_delete(request, pk):

    notification = get_object_or_404(
        get_notification_queryset(request),
        pk=pk
    )

    notification.delete()

    messages.success(
        request,
        'تم حذف الإشعار بنجاح.'
    )

    return redirect('notification_list')
