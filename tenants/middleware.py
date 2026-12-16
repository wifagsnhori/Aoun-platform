
from django.http import HttpResponseForbidden

from .context import set_current_tenant, reset_current_tenant
from .models import Tenant


class TenantMiddleware:
    """
    تحديد المستأجر الحالي ومنع موظفي الجمعيات
    من العمل دون مستأجر نشط.
    """

    EMPLOYEE_ROLES = {
        "MANAGER",
        "ORPHAN_STAFF",
        "SPONSORSHIP_Staff",
        "ACCOUNTANT",
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        tenant_id = None
        user = getattr(request, "user", None)

        if user and user.is_authenticated:
            role = getattr(user, "role", None)

            if role in self.EMPLOYEE_ROLES:
                organization_id = getattr(
                    user,
                    "organization_id",
                    None,
                )

                # الموظف يجب أن يكون مرتبطاً بجمعية.
                if not organization_id:
                    return HttpResponseForbidden(
                        "حسابك غير مرتبط بجمعية. "
                        "يرجى التواصل مع مدير النظام."
                    )

                # يجب أن تكون للجمعية هوية مستأجر نشطة.
                tenant_id = Tenant.objects.filter(
                    organization_id=organization_id,
                    is_active=True,
                ).values_list(
                    "id",
                    flat=True,
                ).first()

                if tenant_id is None:
                    return HttpResponseForbidden(
                        "جمعيتك غير مفعّلة في نظام تعدد المستأجرين. "
                        "يرجى التواصل مع مدير النظام."
                    )

        token = set_current_tenant(tenant_id)

        try:
            return self.get_response(request)
        finally:
            reset_current_tenant(token)
