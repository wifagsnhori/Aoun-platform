from functools import wraps
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden


def role_required(*allowed_roles):

    def decorator(view_func):

        @login_required
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):

            # التحقق من صلاحية المستخدم
            if request.user.role not in allowed_roles:
                return HttpResponseForbidden(
                    'ليس لديك صلاحية للوصول إلى هذه الصفحة'
                )

            # التحقق من ارتباط المستخدم بجمعية
            # باستثناء مدير النظام والكفيل
            if (
                request.user.role not in ['ADMIN', 'SPONSOR']
                and not request.user.organization_id
            ):
                return HttpResponseForbidden(
                    'حسابك غير مرتبط بجمعية.'
                )

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator
