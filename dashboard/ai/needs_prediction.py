

from orphan_needs.models import OrphanNeed

from .ml_utils import train_classifier, predict_probability


FEATURES = [
    'age',
    'gender',
    'pending_needs',
    'health_needs',
    'total_cost',
    'education_needs',
    'food_needs'
]


def train():

    return train_classifier(
        'needs_training.csv',
        'needs_model.joblib',
        FEATURES,
        'high_need_next_period'
    )


def predict_orphan_needs(orphan):

    from .orphan_classification import get_orphan_features

    values = get_orphan_features(orphan)

    needs = OrphanNeed.objects.filter(
        orphan=orphan,
        status='PENDING'
    )

    values['education_needs'] = needs.filter(
        category='EDUCATION'
    ).count()

    values['food_needs'] = needs.filter(
        category='FOOD'
    ).count()

    probabilities = predict_probability(
        'needs_model.joblib',
        values
    )

    if probabilities is None:

        return {
            'prediction': 'لا توجد بيانات تدريب كافية',
            'probabilities': None,
            'method': 'غير متاح'
        }

    high_probability = probabilities.get('1', 0)

    return {
        'prediction': (
            'احتمال مرتفع لظهور احتياج جديد'
            if high_probability >= 0.5
            else 'احتمال منخفض لظهور احتياج جديد'
        ),
        'probabilities': probabilities,
        'method': 'Machine Learning'
    }


