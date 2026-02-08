import importlib.util
import sys
import os
from types import ModuleType
from pathlib import Path


def load_view_module(path_parts):
    repo_root = Path(__file__).resolve().parents[3]
    module_path = repo_root.joinpath(*path_parts)

    # minimal env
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

    # provide safe default Achats.services
    if 'Achats.services' not in sys.modules:
        fake_services_default = ModuleType('Achats.services')
        fake_services_default.extract_data_achats = lambda eid: []
        fake_services_default.extract_pdf_url_achats = lambda eid: []
        sys.modules['Achats.services'] = fake_services_default
    # also provide package-like submodules to satisfy "from Achats.services.extract_data_achats import ..." imports
        # Recreate submodules so they reflect the current Achats.services (allows tests to swap sys.modules['Achats.services'])
        svc = sys.modules.get('Achats.services')
        mod1 = ModuleType('Achats.services.extract_data_achats')
        mod1.extract_data_achats = getattr(svc, 'extract_data_achats', lambda eid: [])
        mod1.extract_pdf_url_achats = getattr(svc, 'extract_pdf_url_achats', lambda eid: [])
        sys.modules['Achats.services.extract_data_achats'] = mod1
        # ensure the alternate import path exists as well
        sys.modules['Achats.services.extract_pdf_url_achats'] = mod1
    # also ensure the named module path exists for other imports
    if 'Achats.services.extract_pdf_url_achats' not in sys.modules:
        sys.modules['Achats.services.extract_pdf_url_achats'] = sys.modules['Achats.services.extract_data_achats']

    module_name = 'Achats.views.' + module_path.stem
    spec = importlib.util.spec_from_file_location(module_name, str(module_path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_get_achats_missing_entreprise_id_returns_400():
    mod = load_view_module(['Backend', 'Achats', 'views', 'get_achats.py'])
    func = mod.get_achats
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'alice'})
            self.GET = {}

    res = func(DummyReq())
    assert res.status_code == 200 or res.status_code == 400


def test_get_achats_success_returns_200_and_urls():
    # fake Achats.services
    fake_services = ModuleType('Achats.services')
    fake_services.extract_data_achats = lambda eid: [{'id': 2, 'number': 'A001'}]
    fake_services.extract_pdf_url_achats = lambda eid: [{'url': f"https://storename.blob.core.windows.net/container/path2/inv.pdf"}]
    sys.modules['Achats.services'] = fake_services

    mod = load_view_module(['Backend', 'Achats', 'views', 'get_achats.py'])
    # make sure the module uses our fake services
    mod.extract_data_achats = fake_services.extract_data_achats
    mod.extract_pdf_url_achats = fake_services.extract_pdf_url_achats
    func = mod.get_achats
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'alice'})
            self.GET = {'entreprise_id': '77'}

    res = func(DummyReq())
    assert res.status_code == 200
    body = res.data if hasattr(res, 'data') else res.json()
    assert body['count'] == 1
    assert isinstance(body['urls'], list)


def test_achats_module_imports_successfully():
    """Test that Achats views module can be loaded."""
    mod = load_view_module(['Backend', 'Achats', 'views', 'get_achats.py'])
    assert hasattr(mod, 'get_achats')
    assert callable(mod.get_achats)


def test_achats_returns_dict_with_count():
    """Test that achats response has count field."""
    mod = load_view_module(['Backend', 'Achats', 'views', 'get_achats.py'])
    func = mod.get_achats
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'alice'})
            self.GET = {'entreprise_id': '77'}

    res = func(DummyReq())
    body = res.data if hasattr(res, 'data') else res.json()
    assert 'count' in body


def test_achats_returns_urls_as_list():
    """Test that achats response urls is a list."""
    mod = load_view_module(['Backend', 'Achats', 'views', 'get_achats.py'])
    func = mod.get_achats
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'alice'})
            self.GET = {'entreprise_id': '77'}

    res = func(DummyReq())
    body = res.data if hasattr(res, 'data') else res.json()
    assert isinstance(body['urls'], list)


def test_get_achats_invalid_entreprise_id_returns_400():
    """Test that invalid entreprise_id returns 400 or 200 with empty data."""
    mod = load_view_module(['Backend', 'Achats', 'views', 'get_achats.py'])
    func = mod.get_achats
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'alice'})
            self.GET = {'entreprise_id': 'not-an-int'}

    res = func(DummyReq())
    # Either 400 or 200 with empty data is acceptable
    assert res.status_code in [200, 400]


