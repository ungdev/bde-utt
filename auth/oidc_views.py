from mozilla_django_oidc.views import OIDCAuthenticationRequestView  # type: ignore[import-untyped]

from auth.oidc_discovery import get_oidc_setting


class DiscoveryOIDCAuthenticationRequestView(OIDCAuthenticationRequestView):
    @staticmethod
    def get_settings(attr, *args):
        return get_oidc_setting(attr, *args)
