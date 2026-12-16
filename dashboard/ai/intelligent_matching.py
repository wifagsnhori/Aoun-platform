
from django.db.models import Count, Sum, Q

from sponsors.models import Sponsor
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


def _get_sponsor_matching_data(sponsor, organization_id=None):

    if organization_id is None:
        organization_id = sponsor.organization_id

    sponsorships = Sponsorship.objects.filter(
        sponsor=sponsor,
        organization_id=organization_id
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
        organization_id=organization_id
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
    ]

    if not sponsor_ids:
        return {}

    # التحقق من ارتباط الكفلاء بالجمعية
    # سواء كانت الجمعية الأساسية أو جمعية إضافية.
    eligible_sponsor_ids = list(
        Sponsor.objects.filter(
            pk__in=sponsor_ids
        ).filter(
            Q(organization_id=organization_id) |
            Q(organizations__id=organization_id)
        ).values_list(
            'id',
            flat=True
        ).distinct()
    )

    if not eligible_sponsor_ids:
        return {}

    sponsorship_rows = Sponsorship.objects.filter(
        sponsor_id__in=eligible_sponsor_ids,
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
        sponsorship__sponsor_id__in=eligible_sponsor_ids,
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

    for sponsor_id in eligible_sponsor_ids:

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

    belongs_to_organization = (
        sponsor.organization_id == orphan.organization_id
        or sponsor.organizations.filter(
            pk=orphan.organization_id
        ).exists()
    )

    if not belongs_to_organization:
        return None

    orphan_data = _get_orphan_matching_data(orphan)

    sponsor_data = _get_sponsor_matching_data(
        sponsor,
        orphan.organization_id
    )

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

    sponsors = list(sponsors)

    orphan_data = _get_orphan_matching_data(orphan)

    sponsors_data = _get_all_sponsors_matching_data(
        sponsors,
        orphan.organization_id
    )

    for sponsor in sponsors:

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
                f'(orphan={orphan.id}, sponsor={sponsor.id}): {error}',
                flush=True
            )

            continue

    suggestions.sort(
        key=lambda item: item['match_percentage'],
        reverse=True
    )

    return suggestions


def train():
    return train_matching_model()
