from datetime import date

from django.db.models import Exists, OuterRef

from orphans.models import Orphan
from sponsorships.models import Sponsorship


def calculate_age(date_of_birth):
    """حساب عمر اليتيم بالسنوات."""

    today = date.today()

    age = today.year - date_of_birth.year

    if (today.month, today.day) < (
        date_of_birth.month,
        date_of_birth.day
    ):
        age -= 1

    return age


def get_available_orphans(
    monthly_amount,
    preferred_age_min=None,
    preferred_age_max=None,
    preferred_gender=None,
    organization=None
):
    """
    إرجاع الأيتام المناسبين لتفضيلات الكفيل.
    المبلغ الشهري يُسجل كقدرة للكفيل ولا يُعامل كتكلفة للاحتياجات.
    """

    if monthly_amount is None or monthly_amount <= 0:
        return []

    active_sponsorships = Sponsorship.objects.filter(
        orphan_id=OuterRef('pk'),
        status='ACTIVE'
    )

    orphans = Orphan.objects.filter(
        status='ACTIVE'
    ).annotate(
        has_active_sponsorship=Exists(active_sponsorships)
    ).filter(
        has_active_sponsorship=False
    ).select_related(
        'organization'
    )

    if organization is not None:
        orphans = orphans.filter(
            organization=organization
        )

    results = []

    for orphan in orphans:

        age = calculate_age(orphan.date_of_birth)

        if (
            preferred_age_min is not None
            and age < preferred_age_min
        ):
            continue

        if (
            preferred_age_max is not None
            and age > preferred_age_max
        ):
            continue

        if (
            preferred_gender
            and preferred_gender != 'ANY'
            and orphan.gender != preferred_gender
        ):
            continue

        results.append({
            'orphan': orphan,
            'age': age,
            'gender': orphan.get_gender_display(),
            'organization': orphan.organization.name,
            'match_percentage': 100
        })

    return results