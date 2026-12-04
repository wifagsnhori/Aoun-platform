import json

from collections import defaultdict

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

from dashboard.ai.decision_support import generate_decisions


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
# تجهيز بيانات التحليل التقليدي
# ==========================================

def build_traditional_analysis(
    orphans,
    sponsors,
    sponsorships,
    payments,
    needs
):

    total_orphans = orphans.count()

    total_sponsorships = sponsorships.count()

    active_sponsorships = sponsorships.filter(
        status='ACTIVE'
    ).count()

    ended_sponsorships = sponsorships.filter(
        status='ENDED'
    ).count()

    # =====================================
    # تغطية الأيتام بالكفالة
    # =====================================

    active_orphan_ids = set(
        sponsorships.filter(
            status='ACTIVE'
        ).values_list(
            'orphan_id',
            flat=True
        )
    )

    orphan_ids = set(
        orphans.values_list('id', flat=True)
    )

    sponsored_orphan_ids = active_orphan_ids.intersection(
        orphan_ids
    )

    sponsored_orphans = len(sponsored_orphan_ids)

    unsponsored_orphans = max(
        total_orphans - sponsored_orphans,
        0
    )

    coverage = (
        round(
            sponsored_orphans / total_orphans * 100,
            1
        )
        if total_orphans
        else 0
    )

    # =====================================
    # تحليل الاحتياجات حسب النوع
    # =====================================

    category_names = {
        'EDUCATION': 'التعليم',
        'HEALTH': 'الصحة',
        'FOOD': 'الغذاء',
        'CLOTHING': 'الملابس',
        'HOUSING': 'السكن',
        'OTHER': 'أخرى',
    }

    category_data = needs.values(
        'category'
    ).annotate(
        total=Count('id')
    ).order_by('-total')

    needs_prediction = []

    for item in category_data:

        category = item['category']

        total = item['total']

        pending = needs.filter(
            category=category,
            status='PENDING'
        ).count()

        provided = needs.filter(
            category=category,
            status='PROVIDED'
        ).count()

        percentage = (
            round(total / needs.count() * 100, 1)
            if needs.count()
            else 0
        )

        needs_prediction.append({

            'category': category_names.get(
                category,
                category
            ),

            'total': total,

            'pending': pending,

            'provided': provided,

            'percentage': percentage,

        })

    # =====================================
    # تطور المدفوعات الشهرية
    # =====================================

    monthly_data = payments.filter(
        status='COMPLETED'
    ).annotate(
        month=TruncMonth('payment_date')
    ).values(
        'month'
    ).annotate(
        total=Sum('amount')
    ).order_by('month')

    monthly_payment_display = []

    monthly_values = [
        float(item['total'] or 0)
        for item in monthly_data
    ]

    maximum_monthly_payment = max(
        monthly_values,
        default=0
    )

    for item in monthly_data:

        if not item['month']:
            continue

        value = float(item['total'] or 0)

        percentage = (
            round(
                value / maximum_monthly_payment * 100,
                1
            )
            if maximum_monthly_payment
            else 0
        )

        monthly_payment_display.append({

            'label': item['month'].strftime('%m/%Y'),

            'value': value,

            'percentage': percentage,

        })

    # =====================================
    # تحليل مخاطر الكفالات والمدفوعات
    # =====================================

    total_payments = payments.count()

    pending_payments = payments.filter(
        status='PENDING'
    ).count()

    failed_payments = payments.filter(
        status='FAILED'
    ).count()

    risk_count = pending_payments + failed_payments

    risk_percentage = (
        round(risk_count / total_payments * 100, 1)
        if total_payments
        else 0
    )

    if risk_percentage >= 50:

        risk_level = 'مرتفع'

        risk_message = (
            'توجد نسبة مرتفعة من المدفوعات التي تحتاج إلى مراجعة ومتابعة.'
        )

    elif risk_percentage >= 20:

        risk_level = 'متوسط'

        risk_message = (
            'توجد بعض المدفوعات التي تحتاج إلى متابعة.'
        )

    else:

        risk_level = 'منخفض'

        risk_message = (
            'مؤشر المدفوعات التي تحتاج إلى متابعة منخفض حالياً.'
        )

    # =====================================
    # التوصيات
    # =====================================

    recommendations = []

    if unsponsored_orphans:

        recommendations.append(
            f'متابعة {unsponsored_orphans} يتيم غير مكفول والعمل على إيجاد كفلاء مناسبين.'
        )

    if pending_payments:

        recommendations.append(
            f'مراجعة {pending_payments} دفعة قيد الانتظار.'
        )

    if failed_payments:

        recommendations.append(
            f'مراجعة {failed_payments} دفعة غير ناجحة والتحقق من أسباب تعثرها.'
        )

    pending_needs_count = needs.filter(
        status='PENDING'
    ).count()

    if pending_needs_count:

        recommendations.append(
            f'متابعة توفير {pending_needs_count} احتياج معلق للأيتام.'
        )

    if not recommendations:

        recommendations.append(
            'لا توجد مؤشرات تستدعي تدخلاً إضافياً حالياً، مع الاستمرار في المتابعة الدورية.'
        )

    # =====================================
    # تصنيف الأيتام حسب مستوى الاحتياج
    # =====================================

    need_classifications = []

    try:

        classifications = classify_all(None)

        for item in classifications:

            orphan_name = item.get(
                'orphan_name',
                'غير محدد'
            )

            orphan = orphans.filter(
                full_name=orphan_name
            ).first()

            if not orphan:
                continue

            needs_count = needs.filter(
                orphan=orphan,
                status='PENDING'
            ).count()

            need_classifications.append({

                'orphan_name': orphan_name,

                'needs_count': needs_count,

                'level': item.get(
                    'level',
                    'غير محدد'
                ),

            })

    except Exception:
        need_classifications = []

    # =====================================
    # تحليل انتظام الدفع لدى الكفلاء
    # =====================================

    sponsor_analysis = []

    for sponsor in sponsors:

        sponsor_sponsorships = sponsorships.filter(
            sponsor=sponsor
        )

        sponsor_payments = payments.filter(
            sponsorship__in=sponsor_sponsorships
        )

        completed = sponsor_payments.filter(
            status='COMPLETED'
        ).count()

        pending = sponsor_payments.filter(
            status='PENDING'
        ).count()

        failed = sponsor_payments.filter(
            status='FAILED'
        ).count()

        sponsor_total_payments = (
            completed + pending + failed
        )

        percentage = (
            round(
                completed / sponsor_total_payments * 100,
                1
            )
            if sponsor_total_payments
            else 0
        )

        if percentage >= 80:

            level = 'منتظم'

        elif percentage >= 50:

            level = 'متوسط'

        elif sponsor_total_payments:

            level = 'يحتاج إلى متابعة'

        else:

            level = 'لا توجد مدفوعات'

        sponsor_analysis.append({

            'name': sponsor.full_name,

            'sponsorships': sponsor_sponsorships.count(),

            'completed': completed,

            'pending': pending,

            'failed': failed,

            'percentage': percentage,

            'level': level,

        })

    # =====================================
    # المطابقة التقليدية
    # =====================================

    matching_suggestions = []

    for orphan in orphans:

        if orphan.id in active_orphan_ids:
            continue

        eligible_sponsors = sponsors.filter(
            Q(organization=orphan.organization) |
            Q(organizations=orphan.organization)
        ).distinct()

        sponsor_loads = []

        for sponsor in eligible_sponsors:

            active_load = sponsorships.filter(
                sponsor=sponsor,
                status='ACTIVE'
            ).count()

            sponsor_loads.append(
                (active_load, sponsor)
            )

        sponsor_loads.sort(
            key=lambda item: item[0]
        )

        if not sponsor_loads:
            continue

        _, selected_sponsor = sponsor_loads[0]

        orphan_pending_needs = needs.filter(
            orphan=orphan,
            status='PENDING'
        ).count()

        if orphan_pending_needs >= 3:

            priority = 'مرتفعة'

        elif orphan_pending_needs > 0:

            priority = 'متوسطة'

        else:

            priority = 'منخفضة'

        matching_suggestions.append({

            'orphan_name': orphan.full_name,

            'sponsor_name': selected_sponsor.full_name,

            'needs_count': orphan_pending_needs,

            'priority': priority,

        })

    # =====================================
    # مؤشرات دعم القرار
    # =====================================

    decision_indicators = []

    if unsponsored_orphans:

        decision_indicators.append({

            'title': 'الأيتام غير المكفولين',

            'value': unsponsored_orphans,

            'recommendation': 'إعطاء الأولوية لربطهم بالكفلاء.',

        })

    if pending_needs_count:

        decision_indicators.append({

            'title': 'الاحتياجات المعلقة',

            'value': pending_needs_count,

            'recommendation': 'مراجعة الاحتياجات والعمل على توفيرها.',

        })

    if pending_payments:

        decision_indicators.append({

            'title': 'المدفوعات قيد الانتظار',

            'value': pending_payments,

            'recommendation': 'مراجعة الدفعات والتحقق من الإيصالات.',

        })

    if failed_payments:

        decision_indicators.append({

            'title': 'المدفوعات غير الناجحة',

            'value': failed_payments,

            'recommendation': 'مراجعة العمليات غير الناجحة.',

        })

    if not decision_indicators:

        decision_indicators.append({

            'title': 'الوضع العام',

            'value': 'مستقر',

            'recommendation': 'الاستمرار في متابعة الأداء.',

        })

    return {

        'total_orphans': total_orphans,

        'total_sponsorships': total_sponsorships,

        'active_sponsorships': active_sponsorships,

        'ended_sponsorships': ended_sponsorships,

        'sponsored_orphans': sponsored_orphans,

        'unsponsored_orphans': unsponsored_orphans,

        'coverage': coverage,

        'needs_prediction': needs_prediction,

        'monthly_payment_display': monthly_payment_display,

        'risk_percentage': risk_percentage,

        'risk_level': risk_level,

        'risk_message': risk_message,

        'recommendations': recommendations,

        'need_classifications': need_classifications,

        'sponsor_analysis': sponsor_analysis,

        'matching_suggestions': matching_suggestions,

        'decision_indicators': decision_indicators,

    }


