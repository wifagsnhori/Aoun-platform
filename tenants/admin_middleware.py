
from django.http import HttpResponseForbidden


class AdminRoleMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        if (
            request.path.startswith('/admin/')
            and request.user.is_authenticated
            and request.user.role != 'ADMIN'
        ):
            return HttpResponseForbidden(
                'ليس لديك صلاحية لدخول لوحة إدارة النظام.'
            )

        return self.get_response(request)
