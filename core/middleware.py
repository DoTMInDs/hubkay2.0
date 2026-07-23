import time
from django.conf import settings
from django.contrib.auth import logout
from django.contrib import messages

class AutoLogoutMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.user.is_authenticated:
            return self.get_response(request)

        # Timeout period in seconds (default: 900 = 15 minutes)
        timeout = getattr(settings, "AUTO_LOGOUT_DELAY", 60)

        last_activity = request.session.get('last_activity')
        now = int(time.time())

        if last_activity and now - last_activity > timeout:
            logout(request)
            messages.info(request, "You have been logged out due to inactivity.")
        else:
            request.session['last_activity'] = now

        return self.get_response(request) 