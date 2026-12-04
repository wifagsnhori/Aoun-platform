

from sponsorships.models import Sponsorship
from payments.models import Payment
from orphan_needs.models import OrphanNeed
from django.db.models import Sum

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


def get_matching_features(orphan, sponsor):

    if orphan.organization_id != sponsor.organization_id:
        return None

    needs = OrphanNeed.objects.filter(
        orphan=orphan,
        status='PENDING'
    )

    pending_count = needs.count()

    health_needs = needs.filter(
        category='HEALTH'
    ).count()

    total_cost = needs.aggregate(
        total=Sum('estimated_cost')
    )['total'] or 0

    if health_needs > 0 or pending_count >= 3:
        need_priority = 3
    elif pending_count > 0:
        need_priority = 2
    else:
        need_priority = 1

    sponsorships = Sponsorship.objects.filter(
        sponsor=sponsor,
        organization=sponsor.organization
    )

    completed = Payment.objects.filter(
        sponsorship__in=sponsorships,
        organization=sponsor.organization,
        status='COMPLETED'
    ).count()

    total_payments = Payment.objects.filter(
        sponsorship__in=sponsorships,
        organization=sponsor.organization
    ).count()

    payment_rate = (
        completed / total_payments
        if total_payments > 0 else 0
    )

    return {
        'need_priority': need_priority,
        'pending_needs': pending_count,
        'health_needs': health_needs,
        'total_cost': float(total_cost),
        'sponsor_load': sponsorships.count(),
        'payment_rate': payment_rate,
        'active_sponsorships': sponsorships.filter(
            status='ACTIVE'
        ).count()
    }


def train_matching_model():

    return train_classifier(
        'matching_training.csv',
        'matching_model.joblib',
        FEATURES,
        'successful_match'
    )


def match(orphan, sponsors):

    suggestions = []

    for sponsor in sponsors:

        if sponsor.organization_id != orphan.organization_id:
            continue

        features = get_matching_features(orphan, sponsor)

        if features is None:
            continue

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

    suggestions.sort(
        key=lambda item: item['match_percentage'],
        reverse=True
    )

    return suggestions


def train():
    return train_matching_model()



