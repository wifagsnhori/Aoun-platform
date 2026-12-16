
from contextvars import ContextVar
from typing import Optional


# رقم الجمعية الحالية داخل الطلب (Tenant ID)
_current_tenant_id: ContextVar[Optional[int]] = ContextVar(
    "aoun_current_tenant_id",
    default=None
)


def get_current_tenant_id():
    """
    إرجاع رقم الجمعية الحالية.
    يرجع None إذا لم يتم تحديد جمعية.
    """
    return _current_tenant_id.get()


def set_current_tenant(tenant_id):
    """
    تحديد الجمعية الحالية وإرجاع token
    لاستخدامه لاحقاً عند إعادة السياق السابق.
    """
    if tenant_id is not None:
        tenant_id = int(tenant_id)

    return _current_tenant_id.set(tenant_id)


def reset_current_tenant(token):
    """
    إعادة السياق السابق بعد انتهاء الطلب.
    """
    _current_tenant_id.reset(token)


def has_tenant_context():
    """
    التحقق من وجود جمعية محددة في السياق الحالي.
    """
    return get_current_tenant_id() is not None