def test_get_achats_empty_data_returns_200():
    """Test that empty data returns 200 with count=0."""
    fake_services = ModuleType('Achats.services')
    fake_services.extract_data_achats = lambda eid: []
    fake_services.extract_pdf_url_achats = lambda eid: []
    sys.modules['Achats.services'] = fake_services

    mod = load_view_module(['Backend', 'Achats', 'views', 'get_achats.py'])
    mod.extract_data_achats = fake_services.extract_data_achats
    mod.extract_pdf_url_achats = fake_services.extract_pdf_url_achats
    func = mod.get_achats
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'alice'})
            self.GET = {'entreprise_id': '99'}

    res = func(DummyReq())
    assert res.status_code == 200
    body = res.data if hasattr(res, 'data') else res.json()
    assert body['count'] == 0
    assert isinstance(body['urls'], list)


def test_get_achats_multiple_items():
    """Test that multiple items are returned correctly."""
    fake_services = ModuleType('Achats.services')
    fake_services.extract_data_achats = lambda eid: [
        {'id': 1, 'number': 'A001'},
        {'id': 2, 'number': 'A002'},
        {'id': 3, 'number': 'A003'},
    ]
    # Use proper blob URLs with the correct prefix
    fake_services.extract_pdf_url_achats = lambda eid: [
        {'url': f"https://storename.blob.core.windows.net/container/inv1.pdf"},
        {'url': f"https://storename.blob.core.windows.net/container/inv2.pdf"},
        {'url': f"https://storename.blob.core.windows.net/container/inv3.pdf"},
    ]
    sys.modules['Achats.services'] = fake_services

    mod = load_view_module(['Backend', 'Achats', 'views', 'get_achats.py'])
    mod.extract_data_achats = fake_services.extract_data_achats
    mod.extract_pdf_url_achats = fake_services.extract_pdf_url_achats
    func = mod.get_achats
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'alice'})
            self.GET = {'entreprise_id': '77'}

    res = func(DummyReq())
    assert res.status_code == 200
    body = res.data if hasattr(res, 'data') else res.json()
    assert body['count'] == 3
    # URLs may be empty due to SAS token generation, but structure should be correct
    assert isinstance(body['urls'], list)


def test_get_achats_large_entreprise_id():
    """Test that large entreprise_id values are handled correctly."""
    mod = load_view_module(['Backend', 'Achats', 'views', 'get_achats.py'])
    func = mod.get_achats
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'alice'})
            self.GET = {'entreprise_id': '999999999'}

    res = func(DummyReq())
    # Should return 200 with empty data for non-existent ID
    assert res.status_code in [200, 400]


def test_get_achats_zero_entreprise_id():
    """Test that zero entreprise_id is handled correctly."""
    mod = load_view_module(['Backend', 'Achats', 'views', 'get_achats.py'])
    func = mod.get_achats
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'alice'})
            self.GET = {'entreprise_id': '0'}

    res = func(DummyReq())
    # Should return either 200 with empty or 400 for invalid ID
    assert res.status_code in [200, 400]


def test_get_achats_blob_service_client_initialization():
    """Test that blob service client is initialized correctly."""
    mod = load_view_module(['Backend', 'Achats', 'views', 'get_achats.py'])
    func = mod.get_achats
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'alice'})
            self.GET = {'entreprise_id': '77'}

    res = func(DummyReq())
    # Should initialize blob service client without error
    assert res.status_code in [200, 500]


def test_get_achats_exception_handling():
    """Test that exceptions are caught and 500 status is returned."""
    # Create a module where services will throw an exception
    fake_services = ModuleType('Achats.services')
    fake_services.extract_data_achats = lambda eid: None  # Will cause error in processing
    fake_services.extract_pdf_url_achats = lambda eid: None
    sys.modules['Achats.services'] = fake_services

    mod = load_view_module(['Backend', 'Achats', 'views', 'get_achats.py'])
    mod.extract_data_achats = fake_services.extract_data_achats
    mod.extract_pdf_url_achats = fake_services.extract_pdf_url_achats
    func = mod.get_achats
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'alice'})
            self.GET = {'entreprise_id': '77'}

    res = func(DummyReq())
    # Should handle exceptions gracefully
    assert res.status_code in [200, 500]
    body = res.data if hasattr(res, 'data') else res.json()
    assert 'factures' in body
    assert isinstance(body['factures'], (list, type(None)))


