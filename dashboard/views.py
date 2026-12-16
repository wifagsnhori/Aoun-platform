
import json
from pathlib import Path

from django.shortcuts import render, redirect
from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncMonth
from django.utils import timezone

from accounts.decorators import role_required

from organizations.models import Organization
from orphans.models import Orphan
from sponsors.models import Sponsor
from sponsorships.models import Sponsorship
from payments.models import Payment
from orphan_needs.models import OrphanNeed
from sponsorship_request.models import SponsorshipRequest

from dashboard.ai.ml_utils import get_model_metrics

from dashboard.ai.orphan_classification import (
    classify_all,
    train as train_orphan_model
)

from dashboard.ai.needs_prediction import (
    predict_orphan_needs,
    train as train_needs_model
)

from dashboard.ai.sponsor_prediction import (
    predict_sponsor,
    train as train_sponsor_model
)

from dashboard.ai.intelligent_matching import (
    match,
    train as train_matching_model
)


# ==========================================
# تحديد البيانات حسب الجمعية والصلاحيات
# ==========================================

def get_dashboard_data(request):

    if request.user.role == 'ADMIN':

        organizations = Organization.objects.all()
        orphans = Orphan.objects.all()
        sponsors = Sponsor.objects.all().distinct()
        sponsorships = Sponsorship.objects.all()
        payments = Payment.objects.all()
        needs = OrphanNeed.objects.all()
        requests_list = SponsorshipRequest.objects.all()

    else:

        organization = request.user.organization

        if organization:

            organizations = Organization.objects.filter(
                pk=organization.pk
            )

            orphans = Orphan.objects.filter(
                organization=organization
            )

            sponsors = Sponsor.objects.filter(
                Q(organization=organization) |
                Q(organizations=organization)
            ).distinct()

            sponsorships = Sponsorship.objects.filter(
                organization=organization
            )

            payments = Payment.objects.filter(
                organization=organization
            )

            needs = OrphanNeed.objects.filter(
                orphan__organization=organization
            )

            requests_list = SponsorshipRequest.objects.filter(
                organization=organization
            )

        else:

            organizations = Organization.objects.none()
            orphans = Orphan.objects.none()
            sponsors = Sponsor.objects.none()
            sponsorships = Sponsorship.objects.none()
            payments = Payment.objects.none()
            needs = OrphanNeed.objects.none()
            requests_list = SponsorshipRequest.objects.none()

    return {
        'organizations': organizations,
        'orphans': orphans,
        'sponsors': sponsors,
        'sponsorships': sponsorships,
        'payments': payments,
        'needs': needs,
        'requests_list': requests_list,
    }


# ==========================================
# الصفحة الرئيسية العامة
# ==========================================

def public_home(request):

    organizations = Organization.objects.filter(
        status='ACTIVE'
    ).annotate(
        orphan_count=Count(
            'orphans',
            filter=Q(orphans__status='ACTIVE')
        )
    )

    context = {

        'organizations_count': Organization.objects.count(),

        'orphans_count': Orphan.objects.count(),

        'sponsors_count': Sponsor.objects.all().distinct().count(),

        'sponsorships_count': Sponsorship.objects.count(),

        'active_sponsorships': Sponsorship.objects.filter(
            status='ACTIVE'
        ).count(),

        'organizations': organizations,

    }

    return render(
        request,
        'dashboard/public_home.html',
        context
    )


# ==========================================
# لوحة التحكم الرئيسية
# ==========================================

