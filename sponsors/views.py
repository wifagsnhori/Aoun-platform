
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q
from django.db import transaction

from accounts.decorators import role_required

from .models import Sponsor
from .form import SponsorForm


# ==========================================
# تحديد الكفلاء حسب صلاحية المستخدم والجمعية
# ==========================================

def get_sponsor_queryset(request):

    if request.user.role == 'ADMIN':
        return Sponsor.objects.all().distinct()

    if not request.user.organization_id:
        return Sponsor.objects.none()

    return Sponsor.objects.filter(
        Q(organizations=request.user.organization) |
        Q(organization=request.user.organization)
    ).distinct()


# ==========================================
# عرض قائمة الكفلاء
# ==========================================

@role_required('ADMIN', 'MANAGER', 'SPONSORSHIP_Staff')
def sponsor_list(request):

    sponsors = get_sponsor_queryset(request)

    return render(
        request,
        'sponsors/sponsor_list.html',
        {'sponsors': sponsors}
    )


# ==========================================
# تسجيل كفيل جديد أو ربطه بجمعية أخرى
# ==========================================

@role_required('SPONSORSHIP_Staff')
def sponsor_create(request):

    if not request.user.organization_id:
        messages.error(
            request,
            'حسابك غير مرتبط بجمعية.'
        )
        return redirect('sponsor_list')

    if request.method == 'POST':

        form = SponsorForm(
            request.POST,
            user=request.user
        )

        if form.is_valid():

            with transaction.atomic():

                sponsor_data = form.save(commit=False)

                organization = request.user.organization

                phone = sponsor_data.phone.strip()
                name = sponsor_data.full_name.strip()

                existing_sponsor = Sponsor.objects.filter(
                    phone__iexact=phone
                ).first()

                if existing_sponsor:

                    if (
                        existing_sponsor.full_name.strip().casefold()
                        != name.casefold()
                    ):

                        messages.error(
                            request,
                            'يوجد كفيل مسجل بنفس رقم الهاتف ولكن باسم مختلف. '
                            'يرجى مراجعة السجلات.'
                        )

                    elif (
                        existing_sponsor.organizations.filter(
                            pk=organization.pk
                        ).exists()
                        or existing_sponsor.organization_id == organization.pk
                    ):

                        messages.warning(
                            request,
                            'هذا الكفيل مسجل مسبقاً في هذه الجمعية.'
                        )

                    else:

                        existing_sponsor.organizations.add(
                            organization
                        )

                        messages.success(
                            request,
                            'الكفيل مسجل مسبقاً. '
                            'تم ربطه بالجمعية الجديدة بنجاح.'
                        )

                        return redirect('sponsor_list')

                else:

                    sponsor_data.organization = organization
                    sponsor_data.save()

                    sponsor_data.organizations.add(
                        organization
                    )

                    messages.success(
                        request,
                        'تم تسجيل الكفيل بنجاح.'
                    )

                    return redirect('sponsor_list')

    else:

        form = SponsorForm(user=request.user)

    return render(
        request,
        'sponsors/sponsor_form.html',
        {'form': form}
    )


# ==========================================
# تعديل بيانات كفيل
# ==========================================

@role_required('SPONSORSHIP_Staff')
def sponsor_update(request, pk):

    sponsor = get_object_or_404(
        get_sponsor_queryset(request),
        pk=pk
    )

    if request.method == 'POST':

        form = SponsorForm(
            request.POST,
            instance=sponsor,
            user=request.user
        )

        if form.is_valid():

            with transaction.atomic():

                updated_sponsor = form.save(commit=False)

                # المحافظة على الجمعية الأساسية
                updated_sponsor.organization = sponsor.organization

                updated_sponsor.save()

            messages.success(
                request,
                'تم تعديل بيانات الكفيل بنجاح.'
            )

            return redirect('sponsor_list')

    else:

        form = SponsorForm(
            instance=sponsor,
            user=request.user
        )

    return render(
        request,
        'sponsors/sponsor_form.html',
        {'form': form}
    )