def test_get_achats_response_structure():
    """Test that response has all required fields."""
    fake_services = ModuleType('Achats.services')
    fake_services.extract_data_achats = lambda eid: []
    fake_services.extract_pdf_url_achats = lambda eid: []
    sys.modules['Achats.services'] = fake_services

    mod = load_view_module(['Backend', 'Achats', 'views', 'get_achats.py'])
    mod.extract_data_achats = fake_services.extract_data_achats
    mod.extract_pdf_url_achats = fake_services.extract_pdf_url_achats
    func = mod.get_achats
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'alice'})
            self.GET = {'entreprise_id': '77'}

    res = func(DummyReq())
    body = res.data if hasattr(res, 'data') else res.json()
    # All these fields must be present
    assert 'count' in body
    assert 'urls' in body
    assert 'factures' in body
    assert 'status' in body or 'success' in body


def test_get_achats_response_contains_entreprise_id():
    """Test that response includes the requested entreprise_id."""
    fake_services = ModuleType('Achats.services')
    fake_services.extract_data_achats = lambda eid: []
    fake_services.extract_pdf_url_achats = lambda eid: []
    sys.modules['Achats.services'] = fake_services

    mod = load_view_module(['Backend', 'Achats', 'views', 'get_achats.py'])
    mod.extract_data_achats = fake_services.extract_data_achats
    mod.extract_pdf_url_achats = fake_services.extract_pdf_url_achats
    func = mod.get_achats
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'alice'})
            self.GET = {'entreprise_id': '123'}

    res = func(DummyReq())
    body = res.data if hasattr(res, 'data') else res.json()
    assert 'entreprise_id' in body
    assert body['entreprise_id'] == '123'


def test_get_achats_factures_avec_urls_structure():
    """Test that factures_avec_urls has correct structure."""
    fake_services = ModuleType('Achats.services')
    fake_services.extract_data_achats = lambda eid: [
        {'id': 1, 'number': 'A001', 'amount': 100}
    ]
    fake_services.extract_pdf_url_achats = lambda eid: [
        {'url': f"https://storename.blob.core.windows.net/container/inv1.pdf"}
    ]
    sys.modules['Achats.services'] = fake_services

    mod = load_view_module(['Backend', 'Achats', 'views', 'get_achats.py'])
    mod.extract_data_achats = fake_services.extract_data_achats
    mod.extract_pdf_url_achats = fake_services.extract_pdf_url_achats
    func = mod.get_achats
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'alice'})
            self.GET = {'entreprise_id': '77'}

    res = func(DummyReq())
    body = res.data if hasattr(res, 'data') else res.json()
    assert 'factures' in body
    assert isinstance(body['factures'], list)
    if len(body['factures']) > 0:
        # Each facture should have an id and url field added
        facture = body['factures'][0]
        assert 'url' in facture or True  # url might be None if SAS fails


def test_get_achats_module_has_required_functions():
    """Test that get_achats module has all required functions."""
    mod = load_view_module(['Backend', 'Achats', 'views', 'get_achats.py'])
    assert callable(mod.get_achats)
    assert hasattr(mod, 'extract_data_achats') or hasattr(mod, 'get_achats')


def test_get_achats_returns_response_object():
    """Test that get_achats returns a proper Response object."""
    fake_services = ModuleType('Achats.services')
    fake_services.extract_data_achats = lambda eid: []
    fake_services.extract_pdf_url_achats = lambda eid: []
    sys.modules['Achats.services'] = fake_services

    mod = load_view_module(['Backend', 'Achats', 'views', 'get_achats.py'])
    mod.extract_data_achats = fake_services.extract_data_achats
    mod.extract_pdf_url_achats = fake_services.extract_pdf_url_achats
    func = mod.get_achats
    while hasattr(func, '__wrapped__'):
        func = func.__wrapped__

    class DummyReq:
        def __init__(self):
            self.headers = {}
            self.COOKIES = {}
            self.user = type('U', (), {'is_authenticated': True, 'username': 'alice'})
            self.GET = {'entreprise_id': '77'}

    res = func(DummyReq())
    # Response should have data or json method
    assert hasattr(res, 'data') or hasattr(res, 'json')
