from functools import lru_cache
from urllib.parse import urlsplit

import requests
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from mozilla_django_oidc.utils import import_from_settings  # type: ignore[import-untyped]


DISCOVERY_SETTING_KEYS = {
    "OIDC_OP_AUTHORIZATION_ENDPOINT": "authorization_endpoint",
    "OIDC_OP_TOKEN_ENDPOINT": "token_endpoint",
    "OIDC_OP_USER_ENDPOINT": "userinfo_endpoint",
    "OIDC_OP_JWKS_ENDPOINT": "jwks_uri",
}

REQUIRED_DISCOVERY_FIELDS = (
    "issuer",
    *DISCOVERY_SETTING_KEYS.values(),
)


def _validate_https_url(value: object, field: str) -> str:
    if not isinstance(value, str):
        raise ImproperlyConfigured(
            f"OIDC discovery metadata must include a valid {field} URL."
        )

    parsed_url = urlsplit(value)
    allowed_schemes = {"https"}
    if settings.DEBUG:
        allowed_schemes.add("http")

    if parsed_url.scheme not in allowed_schemes or not parsed_url.netloc:
        raise ImproperlyConfigured(
            f"OIDC discovery {field} must be an absolute HTTPS URL "
            "(HTTP is allowed only with DEBUG=True)."
        )
    return value


@lru_cache(maxsize=8)
def load_oidc_discovery_document(discovery_endpoint: str) -> dict[str, object]:
    _validate_https_url(discovery_endpoint, "endpoint")

    try:
        response = requests.get(
            discovery_endpoint,
            verify=import_from_settings("OIDC_VERIFY_SSL", True),
            timeout=import_from_settings("OIDC_TIMEOUT", 10),
            proxies=import_from_settings("OIDC_PROXY", None),
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise ImproperlyConfigured(
            f"Unable to retrieve OIDC discovery metadata from {discovery_endpoint}."
        ) from exc

    try:
        metadata = response.json()
    except ValueError as exc:
        raise ImproperlyConfigured(
            "OIDC discovery endpoint did not return valid JSON."
        ) from exc

    if not isinstance(metadata, dict):
        raise ImproperlyConfigured("OIDC discovery metadata must be a JSON object.")

    for field in REQUIRED_DISCOVERY_FIELDS:
        _validate_https_url(metadata.get(field), field)

    return metadata


def get_oidc_setting(setting_name: str, *args):
    discovery_endpoint = import_from_settings("OIDC_OP_DISCOVERY_ENDPOINT", "")
    metadata_field = DISCOVERY_SETTING_KEYS.get(setting_name)
    if discovery_endpoint and metadata_field:
        metadata = load_oidc_discovery_document(discovery_endpoint)
        return metadata[metadata_field]

    return import_from_settings(setting_name, *args)
