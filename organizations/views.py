from accounts.decorators import role_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q

from .models import Organization
from .forms import OrganizationForm, OrganizationManagerForm

from accounts.models import User
from sponsors.models import Sponsor
from sponsorship_request.models import SponsorshipRequest
from sponsorships.models import Sponsorship
from payments.models import Payment
from orphan_needs.models import OrphanNeed


@role_required('ADMIN', 'MANAGER')
def organization_list(request):

    if request.user.role == 'ADMIN':
        organizations = Organization.objects.all()

    elif request.user.organization:
        organizations = Organization.objects.filter(
            id=request.user.organization.id
        )

    else:
        organizations = Organization.objects.none()

    context = {
        'organizations': organizations,
    }

    return render(
        request,
        'organizations/organization_list.html',
        context
    )


# ==========================================
# تفاصيل الجمعية - مدير النظام للعرض فقط
# ==========================================

@role_required('ADMIN')
def organization_detail(request, pk):

    organization = get_object_or_404(
        Organization,
        pk=pk
    )

    employees = User.objects.filter(
        organization=organization,
        role__in=[
            'MANAGER',
            'ORPHAN_STAFF',
            'SPONSORSHIP_Staff',
            'ACCOUNTANT',
        ]
    ).order_by('role', 'username')

    orphans = organization.orphans.all().order_by('full_name')

    needs = OrphanNeed.objects.filter(
        orphan__organization=organization
    ).select_related(
        'orphan'
    ).order_by('-created_at')

    sponsors = Sponsor.objects.filter(
        Q(organization=organization) |
        Q(organizations=organization)
    ).distinct().order_by('full_name')

    requests = SponsorshipRequest.objects.filter(
        organization=organization
    ).select_related(
        'orphan',
        'sponsor'
    ).order_by('-request_date')

    sponsorships = Sponsorship.objects.filter(
        organization=organization
    ).select_related(
        'orphan',
        'sponsor'
    ).order_by('-created_at')

    payments = Payment.objects.filter(
        organization=organization
    ).select_related(
        'sponsorship',
        'sponsorship__orphan',
        'sponsorship__sponsor'
    ).order_by('-payment_date')

    context = {
        'organization': organization,
        'employees': employees,
        'orphans': orphans,
        'needs': needs,
        'sponsors': sponsors,
        'requests': requests,
        'sponsorships': sponsorships,
        'payments': payments,

        'employees_count': employees.count(),
        'orphans_count': orphans.count(),
        'needs_count': needs.count(),
        'sponsors_count': sponsors.count(),
        'requests_count': requests.count(),
        'sponsorships_count': sponsorships.count(),
        'payments_count': payments.count(),
    }

    return render(
        request,
        'organizations/organization_detail.html',
        context
    )


@role_required('ADMIN')
def organization_create(request):

    if request.method == 'POST':
        form = OrganizationForm(request.POST, request.FILES)

        if form.is_valid():
            form.save()
            messages.success(request, 'تمت إضافة الجمعية بنجاح')
            return redirect('organization_list')

    else:
        form = OrganizationForm()

    return render(
        request,
        'organizations/organization_form.html',
        {'form': form}
    )


@role_required('ADMIN', 'MANAGER')
def organization_update(request, pk):

    if request.user.role == 'ADMIN':

        organization = get_object_or_404(
            Organization,
            pk=pk
        )

        FormClass = OrganizationForm

    else:

        if not request.user.organization:
            messages.error(request, 'لا توجد جمعية مرتبطة بحسابك.')
            return redirect('organization_list')

        organization = get_object_or_404(
            Organization,
            pk=pk,
            id=request.user.organization.id
        )

        FormClass = OrganizationManagerForm

    if request.method == 'POST':

        form = FormClass(
            request.POST,
            request.FILES,
            instance=organization
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'تم تعديل بيانات الجمعية بنجاح'
            )

            if request.user.role == 'MANAGER':
                return redirect('home')

            return redirect('organization_list')

    else:

        form = FormClass(instance=organization)

    return render(
        request,
        'organizations/organization_form.html',
        {'form': form}
    )


# ==========================================
# إيقاف وإعادة تفعيل الجمعية
# ==========================================

@role_required('ADMIN')
def organization_suspend(request, pk):

    organization = get_object_or_404(
        Organization,
        pk=pk
    )

    if request.method == 'POST':

        if organization.status == 'ACTIVE':

            organization.status = 'SUSPENDED'

            messages.success(
                request,
                'تم إيقاف الجمعية بنجاح'
            )

        else:

            organization.status = 'ACTIVE'

            messages.success(
                request,
                'تمت إعادة تفعيل الجمعية بنجاح'
            )

        organization.save(update_fields=['status'])

        return redirect('organization_list')

    return render(
        request,
        'organizations/organization_confirm_suspend.html',
        {'organization': organization}
    )


# ==========================================
# الواجهة العامة للجمعية
# ==========================================

def organization_public_page(request, slug):

    organization = get_object_or_404(
        Organization,
        slug=slug,
        status='ACTIVE'
    )

    # عدد الأيتام المسجلين بالجمعية
    orphans_count = organization.orphans.count()

    # عدد الأيتام الذين لديهم كفالات نشطة
    sponsored_orphans_count = Sponsorship.objects.filter(
        organization=organization,
        status='ACTIVE'
    ).values('orphan_id').distinct().count()

    # عدد الكفلاء المرتبطين بالجمعية دون تكرار
    sponsors_count = Sponsor.objects.filter(
        Q(organization=organization) |
        Q(organizations=organization)
    ).distinct().count()

    # إجمالي طلبات الكفالة الخاصة بالجمعية
    requests_count = SponsorshipRequest.objects.filter(
        organization=organization
    ).count()

    context = {
        'organization': organization,

        'orphans_count': orphans_count,
        'sponsored_orphans_count': sponsored_orphans_count,
        'sponsors_count': sponsors_count,
        'requests_count': requests_count,
    }

    return render(
        request,
        'organizations/public_page.html',
        context
    )