@role_required(
    'ADMIN',
    'MANAGER',
    'ORPHAN_STAFF',
    'SPONSORSHIP_Staff',
    'ACCOUNTANT',
    'SPONSOR'
)
def home(request):

    # =====================================
    # لوحة التحكم الخاصة بالكفيل
    # =====================================

    if request.user.role == 'SPONSOR':

        try:

            sponsor = Sponsor.objects.get(
                user=request.user
            )

        except Sponsor.DoesNotExist:

            sponsor = None

        if sponsor:

            sponsorships = Sponsorship.objects.filter(
                sponsor=sponsor
            ).select_related(
                'orphan',
                'organization'
            ).order_by('-start_date')

            payments = Payment.objects.filter(
                sponsorship__sponsor=sponsor
            ).select_related(
                'sponsorship',
                'sponsorship__orphan'
            ).order_by('-payment_date')

            sponsor_requests = SponsorshipRequest.objects.filter(
                sponsor=sponsor
            ).select_related(
                'organization',
                'orphan'
            ).order_by('-request_date')

        else:

            sponsorships = Sponsorship.objects.none()
            payments = Payment.objects.none()
            sponsor_requests = SponsorshipRequest.objects.none()

        context = {

            'sponsor': sponsor,

            'sponsorships': sponsorships,

            'payments': payments,

            'sponsor_requests': sponsor_requests,

            'sponsorships_count': sponsorships.count(),

            'active_sponsorships': sponsorships.filter(
                status='ACTIVE'
            ).count(),

            'payments_count': payments.count(),

            'completed_payments': payments.filter(
                status='COMPLETED'
            ).count(),

            'pending_payments': payments.filter(
                status='PENDING'
            ).count(),

            'payments_total': payments.filter(
                status='COMPLETED'
            ).aggregate(
                total=Sum('amount')
            )['total'] or 0,

            'sponsor_requests_count': sponsor_requests.count(),

        }

        return render(
            request,
            'dashboard/sponsor_home.html',
            context
        )

    # =====================================
    # لوحة تحكم الإدارة والجمعيات والموظفين
    # =====================================

    data = get_dashboard_data(request)

    organizations = data['organizations']
    orphans = data['orphans']
    sponsors = data['sponsors']
    sponsorships = data['sponsorships']
    payments = data['payments']
    needs = data['needs']
    requests_list = data['requests_list']

    recent_sponsorships = sponsorships.select_related(
        'organization',
        'sponsor',
        'orphan'
    ).order_by('-created_at')[:5]

    recent_requests = requests_list.select_related(
        'organization',
        'orphan',
        'sponsor'
    ).order_by('-request_date')[:5]

    recent_payments = payments.select_related(
        'organization',
        'sponsorship',
        'sponsorship__sponsor',
        'sponsorship__orphan'
    ).order_by('-payment_date')[:5]

    context = {

        'organizations_count': organizations.count(),

        'orphans_count': orphans.count(),

        'sponsors_count': sponsors.count(),

        'sponsorships_count': sponsorships.count(),

        'active_sponsorships': sponsorships.filter(
            status='ACTIVE'
        ).count(),

        'ended_sponsorships': sponsorships.filter(
            status='ENDED'
        ).count(),

        'pending_payments': payments.filter(
            status='PENDING'
        ).count(),

        'completed_payments': payments.filter(
            status='COMPLETED'
        ).count(),

        'payments_total': payments.filter(
            status='COMPLETED'
        ).aggregate(
            total=Sum('amount')
        )['total'] or 0,

        'orphan_need_count': needs.count(),

        'pending_requests': requests_list.filter(
            status='PENDING'
        ).count(),

        'approved_requests': requests_list.filter(
            status='APPROVED'
        ).count(),

        'rejected_requests': requests_list.filter(
            status='REJECTED'
        ).count(),

        'recent_sponsorships': recent_sponsorships,

        'recent_requests': recent_requests,

        'recent_payments': recent_payments,

    }

    return render(
        request,
        'dashboard/home.html',
        context
    )


# ==========================================
# التقارير والإحصائيات
# ==========================================

