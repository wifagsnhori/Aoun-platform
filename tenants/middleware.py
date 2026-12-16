
from .context import set_current_tenant, reset_current_tenant
from .models import Tenant


class TenantMiddleware:
    """
    تحديد المستأجر الحالي للموظفين المرتبطين بجمعية.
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
                    user, "organization_id", None
                )

                if organization_id:
                    tenant_id = Tenant.objects.filter(
                        organization_id=organization_id,
                        is_active=True,
                    ).values_list("id", flat=True).first()

        token = set_current_tenant(tenant_id)

        try:
            response = self.get_response(request)
            return response
        finally:
            reset_current_tenant(token)
