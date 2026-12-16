
from accounts.decorators import role_required
from accounts.models import User

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST, require_GET
from django.db import transaction
from django.utils.crypto import get_random_string
from django.contrib.auth.hashers import make_password, check_password
from django.utils import timezone
from django.http import JsonResponse

from decimal import Decimal, InvalidOperation

from .models import SponsorshipRequest
from .forms import SponsorshipRequestForm

from sponsors.models import Sponsor
from sponsorships.models import Sponsorship
from notifications.models import Notification
from organizations.models import Organization

from dashboard.ai.sponsor_matching import get_available_orphans


def get_user_sponsor(user):
    if not user or not user.is_authenticated:
        return None

    sponsor = Sponsor.objects.filter(user_id=user.pk).first()

    if sponsor:
        return sponsor

    phone = (user.phone or '').strip()

    if not phone:
        return None

    matches = Sponsor.objects.filter(phone=phone)

    if matches.count() != 1:
        return None

    sponsor = matches.first()

    if sponsor.user_id not in (None, user.pk):
        return None

    return sponsor


def link_legacy_requests_to_sponsor(user):
    if not user or user.role != 'SPONSOR':
        return

    sponsor = get_user_sponsor(user)

    if not sponsor:
        return

    SponsorshipRequest.objects.filter(
        sponsor__isnull=True,
        applicant_phone=sponsor.phone
    ).update(sponsor=sponsor)


def notify_sponsorship_staff(sponsorship_request, current_user=None):
    staff_users = User.objects.filter(
        organization=sponsorship_request.organization,
        role='SPONSORSHIP_Staff',
        is_active=True
    )

    if current_user:
        staff_users = staff_users.exclude(pk=current_user.pk)

    for staff in staff_users:
        Notification.objects.create(
            user=staff,
            title='طلب كفالة جديد',
            message=(
                f'تم تقديم طلب كفالة جديد بواسطة '
                f'{sponsorship_request.applicant_name}.'
            ),
            notification_type='REQUEST'
        )


def get_request_queryset(request):
    if request.user.role == 'ADMIN':
        return SponsorshipRequest.objects.all()

    if not request.user.organization_id:
        return SponsorshipRequest.objects.none()

    return SponsorshipRequest.objects.filter(
        organization=request.user.organization
    )


@role_required('ADMIN', 'MANAGER', 'SPONSORSHIP_Staff')
def request_list(request):
    requests = get_request_queryset(request).select_related(
        'organization',
        'orphan',
        'sponsor'
    ).order_by('-request_date')

    return render(
        request,
        'sponsorship_request/request_list.html',
        {'requests': requests}
    )


def request_create(request):
    allowed_roles = [
        'ADMIN',
        'MANAGER',
        'SPONSORSHIP_Staff',
        'SPONSOR',
        'ORPHAN_STAFF'
    ]

    if request.user.is_authenticated:
        if request.user.role not in allowed_roles:
            return redirect('home')

    if request.method == 'POST':
        form = SponsorshipRequestForm(
            request.POST,
            user=request.user
        )

        if form.is_valid():
            try:
                with transaction.atomic():
                    sponsorship_request = form.save(commit=False)

                    follow_up_token = get_random_string(32)

                    sponsorship_request.follow_up_token_hash = (
                        make_password(follow_up_token)
                    )

                    sponsorship_request.save()

                    notify_sponsorship_staff(
                        sponsorship_request,
                        current_user=(
                            request.user
                            if request.user.is_authenticated
                            else None
                        )
                    )

                    if (
                        request.user.is_authenticated
                        and request.user.role == 'SPONSOR'
                    ):
                        link_legacy_requests_to_sponsor(request.user)

                return render(
                    request,
                    'sponsorship_request/request_form.html',
                    {
                        'form': form,
                        'success': True,
                        'request_number': sponsorship_request.request_number,
                        'follow_up_token': follow_up_token,
                    }
                )

            except Exception as error:
                messages.error(
                    request,
                    f'تعذر حفظ الطلب: {error}'
                )

    else:
        form = SponsorshipRequestForm(user=request.user)

    return render(
        request,
        'sponsorship_request/request_form.html',
        {'form': form}
    )


