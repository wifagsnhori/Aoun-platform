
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

    # حساب احتياجات اليتيم مرة واحدة فقط
    orphan_data = _get_orphan_matching_data(orphan)

    for sponsor in sponsors:

        if sponsor.organization_id != orphan.organization_id:
            continue

        try:

            sponsor_data = _get_sponsor_matching_data(sponsor)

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
                'match_percentage': round(probability, 2)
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