# ==========================================
# تنفيذ عمليات الذكاء الاصطناعي
# ==========================================

def run_ai_analysis(
    organization,
    orphans,
    sponsors,
    sponsorships
):

    results = {

        'ml_orphan_display': [],

        'ml_needs_display': [],

        'ml_sponsor_display': [],

        'ml_matching_display': [],

        'ml_decisions_display': [],

    }

    # =====================================
    # 1. تصنيف الأيتام
    # =====================================

    try:

        ml_orphan_classifications = classify_all(
            organization
        )

        for item in ml_orphan_classifications:

            probabilities = item.get(
                'probabilities'
            ) or {}

            method = item.get('method')

            results['ml_orphan_display'].append({

                'orphan_name': item.get(
                    'orphan_name',
                    'غير محدد'
                ),

                'level': item.get(
                    'level',
                    'غير محدد'
                ),

                'method': (
                    'تعلم الآلة'
                    if method == 'Machine Learning'
                    else 'القواعد المنطقية'
                ),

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

        print(f'خطأ في تصنيف الأيتام: {error}')

    # =====================================
    # 2. التنبؤ بالاحتياجات المستقبلية
    # =====================================

    for orphan in orphans:

        try:

            result = predict_orphan_needs(orphan)

            probabilities = result.get(
                'probabilities'
            ) or {}

            probability = probabilities.get('1')

            prediction = result.get(
                'prediction',
                'غير متاح'
            )

            method = result.get('method')

            if method != 'Machine Learning':

                pending_needs = OrphanNeed.objects.filter(
                    orphan=orphan,
                    status='PENDING'
                )

                health_needs = pending_needs.filter(
                    category='HEALTH'
                ).count()

                pending_count = pending_needs.count()

                if health_needs or pending_count >= 3:

                    prediction = 'احتمال مرتفع لظهور احتياج جديد'

                elif pending_count > 0:

                    prediction = 'احتمال متوسط لظهور احتياج جديد'

                else:

                    prediction = 'لا توجد مؤشرات كافية على احتياج جديد'

                method = 'قواعد استرشادية'

            results['ml_needs_display'].append({

                'orphan_name': orphan.full_name,

                'prediction': prediction,

                'probability': (
                    round(float(probability) * 100, 1)
                    if probability is not None
                    else None
                ),

                'method': (
                    'تعلم الآلة'
                    if method == 'Machine Learning'
                    else method
                ),

            })

        except Exception as error:

            print(
                f'خطأ في التنبؤ باحتياجات اليتيم {orphan.pk}: {error}'
            )

    # =====================================
    # 3. التنبؤ باستمرارية الكفلاء
    # =====================================

    for sponsor in sponsors:

        try:

            result = predict_sponsor(sponsor)

            results['ml_sponsor_display'].append({

                'sponsor_name': sponsor.full_name,

                'prediction': result.get(
                    'prediction',
                    'غير متاح'
                ),

                'probability': result.get(
                    'probability'
                ),

                'method': (
                    'تعلم الآلة'
                    if result.get('method') == 'Machine Learning'
                    else 'غير متاح'
                ),

            })

        except Exception as error:

            print(
                f'خطأ في التنبؤ باستمرارية الكفيل {sponsor.pk}: {error}'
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

            results['ml_matching_display'].extend(
                suggestions
            )

        except Exception as error:

            print(
                f'خطأ في المطابقة الذكية لليتيم {orphan.pk}: {error}'
            )

    # =====================================
    # 5. دعم اتخاذ القرار
    # =====================================

    try:

        ml_decisions = generate_decisions(
            organization
        )

        for item in ml_decisions:

            results['ml_decisions_display'].append({

                'title': item.get(
                    'title',
                    'مؤشر'
                ),

                'value': item.get(
                    'value',
                    '-'
                ),

                'recommendation': item.get(
                    'recommendation',
                    'لا توجد توصية'
                ),

            })

    except Exception as error:

        print(f'خطأ في دعم اتخاذ القرار: {error}')

    return results


# ==========================================
# التحليل الذكي
# ==========================================

@role_required(
    'ADMIN',
    'MANAGER',
    'ORPHAN_STAFF',
    'SPONSORSHIP_Staff',
    'ACCOUNTANT'
)
def ai_analysis(request):
    print("وصلنا لدالة التحليل ", flush=True)

    # =====================================
    # تحديد نطاق البيانات
    # =====================================

    if request.user.role == 'ADMIN':

        organization = None

        orphans = Orphan.objects.all()

        sponsors = Sponsor.objects.all().distinct()

        sponsorships = Sponsorship.objects.all()

        payments = Payment.objects.all()

        needs = OrphanNeed.objects.all()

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

            payments = Payment.objects.filter(
                organization=organization
            )

            needs = OrphanNeed.objects.filter(
                orphan__organization=organization
            )

            organization_key = str(
                organization.pk
            )

        else:

            orphans = Orphan.objects.none()

            sponsors = Sponsor.objects.none()

            sponsorships = Sponsorship.objects.none()

            payments = Payment.objects.none()

            needs = OrphanNeed.objects.none()

            organization_key = 'none'

    # =====================================
    # مفتاح خاص بالمستخدم والجمعية
    # =====================================

    session_key = (
        f'ai_analysis_{request.user.pk}_{organization_key}'
    )

    # =====================================
    # تدريب النماذج وتشغيل التحليل
    # عند الضغط على الزر فقط
    # =====================================

    if (
        request.method == 'POST'
        and request.POST.get('run_analysis') == '1'
    ):

        training_functions = [

            ('تصنيف الأيتام', train_orphan_model),

            ('التنبؤ بالاحتياجات', train_needs_model),

            ('التنبؤ باستمرارية الكفلاء', train_sponsor_model),

            ('المطابقة الذكية', train_matching_model),

        ]

        training_results = []

        print('\n========== نتائج تدريب نماذج الذكاء الاصطناعي ==========')

        for model_name, train_function in training_functions:

            try:

                model = train_function()

                if model is not None:

                    status = 'نجح التدريب'

                else:

                    status = 'لم ينجح التدريب - راجعي بيانات التدريب'

                print(f'{model_name}: {status}')

                training_results.append({

                    'name': model_name,

                    'status': status,

                })

            except Exception as error:

                status = f'خطأ أثناء التدريب: {error}'

                print(f'{model_name}: {status}')

                training_results.append({

                    'name': model_name,

                    'status': status,

                })

        print('========================================================\n')

        # تشغيل التحليل بعد محاولة التدريب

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
    # عرض النتائج المحفوظة
    # =====================================

    saved_results = request.session.get(
        session_key,
        {}
    )

    last_run = request.session.get(
        f'{session_key}_last_run'
    )

    # =====================================
    # تجهيز بيانات التحليل التقليدي
    # =====================================

    traditional_data = build_traditional_analysis(
        orphans,
        sponsors,
        sponsorships,
        payments,
        needs
    )

    # =====================================
    # تجهيز بيانات الصفحة
    # =====================================

    context = {

        **traditional_data,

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

        'ml_decisions_display': saved_results.get(
            'ml_decisions_display',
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
