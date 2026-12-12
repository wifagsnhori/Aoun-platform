
from datetime import date

from django.db.models import Count, Sum, Q

from orphans.models import Orphan
from orphan_needs.models import OrphanNeed

from .ml_utils import (
    train_classifier,
    predict_probability
)


FEATURES = [
    'age',
    'gender',
    'pending_needs',
    'health_needs',
    'total_cost'
]


def _get_age(orphan):

    if not orphan.date_of_birth:
        return 0

    today = date.today()

    age = today.year - orphan.date_of_birth.year

    if (today.month, today.day) < (
        orphan.date_of_birth.month,
        orphan.date_of_birth.day
    ):
        age -= 1

    return age


def _build_features(orphan, needs_data=None):

    if needs_data is None:

        needs_data = OrphanNeed.objects.filter(
            orphan=orphan
        ).aggregate(
            pending_needs=Count(
                'id',
                filter=Q(status='PENDING')
            ),
            health_needs=Count(
                'id',
                filter=Q(
                    status='PENDING',
                    category='HEALTH'
                )
            ),
            total_cost=Sum(
                'estimated_cost',
                filter=Q(status='PENDING')
            )
        )

    return {
        'age': _get_age(orphan),
        'gender': 1 if orphan.gender == 'MALE' else 0,
        'pending_needs': needs_data['pending_needs'] or 0,
        'health_needs': needs_data['health_needs'] or 0,
        'total_cost': float(needs_data['total_cost'] or 0)
    }


def get_orphan_features(orphan):

    return _build_features(orphan)


def train():

    return train_classifier(
        'orphan_training.csv',
        'orphan_model.joblib',
        FEATURES,
        'need_level'
    )


def _classify_with_values(values):

    probabilities = None

    try:

        probabilities = predict_probability(
            'orphan_model.joblib',
            values
        )

    except Exception:
        probabilities = None

    if not probabilities:

        if (
            values['health_needs'] > 0
            or values['pending_needs'] >= 2
        ):

            level = 'مرتفع'

        elif values['pending_needs'] == 1:

            level = 'متوسط'

        else:

            level = 'منخفض'

        return {
            'level': level,
            'probabilities': None,
            'method': 'Rule-Based'
        }

    level = max(
        probabilities,
        key=probabilities.get
    )

    labels = {
        'HIGH': 'مرتفع',
        'MEDIUM': 'متوسط',
        'LOW': 'منخفض'
    }

    return {
        'level': labels.get(level, level),
        'probabilities': probabilities,
        'method': 'Machine Learning'
    }


def classify_orphan(orphan):

    values = get_orphan_features(orphan)

    return _classify_with_values(values)


def classify_all(organization=None):

    orphans = Orphan.objects.all()

    if organization is not None:

        orphans = orphans.filter(
            organization=organization
        )

    orphan_list = list(orphans)

    if not orphan_list:
        return []

    orphan_ids = [
        orphan.id
        for orphan in orphan_list
    ]

    needs_data = (
        OrphanNeed.objects
        .filter(
            orphan_id__in=orphan_ids,
            status='PENDING'
        )
        .values('orphan_id')
        .annotate(
            pending_needs=Count('id'),
            health_needs=Count(
                'id',
                filter=Q(category='HEALTH')
            ),
            total_cost=Sum('estimated_cost')
        )
    )

    needs_map = {
        item['orphan_id']: item
        for item in needs_data
    }

    results = []

    for orphan in orphan_list:

        try:

            data = needs_map.get(
                orphan.id,
                {
                    'pending_needs': 0,
                    'health_needs': 0,
                    'total_cost': 0
                }
            )

            values = _build_features(
                orphan,
                data
            )

            result = _classify_with_values(values)

            results.append({
                'orphan_name': orphan.full_name,
                **result
            })

        except Exception as error:

            print(
                f'Orphan classification error '
                f'({orphan.id}): {error}'
            )

            continue

    return results