def public_request_create(request, slug):
    """
    تقديم طلب كفالة من الصفحة العامة لجمعية محددة.
    """

    organization = get_object_or_404(
        Organization,
        slug=slug,
        status='ACTIVE'
    )

    allowed_roles = [
        'ADMIN',
        'MANAGER',
        'SPONSORSHIP_Staff',
        'SPONSOR'
    ]

    if request.user.is_authenticated:
        if request.user.role not in allowed_roles:
            return redirect('home')

        if (
            request.user.role in ['MANAGER', 'SPONSORSHIP_Staff']
            and request.user.organization_id != organization.pk
        ):
            messages.error(
                request,
                'لا يمكنك تقديم طلب عبر صفحة جمعية أخرى.'
            )
            return redirect(
                'organization_public_page',
                slug=organization.slug
            )

    if request.method == 'POST':
        form = SponsorshipRequestForm(
            request.POST,
            user=request.user,
            public_organization=organization
        )

        if form.is_valid():
            try:
                with transaction.atomic():

                    sponsorship_request = form.save(commit=False)

                    sponsorship_request.organization = organization

                    follow_up_token = get_random_string(32)

                    sponsorship_request.follow_up_token_hash = (
                        make_password(follow_up_token)
                    )

                    sponsorship_request.save()

                    notify_sponsorship_staff(
                        sponsorship_request,
                        current_user=(
                            request.user
                            if request.user.is_authenticated
                            else None
                        )
                    )

                    if (
                        request.user.is_authenticated
                        and request.user.role == 'SPONSOR'
                    ):
                        link_legacy_requests_to_sponsor(
                            request.user
                        )

                return render(
                    request,
                    'sponsorship_request/public_request_form.html',
                    {
                        'form': form,
                        'organization': organization,
                        'success': True,
                        'request_number': (
                            sponsorship_request.request_number
                        ),
                        'follow_up_token': follow_up_token,
                    }
                )

            except Exception:
                messages.error(
                    request,
                    'تعذر إرسال طلب الكفالة. يرجى المحاولة مرة أخرى.'
                )

    else:
        form = SponsorshipRequestForm(
            user=request.user,
            public_organization=organization
        )

    return render(
        request,
        'sponsorship_request/public_request_form.html',
        {
            'form': form,
            'organization': organization,
        }
    )


@require_GET
def public_matching_orphans(request, slug):
    """
    المطابقة الذكية للأيتام داخل الجمعية صاحبة الصفحة العامة فقط.
    """

    organization = get_object_or_404(
        Organization,
        slug=slug,
        status='ACTIVE'
    )

    allowed_roles = [
        'ADMIN',
        'MANAGER',
        'SPONSORSHIP_Staff',
        'SPONSOR'
    ]

    if request.user.is_authenticated:

        if request.user.role not in allowed_roles:
            return JsonResponse(
                {'results': []},
                status=403
            )

        if (
            request.user.role in ['MANAGER', 'SPONSORSHIP_Staff']
            and request.user.organization_id != organization.pk
        ):
            return JsonResponse(
                {'results': []},
                status=403
            )

    try:
        monthly_amount = Decimal(
            request.GET.get('monthly_amount', '0')
        )

        age_min_value = request.GET.get('preferred_age_min')
        age_max_value = request.GET.get('preferred_age_max')

        age_min = int(age_min_value) if age_min_value else None
        age_max = int(age_max_value) if age_max_value else None

        gender = request.GET.get('preferred_gender', '')

    except (ValueError, InvalidOperation, TypeError):
        return JsonResponse({'results': []})

    if monthly_amount <= 0:
        return JsonResponse({'results': []})

    if (
        age_min is not None
        and age_max is not None
        and age_min > age_max
    ):
        return JsonResponse({'results': []})

    matching = get_available_orphans(
        monthly_amount=monthly_amount,
        preferred_age_min=age_min,
        preferred_age_max=age_max,
        preferred_gender=gender,
        organization=organization
    )

    results = []

    for item in matching:
        results.append({
            'id': item['orphan'].id,
            'label': f"يتيم - العمر {item['age']} سنة",
            'age': item['age'],
            'gender': item['orphan'].get_gender_display(),
            'organization': item['organization']
        })

    return JsonResponse({'results': results})


