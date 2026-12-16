
from django.db.models import Count, Sum, Q

from sponsorships.models import Sponsorship
from payments.models import Payment
from orphan_needs.models import OrphanNeed

from .ml_utils import train_classifier, predict_probability


FEATURES = [
    'need_priority',
    'pending_needs',
    'health_needs',
    'total_cost',
    'sponsor_load',
    'payment_rate',
    'active_sponsorships'
]


def _get_orphan_matching_data(orphan):

    needs_data = OrphanNeed.objects.filter(
        orphan=orphan,
        status='PENDING'
    ).aggregate(
        pending_count=Count('id'),
        health_needs=Count(
            'id',
            filter=Q(category='HEALTH')
        ),
        total_cost=Sum('estimated_cost')
    )

    pending_count = needs_data['pending_count'] or 0
    health_needs = needs_data['health_needs'] or 0
    total_cost = needs_data['total_cost'] or 0

    if health_needs > 0 or pending_count >= 3:
        need_priority = 3
    elif pending_count > 0:
        need_priority = 2
    else:
        need_priority = 1

    return {
        'need_priority': need_priority,
        'pending_needs': pending_count,
        'health_needs': health_needs,
        'total_cost': float(total_cost)
    }


def _get_sponsor_matching_data(sponsor):

    sponsorships = Sponsorship.objects.filter(
        sponsor=sponsor,
        organization=sponsor.organization
    )

    sponsorship_data = sponsorships.aggregate(
        sponsor_load=Count('id'),
        active_sponsorships=Count(
            'id',
            filter=Q(status='ACTIVE')
        )
    )

    payment_data = Payment.objects.filter(
        sponsorship__in=sponsorships,
        organization=sponsor.organization
    ).aggregate(
        completed=Count(
            'id',
            filter=Q(status='COMPLETED')
        ),
        total=Count('id')
    )

    completed = payment_data['completed'] or 0
    total_payments = payment_data['total'] or 0

    payment_rate = (
        completed / total_payments
        if total_payments > 0 else 0
    )

    return {
        'sponsor_load': sponsorship_data['sponsor_load'] or 0,
        'active_sponsorships': (
            sponsorship_data['active_sponsorships'] or 0
        ),
        'payment_rate': payment_rate
    }


def _get_all_sponsors_matching_data(sponsors, organization_id):

    sponsor_ids = [
        sponsor.id for sponsor in sponsors
        if sponsor.organization_id == organization_id
    ]

    if not sponsor_ids:
        return {}

    sponsorship_rows = Sponsorship.objects.filter(
        sponsor_id__in=sponsor_ids,
        organization_id=organization_id
    ).values('sponsor_id').annotate(
        sponsor_load=Count('id'),
        active_sponsorships=Count(
            'id',
            filter=Q(status='ACTIVE')
        )
    )

    sponsorship_data = {
        row['sponsor_id']: {
            'sponsor_load': row['sponsor_load'] or 0,
            'active_sponsorships': (
                row['active_sponsorships'] or 0
            )
        }
        for row in sponsorship_rows
    }

    payment_rows = Payment.objects.filter(
        sponsorship__sponsor_id__in=sponsor_ids,
        organization_id=organization_id
    ).values(
        'sponsorship__sponsor_id'
    ).annotate(
        completed=Count(
            'id',
            filter=Q(status='COMPLETED')
        ),
        total=Count('id')
    )

    payment_data = {
        row['sponsorship__sponsor_id']: {
            'completed': row['completed'] or 0,
            'total': row['total'] or 0
        }
        for row in payment_rows
    }

    result = {}

    for sponsor_id in sponsor_ids:

        sponsorship = sponsorship_data.get(
            sponsor_id,
            {}
        )

        payments = payment_data.get(
            sponsor_id,
            {}
        )

        completed = payments.get('completed', 0)
        total = payments.get('total', 0)

        payment_rate = (
            completed / total
            if total > 0 else 0
        )

        result[sponsor_id] = {
            'sponsor_load': sponsorship.get(
                'sponsor_load', 0
            ),
            'active_sponsorships': sponsorship.get(
                'active_sponsorships', 0
            ),
            'payment_rate': payment_rate
        }

    return result


def _build_matching_features(orphan_data, sponsor_data):

    return {
        **orphan_data,
        **sponsor_data
    }


def get_matching_features(orphan, sponsor):

    if orphan.organization_id != sponsor.organization_id:
        return None

    orphan_data = _get_orphan_matching_data(orphan)
    sponsor_data = _get_sponsor_matching_data(sponsor)

    return _build_matching_features(
        orphan_data,
        sponsor_data
    )


def train_matching_model():

    return train_classifier(
        'matching_training.csv',
        'matching_model.joblib',
        FEATURES,
        'successful_match'
    )


def match(orphan, sponsors):

    suggestions = []

    # تحويل الكفلاء إلى قائمة لتجنب إعادة قراءة QuerySet
    sponsors = list(sponsors)

    # حساب احتياجات اليتيم مرة واحدة
    orphan_data = _get_orphan_matching_data(orphan)

    # جلب بيانات الكفلاء باستعلامات مجمعة
    sponsors_data = _get_all_sponsors_matching_data(
        sponsors,
        orphan.organization_id
    )

    for sponsor in sponsors:

        if sponsor.organization_id != orphan.organization_id:
            continue

        sponsor_data = sponsors_data.get(sponsor.id)

        if sponsor_data is None:
            continue

        try:

            features = _build_matching_features(
                orphan_data,
                sponsor_data
            )

            probabilities = predict_probability(
                'matching_model.joblib',
                features
            )

            if probabilities is None:
                continue

            probability = probabilities.get('1', 0) * 100

            suggestions.append({
                'orphan_name': orphan.full_name,
                'sponsor_name': sponsor.full_name,
                'needs_count': features['pending_needs'],
                'priority': (
                    'مرتفعة'
                    if features['need_priority'] == 3
                    else 'متوسطة'
                    if features['need_priority'] == 2
                    else 'منخفضة'
                ),
                'match_percentage': round(
                    probability, 2
                )
            })

        except Exception as error:

            print(
                f'Matching error '
                f'(orphan={orphan.id}, sponsor={sponsor.id}): {error}'
            )

            continue

    suggestions.sort(
        key=lambda item: item['match_percentage'],
        reverse=True
    )

    return suggestions


def train():
    return train_matching_model()
