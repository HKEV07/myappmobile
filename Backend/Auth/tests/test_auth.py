import pytest
from django.test import RequestFactory
from django.middleware.csrf import get_token


def test_get_csrf_token_direct():
    """Generate a CSRF token directly without loading the project's URLConf.

    Using RequestFactory + get_token avoids importing project urls which
    pulls in admin and application models (causing import/runtime errors
    in the isolated test settings).
    """
    rf = RequestFactory()
    req = rf.get('/')
    token = get_token(req)
    assert token is not None and token != ''


def test_csrf_token_is_string():
    """Verify that CSRF token is a string type."""
    rf = RequestFactory()
    req = rf.get('/')
    token = get_token(req)
    assert isinstance(token, str)
    assert len(token) > 0