@require_GET
def matching_orphans(request):
    """
    المطابقة الذكية للأيتام مع ضمان عزل بيانات الجمعيات.
    الكفيل والزائر يجب أن يحددا الجمعية أولاً.
    """

    allowed_roles = [
        'ADMIN',
        'MANAGER',
        'SPONSORSHIP_Staff',
        'SPONSOR',
        'ORPHAN_STAFF'
    ]

    is_authenticated = request.user.is_authenticated
    user_role = request.user.role if is_authenticated else None

    if is_authenticated and user_role not in allowed_roles:
        return JsonResponse({'results': []}, status=403)

    try:
        monthly_amount = Decimal(
            request.GET.get('monthly_amount', '0')
        )

        age_min = request.GET.get('preferred_age_min')
        age_max = request.GET.get('preferred_age_max')

        age_min = int(age_min) if age_min else None
        age_max = int(age_max) if age_max else None

        gender = request.GET.get('preferred_gender', '')
        organization_id = request.GET.get('organization')

    except (ValueError, InvalidOperation, TypeError):
        return JsonResponse({'results': []})

    if monthly_amount <= 0:
        return JsonResponse({'results': []})

    if (
        age_min is not None
        and age_max is not None
        and age_min > age_max
    ):
        return JsonResponse({'results': []})

    organization = None

    # موظفو الجمعية: المطابقة داخل جمعيتهم فقط
    if user_role in [
        'MANAGER',
        'SPONSORSHIP_Staff',
        'ORPHAN_STAFF'
    ]:
        if not request.user.organization_id:
            return JsonResponse({'results': []}, status=403)

        organization = request.user.organization

    # الكفيل والزائر: يجب تحديد جمعية
    elif user_role != 'ADMIN':
        if not organization_id:
            return JsonResponse({'results': []})

        organization = Organization.objects.filter(
            pk=organization_id,
            status='ACTIVE'
        ).first()

        if not organization:
            return JsonResponse({'results': []})

    # المدير العام يمكنه المطابقة على مستوى المنصة
    elif organization_id:
        organization = Organization.objects.filter(
            pk=organization_id,
            status='ACTIVE'
        ).first()

        if not organization:
            return JsonResponse({'results': []})

    matching = get_available_orphans(
        monthly_amount=monthly_amount,
        preferred_age_min=age_min,
        preferred_age_max=age_max,
        preferred_gender=gender,
        organization=organization
    )

    results = []

    for item in matching:
        results.append({
            'id': item['orphan'].id,
            'label': f"يتيم - العمر {item['age']} سنة",
            'age': item['age'],
            'gender': item['orphan'].get_gender_display(),
            'organization': item['organization']
        })

    return JsonResponse({'results': results})


def request_track(request):
    result = None
    error = None

    if request.method == 'POST':
        request_number = request.POST.get(
            'request_number', ''
        ).strip()

        follow_up_token = request.POST.get(
            'follow_up_token', ''
        ).strip()

        try:
            sponsorship_request = SponsorshipRequest.objects.get(
                request_number=request_number
            )

            if not check_password(
                follow_up_token,
                sponsorship_request.follow_up_token_hash
            ):
                error = 'رقم الطلب أو رمز المتابعة غير صحيح.'
            else:
                result = sponsorship_request

        except SponsorshipRequest.DoesNotExist:
            error = 'رقم الطلب أو رمز المتابعة غير صحيح.'

    return render(
        request,
        'sponsorship_request/request_track.html',
        {
            'result': result,
            'error': error,
        }
    )


def generate_sponsor_username(phone):
    digits = ''.join(
        character for character in phone
        if character.isdigit()
    )

    base_username = f'sponsor_{digits[-8:]}'

    username = base_username
    counter = 1

    while User.objects.filter(username=username).exists():
        username = f'{base_username}_{counter}'
        counter += 1

    return username


def find_request_sponsor(sponsorship_request):
    phone = sponsorship_request.applicant_phone.strip()

    sponsors = Sponsor.objects.filter(
        phone=phone
    ).select_related('user')

    if sponsors.count() > 1:
        raise ValueError(
            'يوجد أكثر من سجل كفيل بنفس رقم الهاتف. '
            'يرجى مراجعة السجلات قبل قبول الطلب.'
        )

    return sponsors.first()