@role_required('ADMIN', 'MANAGER', 'ACCOUNTANT')
def reports(request):

    data = get_dashboard_data(request)

    organizations = data['organizations']

    orphans = data['orphans'].select_related(
        'organization'
    )

    sponsors = data['sponsors']

    sponsorships = data['sponsorships'].select_related(
        'organization',
        'sponsor',
        'orphan'
    )

    payments = data['payments'].select_related(
        'organization',
        'sponsorship'
    ).order_by('-payment_date')

    needs = data['needs'].select_related(
        'orphan',
        'orphan__organization'
    ).order_by('-created_at')

    requests_list = data['requests_list'].select_related(
        'organization',
        'orphan',
        'sponsor'
    ).order_by('-request_date')

    gender_data = orphans.values(
        'gender'
    ).annotate(
        total=Count('id')
    )

    gender_labels = []
    gender_values = []

    for item in gender_data:

        gender_labels.append(
            'ذكور' if item['gender'] == 'MALE' else 'إناث'
        )

        gender_values.append(item['total'])

    orphan_status_data = orphans.values(
        'status'
    ).annotate(
        total=Count('id')
    )

    orphan_status_labels = []
    orphan_status_values = []

    for item in orphan_status_data:

        orphan_status_labels.append(
            'نشط' if item['status'] == 'ACTIVE' else 'غير نشط'
        )

        orphan_status_values.append(item['total'])

    sponsorship_status_data = sponsorships.values(
        'status'
    ).annotate(
        total=Count('id')
    )

    sponsorship_labels = []
    sponsorship_values = []

    status_names = {
        'ACTIVE': 'نشطة',
        'ENDED': 'منتهية',
        'SUSPENDED': 'معلقة',
    }

    for item in sponsorship_status_data:

        sponsorship_labels.append(
            status_names.get(
                item['status'],
                item['status']
            )
        )

        sponsorship_values.append(item['total'])

    monthly_payments = payments.filter(
        status='COMPLETED'
    ).annotate(
        month=TruncMonth('payment_date')
    ).values(
        'month'
    ).annotate(
        total=Sum('amount')
    ).order_by('month')

    payment_months = []
    payment_totals = []

    for item in monthly_payments:

        if item['month']:

            payment_months.append(
                item['month'].strftime('%m/%Y')
            )

            payment_totals.append(
                float(item['total'] or 0)
            )

    needs_labels = [
        'تم توفيرها',
        'قيد الانتظار'
    ]

    needs_values = [
        needs.filter(status='PROVIDED').count(),
        needs.filter(status='PENDING').count(),
    ]

    context = {

        'organizations': organizations,
        'orphans': orphans,
        'sponsors': sponsors,
        'sponsorships': sponsorships,
        'payments': payments,
        'needs': needs,
        'requests_list': requests_list,

        'organizations_count': organizations.count(),
        'orphans_count': orphans.count(),
        'sponsors_count': sponsors.count(),

        'active_sponsorships': sponsorships.filter(
            status='ACTIVE'
        ).count(),

        'ended_sponsorships': sponsorships.filter(
            status='ENDED'
        ).count(),

        'completed_payments': payments.filter(
            status='COMPLETED'
        ).count(),

        'total_payments': payments.filter(
            status='COMPLETED'
        ).aggregate(
            total=Sum('amount')
        )['total'] or 0,

        'pending_requests': requests_list.filter(
            status='PENDING'
        ).count(),

        'provided_needs': needs.filter(
            status='PROVIDED'
        ).count(),

        'pending_needs': needs.filter(
            status='PENDING'
        ).count(),

        'gender_labels': json.dumps(
            gender_labels,
            ensure_ascii=False
        ),

        'gender_values': json.dumps(gender_values),

        'orphan_status_labels': json.dumps(
            orphan_status_labels,
            ensure_ascii=False
        ),

        'orphan_status_values': json.dumps(
            orphan_status_values
        ),

        'sponsorship_labels': json.dumps(
            sponsorship_labels,
            ensure_ascii=False
        ),

        'sponsorship_values': json.dumps(
            sponsorship_values
        ),

        'payment_months': json.dumps(
            payment_months,
            ensure_ascii=False
        ),

        'payment_totals': json.dumps(payment_totals),

        'needs_labels': json.dumps(
            needs_labels,
            ensure_ascii=False
        ),

        'needs_values': json.dumps(needs_values),

    }

    return render(
        request,
        'dashboard/reports.html',
        context
    )


# ==========================================
# تنفيذ نماذج تعلم الآلة فقط
# ==========================================

