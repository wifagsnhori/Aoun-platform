
from django.db.models import Count, Q

from sponsorships.models import Sponsorship
from payments.models import Payment

from .ml_utils import train_classifier, predict_probability


FEATURES = [
    'total_sponsorships',
    'active_sponsorships',
    'completed_payments',
    'pending_payments',
    'failed_payments',
    'payment_rate'
]


def get_sponsor_features(sponsor):

    sponsorships = Sponsorship.objects.filter(
        sponsor=sponsor,
        organization=sponsor.organization
    )

    sponsorship_data = sponsorships.aggregate(
        total_sponsorships=Count('id'),
        active_sponsorships=Count(
            'id',
            filter=Q(status='ACTIVE')
        )
    )

    payments = Payment.objects.filter(
        sponsorship__in=sponsorships,
        organization=sponsor.organization
    )

    payment_data = payments.aggregate(
        completed=Count(
            'id',
            filter=Q(status='COMPLETED')
        ),
        pending=Count(
            'id',
            filter=Q(status='PENDING')
        ),
        failed=Count(
            'id',
            filter=Q(status='FAILED')
        )
    )

    completed = payment_data['completed'] or 0
    pending = payment_data['pending'] or 0
    failed = payment_data['failed'] or 0

    total_payments = completed + pending + failed

    payment_rate = (
        completed / total_payments
        if total_payments > 0 else 0
    )

    return {
        'total_sponsorships': (
            sponsorship_data['total_sponsorships'] or 0
        ),
        'active_sponsorships': (
            sponsorship_data['active_sponsorships'] or 0
        ),
        'completed_payments': completed,
        'pending_payments': pending,
        'failed_payments': failed,
        'payment_rate': payment_rate
    }


def train_sponsor_model():

    return train_classifier(
        'sponsor_training.csv',
        'sponsor_model.joblib',
        FEATURES,
        'will_continue'
    )


def predict_sponsor(sponsor):

    values = get_sponsor_features(sponsor)

    probabilities = predict_probability(
        'sponsor_model.joblib',
        values
    )

    if probabilities is None:

        return {
            'prediction': 'لا توجد بيانات تدريب كافية',
            'probability': None,
            'method': 'غير متاح'
        }

    probability = probabilities.get('1', 0)

    return {
        'prediction': (
            'متوقع الاستمرار'
            if probability >= 0.5
            else 'احتمال عدم الاستمرار'
        ),
        'probability': round(probability * 100, 2),
        'method': 'Machine Learning'
    }


def train():
    return train_sponsor_model()