def create_or_link_sponsor_account(sponsorship_request):
    phone = sponsorship_request.applicant_phone.strip()
    organization = sponsorship_request.organization

    sponsor = find_request_sponsor(sponsorship_request)

    user = None
    new_account = False

    if sponsor and sponsor.user_id:
        user = sponsor.user

        if user.role != 'SPONSOR':
            raise ValueError(
                'سجل الكفيل مرتبط بحساب ليس من نوع كفيل.'
            )

    if not user:
        matching_users = User.objects.filter(
            phone=phone,
            role='SPONSOR'
        )

        if matching_users.count() > 1:
            raise ValueError(
                'يوجد أكثر من حساب كفيل بنفس رقم الهاتف.'
            )

        user = matching_users.first()

    if not user:
        user = User(
            username=generate_sponsor_username(phone),
            first_name=sponsorship_request.applicant_name,
            phone=phone,
            email=sponsorship_request.applicant_email or '',
            role='SPONSOR',
            is_active=True
        )

        user.set_unusable_password()
        user.save()

        new_account = True

    if not sponsor:
        sponsor = Sponsor.objects.create(
            organization=organization,
            full_name=sponsorship_request.applicant_name,
            phone=phone,
            email=sponsorship_request.applicant_email or ''
        )

    if sponsor.user_id and sponsor.user_id != user.id:
        raise ValueError(
            'سجل الكفيل مرتبط بحساب مستخدم آخر.'
        )

    if not sponsor.user_id:
        sponsor.user = user
        sponsor.save(update_fields=['user'])

    sponsor.organizations.add(organization)

    sponsorship_request.sponsor = sponsor
    sponsorship_request.save(update_fields=['sponsor'])

    link_legacy_requests_to_sponsor(user)

    return user, sponsor, new_account


@role_required('SPONSORSHIP_Staff')
@require_POST
def request_update_status(request, pk, status):
    if status not in ['APPROVED', 'REJECTED']:
        messages.error(request, 'حالة الطلب غير صحيحة.')
        return redirect('request_list')

    sponsorship_request = get_object_or_404(
        get_request_queryset(request),
        pk=pk
    )

    if sponsorship_request.status != 'PENDING':
        messages.warning(
            request,
            'تمت معالجة هذا الطلب مسبقاً.'
        )
        return redirect('request_list')

    if status == 'REJECTED':
        sponsorship_request.status = 'REJECTED'
        sponsorship_request.save(update_fields=['status'])

        messages.success(request, 'تم رفض طلب الكفالة.')
        return redirect('request_list')

    if not sponsorship_request.orphan_id:
        messages.error(
            request,
            'لا يمكن قبول الطلب دون تحديد يتيم.'
        )
        return redirect('request_list')

    if (
        sponsorship_request.orphan.organization_id
        != sponsorship_request.organization_id
    ):
        messages.error(
            request,
            'اليتيم لا يتبع الجمعية المحددة في الطلب.'
        )
        return redirect('request_list')

    if sponsorship_request.orphan.status != 'ACTIVE':
        messages.error(
            request,
            'لا يمكن كفالة يتيم غير نشط.'
        )
        return redirect('request_list')

    try:
        with transaction.atomic():
            if Sponsorship.objects.filter(
                orphan=sponsorship_request.orphan,
                status='ACTIVE'
            ).exists():
                raise ValueError(
                    'هذا اليتيم لديه كفالة نشطة بالفعل.'
                )

            user, sponsor, new_account = (
                create_or_link_sponsor_account(
                    sponsorship_request
                )
            )

            Sponsorship.objects.create(
                organization=sponsorship_request.organization,
                sponsor=sponsor,
                orphan=sponsorship_request.orphan,
                request=sponsorship_request,
                monthly_amount=sponsorship_request.monthly_amount,
                start_date=timezone.localdate(),
                status='ACTIVE'
            )

            sponsorship_request.status = 'APPROVED'
            sponsorship_request.save(update_fields=['status'])

            Notification.objects.create(
                user=user,
                title='تم قبول طلب الكفالة',
                message=(
                    'تم قبول طلب الكفالة وإنشاء الكفالة بنجاح. '
                    'يمكنك متابعة كفالتك من حسابك.'
                ),
                notification_type='REQUEST'
            )

    except ValueError as error:
        messages.error(request, str(error))
        return redirect('request_list')

    if new_account:
        messages.success(
            request,
            (
                'تم قبول الطلب وإنشاء الكفالة وحساب الكفيل بنجاح. '
                'يحتاج الحساب إلى إكمال التفعيل قبل تسجيل الدخول.'
            )
        )
    else:
        messages.success(
            request,
            'تم قبول الطلب وإنشاء الكفالة وربطها بحساب الكفيل الموجود.'
        )

    return redirect('request_list')