def run_ai_analysis(organization, orphans, sponsors, sponsorships):

    results = {

        'ml_orphan_display': [],

        'ml_needs_display': [],

        'ml_sponsor_display': [],

        'ml_matching_display': [],

    }

    # =====================================
    # 1. تصنيف احتياجات الأيتام
    # =====================================

    try:

        ml_orphan_classifications = classify_all(
            organization
        )

        for item in ml_orphan_classifications:

            if item.get('method') != 'Machine Learning':
                continue

            probabilities = item.get(
                'probabilities'
            ) or {}

            results['ml_orphan_display'].append({

                'orphan_name': item.get(
                    'orphan_name',
                    'غير محدد'
                ),

                'level': item.get(
                    'level',
                    'غير محدد'
                ),

                'method': 'تعلم الآلة',

                'high': round(
                    float(probabilities.get('HIGH', 0)) * 100,
                    1
                ),

                'medium': round(
                    float(probabilities.get('MEDIUM', 0)) * 100,
                    1
                ),

                'low': round(
                    float(probabilities.get('LOW', 0)) * 100,
                    1
                ),

                'has_probabilities': bool(probabilities),

            })

    except Exception as error:

        print(
            f'خطأ في تصنيف الأيتام: {error}',
            flush=True
        )

    # =====================================
    # 2. التنبؤ بالاحتياجات المستقبلية
    # =====================================

    for orphan in orphans:

        try:

            result = predict_orphan_needs(orphan)

            if result.get('method') != 'Machine Learning':
                continue

            probabilities = result.get(
                'probabilities'
            ) or {}

            probability = probabilities.get('1')

            results['ml_needs_display'].append({

                'orphan_name': orphan.full_name,

                'prediction': result.get(
                    'prediction',
                    'غير متاح'
                ),

                'probability': (
                    round(float(probability) * 100, 1)
                    if probability is not None
                    else None
                ),

                'method': 'تعلم الآلة',

            })

        except Exception as error:

            print(
                f'خطأ في التنبؤ باحتياجات اليتيم {orphan.pk}: {error}',
                flush=True
            )

    # =====================================
    # 3. التنبؤ باستمرارية الكفلاء
    # =====================================

    for sponsor in sponsors:

        try:

            result = predict_sponsor(
                sponsor,
                organization
            )

            if result.get('method') != 'Machine Learning':
                continue

            results['ml_sponsor_display'].append({

                'sponsor_name': sponsor.full_name,

                'prediction': result.get(
                    'prediction',
                    'غير متاح'
                ),

                'probability': result.get(
                    'probability'
                ),

                'method': 'تعلم الآلة',

            })

        except Exception as error:

            print(
                f'خطأ في التنبؤ باستمرارية الكفيل {sponsor.pk}: {error}',
                flush=True
            )

    # =====================================
    # 4. المطابقة الذكية
    # =====================================

    active_orphan_ids = sponsorships.filter(
        status='ACTIVE'
    ).values_list(
        'orphan_id',
        flat=True
    )

    unsponsored_orphans = orphans.exclude(
        id__in=active_orphan_ids
    )

    for orphan in unsponsored_orphans:

        try:

            suggestions = match(
                orphan,
                sponsors
            )

            if suggestions:
                results['ml_matching_display'].extend(
                    suggestions
                )

        except Exception as error:

            print(
                f'خطأ في المطابقة الذكية لليتيم {orphan.pk}: {error}',
                flush=True
            )

    return results


# ==========================================
# التحليل الذكي - تعلم الآلة فقط
# ==========================================

