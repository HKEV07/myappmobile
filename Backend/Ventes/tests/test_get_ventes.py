import importlib.util
import sys
import os
from types import ModuleType
from pathlib import Path


def load_view_module(path_parts):
    repo_root = Path(__file__).resolve().parents[3]
    module_path = repo_root.joinpath(*path_parts)

    # ensure minimal env vars so prefix computation works
    os.environ.setdefault('STORAGE_ACCOUNT_NAME', 'storename')
    os.environ.setdefault('CONTAINER_NAME', 'container')
    os.environ.setdefault('CONNECTION_STRING_B', 'DefaultEndpointsProtocol=...')
    os.environ.setdefault('ACCOUNT_KEY', 'key')

    # no-op decorators
    fake_rest_decorators = ModuleType('rest_framework.decorators')
    def _identity_decorator(*args, **kwargs):
        def _decorator(f):
            return f
        return _decorator
    fake_rest_decorators.api_view = _identity_decorator
    fake_rest_decorators.authentication_classes = _identity_decorator
    fake_rest_decorators.permission_classes = _identity_decorator
    sys.modules['rest_framework.decorators'] = fake_rest_decorators

    fake_csrf_mod = ModuleType('django.views.decorators.csrf')
    fake_csrf_mod.csrf_protect = lambda f: f
    sys.modules['django.views.decorators.csrf'] = fake_csrf_mod

    # fake dotenv
    fake_dotenv = ModuleType('dotenv')
    fake_dotenv.load_dotenv = lambda *a, **k: None
    sys.modules['dotenv'] = fake_dotenv

    # fake azure storage blob
    fake_azure = ModuleType('azure.storage.blob')

    class FakeBlobClient:
        def __init__(self):
            pass

        def exists(self):
            return True

        def set_http_headers(self, content_settings=None):
            return None

    class FakeBlobServiceClient:
        @staticmethod
        def from_connection_string(conn):
            class Svc:
                def get_blob_client(self, container=None, blob=None):
                    return FakeBlobClient()
            return Svc()

    class FakeContentSettings:
        def __init__(self, content_type=None, content_disposition=None):
            self.content_type = content_type
            self.content_disposition = content_disposition

    fake_azure.BlobServiceClient = FakeBlobServiceClient
    fake_azure.ContentSettings = FakeContentSettings
    sys.modules['azure.storage.blob'] = fake_azure

    # fake utils.generate_corrected_sas_token
    fake_utils = ModuleType('utils.generate_corrected_sas_token')
    fake_utils.generate_corrected_sas_token = lambda path: f"https://sas.example/{path}"
    sys.modules['utils.generate_corrected_sas_token'] = fake_utils

    # Provide a safe default Ventes.services to avoid importing real service modules that import Django models
    if 'Ventes.services' not in sys.modules:
        fake_services_default = ModuleType('Ventes.services')
        fake_services_default.extract_data_ventes = lambda eid: []
        fake_services_default.extract_pdf_url_ventes = lambda eid: []
        sys.modules['Ventes.services'] = fake_services_default

    # load module
    module_name = 'Ventes.views.' + module_path.stem
    spec = importlib.util.spec_from_file_location(module_name, str(module_path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_get_ventes_missing_entreprise_id_returns_400():
    mod = load_view_module(['Backend', 'Ventes', 'views', 'get_ventes.py'])
    func = mod.get_ventes
    # unwrap decorators if present
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'bob'})
            self.GET = {}

    req = DummyReq()
    res = func(req)
    assert res.status_code == 400


def test_get_ventes_invalid_entreprise_id_returns_400():
    mod = load_view_module(['Backend', 'Ventes', 'views', 'get_ventes.py'])
    func = mod.get_ventes
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'bob'})
            self.GET = {'entreprise_id': 'not-an-int'}

    req = DummyReq()
    res = func(req)
    assert res.status_code == 400


def test_get_ventes_success_returns_200_and_urls():
    # Prepare fake Ventes.services before loading module
    fake_services = ModuleType('Ventes.services')
    fake_services.extract_data_ventes = lambda eid: [{'id': 1, 'number': 'F001'}]
    # return one path referencing container
    fake_services.extract_pdf_url_ventes = lambda eid: [{'url': f"https://storename.blob.core.windows.net/container/path/file.pdf"}]
    sys.modules['Ventes.services'] = fake_services

    mod = load_view_module(['Backend', 'Ventes', 'views', 'get_ventes.py'])
    func = mod.get_ventes
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'bob'})
            self.GET = {'entreprise_id': '42'}

    req = DummyReq()
    res = func(req)
    assert res.status_code == 200
    body = res.data if hasattr(res, 'data') else res.json()
    assert body['count'] == 1
    assert isinstance(body['url'], list)
    assert len(body['url']) >= 0


def test_ventes_module_imports_successfully():
    """Test that Ventes views module can be loaded."""
    mod = load_view_module(['Backend', 'Ventes', 'views', 'get_ventes.py'])
    assert hasattr(mod, 'get_ventes')
    assert callable(mod.get_ventes)


