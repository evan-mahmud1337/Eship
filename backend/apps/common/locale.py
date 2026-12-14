from django.conf import settings
from django.utils import translation
from django.utils.cache import patch_vary_headers


class BengaliFirstLocaleMiddleware:
    """Picks the UI language. Bengali unless the user chose otherwise.

    - Web pages: the language cookie set by the language switcher, otherwise Bengali.
      The browser's Accept-Language is ignored on purpose: most browsers in Bangladesh
      send English, and we want Bengali by default.
    - API (/api/): the app sends Accept-Language for the language its user picked.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.supported = {code for code, _ in settings.LANGUAGES}

    def __call__(self, request):
        lang = request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME)
        if lang not in self.supported:
            if request.path.startswith("/api/"):
                lang = translation.get_language_from_request(request)
            else:
                lang = settings.LANGUAGE_CODE
        translation.activate(lang)
        request.LANGUAGE_CODE = lang
        response = self.get_response(request)
        response.headers.setdefault("Content-Language", lang)
        patch_vary_headers(response, ("Accept-Language", "Cookie"))
        return response