@role_required(
    'ADMIN',
    'MANAGER',
    'ORPHAN_STAFF',
    'SPONSORSHIP_Staff',
    'ACCOUNTANT'
)
def ai_analysis(request):

    print(
        "وصلنا لدالة التحليل الذكي",
        flush=True
    )

    # =====================================
    # تحديد نطاق البيانات حسب الصلاحيات
    # =====================================

    if request.user.role == 'ADMIN':

        organization = None

        orphans = Orphan.objects.all()

        sponsors = Sponsor.objects.all().distinct()

        sponsorships = Sponsorship.objects.all()

        organization_key = 'all'

    else:

        organization = request.user.organization

        if organization:

            orphans = Orphan.objects.filter(
                organization=organization
            )

            sponsors = Sponsor.objects.filter(
                Q(organization=organization) |
                Q(organizations=organization)
            ).distinct()

            sponsorships = Sponsorship.objects.filter(
                organization=organization
            )

            organization_key = str(
                organization.pk
            )

        else:

            orphans = Orphan.objects.none()

            sponsors = Sponsor.objects.none()

            sponsorships = Sponsorship.objects.none()

            organization_key = 'none'

    # =====================================
    # مفتاح خاص بالمستخدم والجمعية
    # =====================================

    session_key = (
        f'ai_analysis_{request.user.pk}_{organization_key}'
    )

    # =====================================
    # فحص وتدريب النماذج عند الحاجة فقط
    # =====================================

    if (
        request.method == 'POST'
        and request.POST.get('run_analysis') == '1'
    ):

        model_dir = (
            Path(__file__).resolve().parent
            / 'ai'
            / 'trained_models'
        )

        training_functions = [

            (
                'تصنيف الأيتام',
                train_orphan_model,
                'orphan_model.joblib'
            ),

            (
                'التنبؤ بالاحتياجات',
                train_needs_model,
                'needs_model.joblib'
            ),

            (
                'التنبؤ باستمرارية الكفلاء',
                train_sponsor_model,
                'sponsor_model.joblib'
            ),

            (
                'المطابقة الذكية',
                train_matching_model,
                'matching_model.joblib'
            ),

        ]

        training_results = []

        print(
            '\n========== فحص وتدريب نماذج تعلم الآلة ==========',
            flush=True
        )

        for model_name, train_function, filename in training_functions:

            model_path = model_dir / filename

            try:

                saved_metrics = get_model_metrics(filename)

                if model_path.exists() and saved_metrics:

                    status = (
                        'النموذج موجود ومقاييس تقييمه محفوظة - تم تخطي التدريب'
                    )

                else:

                    print(
                        f'{model_name}: النموذج يحتاج إلى تدريب أو تحديث المقاييس',
                        flush=True
                    )

                    model = train_function()

                    updated_metrics = get_model_metrics(filename)

                    if model is not None and updated_metrics:

                        status = 'تم التدريب والتقييم بنجاح'

                    elif model is not None:

                        status = (
                            'تم التدريب لكن لم يتم العثور على مقاييس التقييم'
                        )

                    else:

                        status = (
                            'لم يكتمل التدريب - '
                            'راجعي بيانات التدريب'
                        )

                print(
                    f'{model_name}: {status}',
                    flush=True
                )

                training_results.append({

                    'name': model_name,

                    'status': status,

                })

            except Exception as error:

                status = f'خطأ أثناء التدريب: {error}'

                print(
                    f'{model_name}: {status}',
                    flush=True
                )

                training_results.append({

                    'name': model_name,

                    'status': status,

                })

        print(
            '=======================================================\n',
            flush=True
        )

        # =====================================
        # تشغيل التحليل بعد فحص النماذج
        # =====================================

        results = run_ai_analysis(
            organization,
            orphans,
            sponsors,
            sponsorships
        )

        request.session[session_key] = results

        request.session[
            f'{session_key}_training_results'
        ] = training_results

        request.session[
            f'{session_key}_last_run'
        ] = timezone.localtime().strftime(
            '%Y-%m-%d %H:%M'
        )

        request.session.modified = True

        return redirect(request.path)

    # =====================================
    # عرض النتائج المحفوظة دون إعادة التحليل
    # =====================================

    saved_results = request.session.get(
        session_key,
        {}
    )

    last_run = request.session.get(
        f'{session_key}_last_run'
    )

    # =====================================
    # تجهيز بيانات الصفحة
    # =====================================

    context = {

        'ml_orphan_display': saved_results.get(
            'ml_orphan_display',
            []
        ),

        'ml_needs_display': saved_results.get(
            'ml_needs_display',
            []
        ),

        'ml_sponsor_display': saved_results.get(
            'ml_sponsor_display',
            []
        ),

        'ml_matching_display': saved_results.get(
            'ml_matching_display',
            []
        ),

        'analysis_has_results': bool(last_run),

        'analysis_last_run': last_run,

        'training_results': request.session.get(
            f'{session_key}_training_results',
            []
        ),

    }

    return render(
        request,
        'dashboard/ai_analysis.html',
        context
    )
