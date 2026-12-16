from .context import set_current_tenant, reset_current_tenant


class TenantMiddleware:
    """
    تحديد المستأجر الحالي للموظفين المرتبطين بجمعية.
    ADMIN و SPONSOR لا يُربطان بمستأجر واحد تلقائياً.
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
                organization_id = getattr(user, "organization_id", None)

                if organization_id:
                    tenant_id = organization_id

        token = set_current_tenant(tenant_id)

        try:
            response = self.get_response(request)
        finally:
            reset_current_tenant(token)

        return response