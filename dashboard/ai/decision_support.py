from orphans.models import Orphan
from sponsors.models import Sponsor
from sponsorships.models import Sponsorship
from payments.models import Payment
from orphan_needs.models import OrphanNeed


def generate_decisions(organization=None):

    orphans = Orphan.objects.all()
    sponsors = Sponsor.objects.all()
    sponsorships = Sponsorship.objects.all()
    payments = Payment.objects.all()
    needs = OrphanNeed.objects.all()

    # عزل بيانات الجمعيات
    if organization is not None:
        orphans = orphans.filter(organization=organization)
        sponsors = sponsors.filter(organization=organization)
        sponsorships = sponsorships.filter(organization=organization)
        payments = payments.filter(organization=organization)
        needs = needs.filter(orphan__organization=organization)

    decisions = []

    # حساب المؤشرات
    unsponsored = orphans.exclude(
        sponsorships__status='ACTIVE'
    ).distinct().count()

    pending_needs = needs.filter(status='PENDING').count()

    failed_payments = payments.filter(status='FAILED').count()

    pending_payments = payments.filter(status='PENDING').count()

    inactive_sponsors = sponsors.exclude(
        sponsorships__status='ACTIVE'
    ).distinct().count()

    # الأيتام غير المكفولين
    if unsponsored > 0:
        decisions.append({
            'title': 'الأيتام غير المكفولين',
            'value': unsponsored,
            'description': f'يوجد {unsponsored} يتيم بدون كفالة نشطة.',
            'recommendation': 'إعطاء الأولوية لربطهم بالكفلاء.',
            'priority': 'مرتفعة'
        })

    # الاحتياجات المعلقة
    if pending_needs > 0:
        decisions.append({
            'title': 'الاحتياجات المعلقة',
            'value': pending_needs,
            'description': f'يوجد {pending_needs} احتياج لم يتم توفيره.',
            'recommendation': 'مراجعة الاحتياجات وتوفير الأكثر أهمية.',
            'priority': 'مرتفعة'
        })

    # المدفوعات الفاشلة
    if failed_payments > 0:
        decisions.append({
            'title': 'المدفوعات الفاشلة',
            'value': failed_payments,
            'description': f'يوجد {failed_payments} عملية دفع فاشلة.',
            'recommendation': 'مراجعة عمليات الدفع والتواصل مع الكفلاء.',
            'priority': 'متوسطة'
        })

    # المدفوعات المعلقة
    if pending_payments > 0:
        decisions.append({
            'title': 'المدفوعات المعلقة',
            'value': pending_payments,
            'description': f'يوجد {pending_payments} عملية دفع قيد الانتظار.',
            'recommendation': 'متابعة عمليات الدفع وتحديث حالتها.',
            'priority': 'متوسطة'
        })

    # الكفلاء غير النشطين
    if inactive_sponsors > 0:
        decisions.append({
            'title': 'الكفلاء غير النشطين',
            'value': inactive_sponsors,
            'description': f'يوجد {inactive_sponsors} كفيل بدون كفالة نشطة.',
            'recommendation': 'التواصل معهم لمعرفة إمكانية تجديد الكفالة.',
            'priority': 'متوسطة'
        })

    # عدم وجود مشكلات
    if not decisions:
        decisions.append({
            'title': 'الوضع العام',
            'value': 0,
            'description': 'لا توجد مؤشرات تتطلب تدخلاً حالياً.',
            'recommendation': 'الاستمرار في متابعة الأداء.',
            'priority': 'منخفضة'
        })

    return decisions