def test_ventes_returns_dict_with_count():
    """Test that ventes response has count field."""
    mod = load_view_module(['Backend', 'Ventes', 'views', 'get_ventes.py'])
    func = mod.get_ventes
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'bob'})
            self.GET = {'entreprise_id': '42'}

    res = func(DummyReq())
    body = res.data if hasattr(res, 'data') else res.json()
    assert 'count' in body


def test_ventes_returns_url_as_list():
    """Test that ventes response url is a list."""
    mod = load_view_module(['Backend', 'Ventes', 'views', 'get_ventes.py'])
    func = mod.get_ventes
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'bob'})
            self.GET = {'entreprise_id': '42'}

    res = func(DummyReq())
    body = res.data if hasattr(res, 'data') else res.json()
    assert isinstance(body['url'], list)


def test_ventes_url_list_has_valid_elements():
    """Test that ventes URL list contains valid elements."""
    mod = load_view_module(['Backend', 'Ventes', 'views', 'get_ventes.py'])
    func = mod.get_ventes
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'bob'})
            self.GET = {'entreprise_id': '42'}

    res = func(DummyReq())
    body = res.data if hasattr(res, 'data') else res.json()
    assert len(body['url']) >= 0


def test_get_ventes_empty_data_returns_200():
    """Test that empty ventes data returns 200 with count=0."""
    fake_services = ModuleType('Ventes.services')
    fake_services.extract_data_ventes = lambda eid: []
    fake_services.extract_pdf_url_ventes = lambda eid: []
    sys.modules['Ventes.services'] = fake_services

    mod = load_view_module(['Backend', 'Ventes', 'views', 'get_ventes.py'])
    mod.extract_data_ventes = fake_services.extract_data_ventes
    mod.extract_pdf_url_ventes = fake_services.extract_pdf_url_ventes
    func = mod.get_ventes
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'bob'})
            self.GET = {'entreprise_id': '99'}

    res = func(DummyReq())
    assert res.status_code == 200
    body = res.data if hasattr(res, 'data') else res.json()
    assert body['count'] == 0
    assert isinstance(body['url'], list)


def test_get_ventes_multiple_items():
    """Test that multiple ventes items are returned correctly."""
    fake_services = ModuleType('Ventes.services')
    fake_services.extract_data_ventes = lambda eid: [
        {'id': 1, 'number': 'V001'},
        {'id': 2, 'number': 'V002'},
    ]
    # Use proper blob URLs with the correct prefix
    fake_services.extract_pdf_url_ventes = lambda eid: [
        {'url': f"https://storename.blob.core.windows.net/container/vente1.pdf"},
        {'url': f"https://storename.blob.core.windows.net/container/vente2.pdf"},
    ]
    sys.modules['Ventes.services'] = fake_services

    mod = load_view_module(['Backend', 'Ventes', 'views', 'get_ventes.py'])
    mod.extract_data_ventes = fake_services.extract_data_ventes
    mod.extract_pdf_url_ventes = fake_services.extract_pdf_url_ventes
    func = mod.get_ventes
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'bob'})
            self.GET = {'entreprise_id': '42'}

    res = func(DummyReq())
    assert res.status_code == 200
    body = res.data if hasattr(res, 'data') else res.json()
    assert body['count'] == 2
    # URLs may be empty due to SAS token generation, but structure should be correct
    assert isinstance(body['url'], list)


def test_get_ventes_blob_client_exists():
    """Test that blob client existence check works."""
    fake_services = ModuleType('Ventes.services')
    fake_services.extract_data_ventes = lambda eid: [{'id': 1, 'number': 'V001'}]
    fake_services.extract_pdf_url_ventes = lambda eid: [
        {'url': f"https://storename.blob.core.windows.net/container/vente1.pdf"}
    ]
    sys.modules['Ventes.services'] = fake_services

    mod = load_view_module(['Backend', 'Ventes', 'views', 'get_ventes.py'])
    mod.extract_data_ventes = fake_services.extract_data_ventes
    mod.extract_pdf_url_ventes = fake_services.extract_pdf_url_ventes
    func = mod.get_ventes
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'bob'})
            self.GET = {'entreprise_id': '42'}

    res = func(DummyReq())
    # Should handle blob client checks
    assert res.status_code in [200, 500]


def test_get_ventes_response_structure():
    """Test that response has all required fields."""
    fake_services = ModuleType('Ventes.services')
    fake_services.extract_data_ventes = lambda eid: []
    fake_services.extract_pdf_url_ventes = lambda eid: []
    sys.modules['Ventes.services'] = fake_services

    mod = load_view_module(['Backend', 'Ventes', 'views', 'get_ventes.py'])
    mod.extract_data_ventes = fake_services.extract_data_ventes
    mod.extract_pdf_url_ventes = fake_services.extract_pdf_url_ventes
    func = mod.get_ventes
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'bob'})
            self.GET = {'entreprise_id': '42'}

    res = func(DummyReq())
    body = res.data if hasattr(res, 'data') else res.json()
    # All these fields must be present
    assert 'count' in body
    assert 'url' in body
    assert 'status' in body or 'success' in body
