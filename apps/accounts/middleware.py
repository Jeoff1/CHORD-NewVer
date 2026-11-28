from django.conf import settings
from django.shortcuts import redirect
from django.urls import reverse

# Pages a person who must confirm their email, or change their Temporary
# Password, may still open.
VERIFY_ALLOWED = ("accounts:verify_email", "accounts:logout")
CHANGE_ALLOWED = ("accounts:password_change", "accounts:logout")


class PasswordChangeRequiredMiddleware:
    """Sends a signed-in person whose account still has its Temporary
    Password to Confirm your email (when it asks for that, 29 Nov 2026) and
    then to Change password, from every other page (Phase 9A, A4)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated:
            if user.must_verify_email:
                target, allowed = "accounts:verify_email", VERIFY_ALLOWED
            elif user.must_change_password:
                target, allowed = "accounts:password_change", CHANGE_ALLOWED
            else:
                return self.get_response(request)
            paths = {reverse(name) for name in allowed}
            # Static files and public media (the church logo) still load.
            prefixes = tuple(
                "/" + url.strip("/") + "/"
                for url in (settings.STATIC_URL, settings.MEDIA_URL)
                if url and url.strip("/")
            )
            if request.path not in paths and not request.path.startswith(prefixes):
                return redirect(target)
        return self.get_response(request)
