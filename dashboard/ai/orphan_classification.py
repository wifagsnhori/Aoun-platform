
from datetime import date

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


def get_orphan_features(orphan):

    today = date.today()

    if orphan.date_of_birth:

        age = today.year - orphan.date_of_birth.year

        if (
            today.month,
            today.day
        ) < (
            orphan.date_of_birth.month,
            orphan.date_of_birth.day
        ):
            age -= 1

    else:
        age = 0

    needs = OrphanNeed.objects.filter(
        orphan=orphan,
        status='PENDING'
    )

    health_needs = needs.filter(
        category='HEALTH'
    ).count()

    total_cost = sum(
        float(value or 0)
        for value in needs.values_list(
            'estimated_cost',
            flat=True
        )
    )

    return {
        'age': age,
        'gender': 1 if orphan.gender == 'MALE' else 0,
        'pending_needs': needs.count(),
        'health_needs': health_needs,
        'total_cost': total_cost
    }


def train():

    return train_classifier(
        'orphan_training.csv',
        'orphan_model.joblib',
        FEATURES,
        'need_level'
    )


def classify_orphan(orphan):

    values = get_orphan_features(orphan)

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


def classify_all(organization=None):

    orphans = Orphan.objects.all()

    if organization is not None:

        orphans = orphans.filter(
            organization=organization
        )

    results = []

    for orphan in orphans:

        try:

            result = classify_orphan(orphan)

            results.append({
                'orphan_name': orphan.full_name,
                **result
            })

        except Exception:
            continue

    return results

