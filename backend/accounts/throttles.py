from rest_framework.throttling import SimpleRateThrottle


class UsernameRateThrottle(SimpleRateThrottle):
    """Limits guesses per account, even if the attacker changes IP address."""

    scope = "login_username"

    def get_cache_key(self, request, view):
        username = str(request.data.get("username", "")).lower()[:150]
        return self.cache_format % {"scope": self.scope, "ident": username} if username else None
