import importlib.util
import json
import sys
from types import ModuleType
from pathlib import Path

import pytest
from rest_framework.test import APIRequestFactory


def load_module(path_parts):
    repo_root = Path(__file__).resolve().parents[3]
    module_path = repo_root.joinpath(*path_parts)

    # pre-insert fake service modules to avoid importing project models
    fake_service = ModuleType("Auth.services.get_user_by_email")
    fake_service.get_user_by_email = lambda email: None
    fake_service.get_user_by_email_and_company = lambda email, company: None
    sys.modules["Auth.services.get_user_by_email"] = fake_service

    # fake bcrypt to avoid native dependency
    fake_bcrypt = ModuleType("bcrypt")
    fake_bcrypt.checkpw = lambda a, b: False
    sys.modules["bcrypt"] = fake_bcrypt

    spec = importlib.util.spec_from_file_location('tmp_mod', str(module_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_get_csrf_token_returns_token():
    mod = load_module(['Backend', 'Auth', 'views', 'login_view.py'])
    factory = APIRequestFactory()
    req = factory.get('/')
    res = mod.get_csrf_token(req)
    assert res.status_code == 200
    data = json.loads(res.content)
    assert 'csrftoken' in data


def test_csrf_token_format():
    """Test that CSRF token is returned in correct format."""
    mod = load_module(['Backend', 'Auth', 'views', 'login_view.py'])
    factory = APIRequestFactory()
    req = factory.get('/')
    res = mod.get_csrf_token(req)
    data = json.loads(res.content)
    assert isinstance(data['csrftoken'], str)
    assert len(data['csrftoken']) > 0


def test_csrf_module_imports():
    """Test that CSRF-related imports work correctly."""
    mod = load_module(['Backend', 'Auth', 'views', 'login_view.py'])
    assert hasattr(mod, 'get_csrf_token')
    assert callable(mod.get_csrf_token)


def test_csrf_token_module_has_required_imports():
    """Test that login_view module has all required imports."""
    mod = load_module(['Backend', 'Auth', 'views', 'login_view.py'])
    # Should have Response from rest_framework
    assert hasattr(mod, 'Response') or 'Response' in str(dir(mod))
    # Should have get_token from django.middleware.csrf
    assert hasattr(mod, 'get_token') or 'get_token' in str(dir(mod))


def test_profile_view_endpoint_exists():
    """Test that profile_view endpoint is defined."""
    mod = load_module(['Backend', 'Auth', 'views', 'login_view.py'])
    assert hasattr(mod, 'profile_view')
    assert callable(mod.profile_view)


def test_csrf_token_with_request_headers():
    """Test that get_csrf_token properly uses request headers."""
    mod = load_module(['Backend', 'Auth', 'views', 'login_view.py'])
    factory = APIRequestFactory()
    req = factory.get('/', HTTP_X_CSRFTOKEN='test-token')
    res = mod.get_csrf_token(req)
    assert res.status_code == 200


def test_csrf_token_returns_json_response():
    """Test that get_csrf_token returns proper JSON response."""
    mod = load_module(['Backend', 'Auth', 'views', 'login_view.py'])
    factory = APIRequestFactory()
    req = factory.get('/')
    res = mod.get_csrf_token(req)
    assert res.status_code == 200
    data = json.loads(res.content)
    assert isinstance(data, dict)

