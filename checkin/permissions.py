from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect

from checkin.models import Festival, Membership


def membership_required(roles=None):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped_view(request, festival_slug, *args, **kwargs):
            festival = get_object_or_404(Festival, slug=festival_slug)
            membership = Membership.objects.filter(user=request.user, festival=festival).first()
            if membership is None or (roles is not None and membership.role not in roles):
                messages.error(request, "Vous n'avez pas accès à cette page.")
                return redirect("checkin:select_festival")
            request.festival = festival
            request.membership = membership
            return view_func(request, festival_slug, *args, **kwargs)
        return wrapped_view
    return decorator


def can_reset_password(membership):
    """Un organisateur ne peut réinitialiser que les comptes qui n'appartiennent qu'à son festival.

    Sans cette limite, il pourrait prendre le contrôle d'un compte possédant d'autres festivals
    (ou d'un compte d'administration).
    """
    user = membership.user
    if user.is_staff or user.is_superuser:
        return False
    return user.memberships.count() == 1
