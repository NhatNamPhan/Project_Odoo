"""Login/deep-link regression. Fixtures are permitted only in a disposable DB.

Usage: python check_navigation_http.py TEST_DB 8071
       python check_navigation_http.py datn_db 8069 --read-only
"""
from http.cookiejar import CookieJar
import json
import sys
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPCookieProcessor, Request, build_opener
from lxml import html

database = sys.argv[1]
readonly = '--read-only' in sys.argv
assert database.startswith('datn_v4_') or (database == 'datn_db' and readonly)
base_url = 'http://127.0.0.1:' + sys.argv[2]
canonical = base_url + '/odoo/quan-ly-do-an'


class Client:
    def __init__(self):
        self.opener = build_opener(HTTPCookieProcessor(CookieJar()))

    def response(self, route, params):
        body = json.dumps({'jsonrpc': '2.0', 'method': 'call', 'params': params, 'id': 1}).encode()
        with self.opener.open(Request(base_url + route, data=body,
                headers={'Content-Type': 'application/json'}), timeout=120) as r:
            return json.load(r)

    def rpc(self, route, params):
        value = self.response(route, params)
        assert not value.get('error'), value.get('error')
        return value.get('result')

    def login(self, login, password):
        assert self.rpc('/web/session/authenticate',
            {'db': database, 'login': login, 'password': password})['uid']

    def call(self, model, method, args, **kwargs):
        return self.rpc('/web/dataset/call_kw/' + model + '/' + method,
            {'model': model, 'method': method, 'args': args, 'kwargs': kwargs})

    def page(self, route):
        with self.opener.open(base_url + route, timeout=120) as r:
            assert r.status == 200
            return r.geturl(), r.read()

    def action(self, identifier):
        return self.rpc('/web/action/load', {'action_id': identifier})


admin_login = 'admin@ute.udn.vn' if readonly else 'admin'
admin = Client()
admin.login(admin_login, 'admin')
workspace = admin.action('quanly_datn.action_workspace')
assert workspace['path'] == 'quan-ly-do-an' and workspace['tag'] == 'quanly_datn.workspace'
assert admin.action('quan-ly-do-an')['id'] == workspace['id']
valid_action = admin.action('quanly_datn.action_dotdoan')
assert valid_action['type'] == 'ir.actions.act_window'
assert valid_action['res_model'] == 'quanly.dotdoan'
missing = 160
assert not admin.call('ir.actions.actions', 'search_count', [[['id', '=', missing]]]), 'Fixture requires an obsolete action ID'


def check_project_user(client, role):
    for route in ('/odoo/action-160', '/odoo/action-160/23',
                  '/odoo/action-%s/23/action-160/24?debug=1' % valid_action['id']):
        final_url, _body = client.page(route)
        assert final_url == canonical, (route, final_url)
    for identifier in (missing, str(missing), 2147483647):
        recovered = client.action(identifier)
        assert recovered['id'] == workspace['id'] and recovered['path'] == 'quan-ly-do-an'
    unchanged = client.action('quanly_datn.action_dotdoan')
    assert unchanged['id'] == valid_action['id'] and unchanged['type'] == 'ir.actions.act_window'
    path = '/odoo/action-%s' % valid_action['id']
    assert client.page(path)[0] == base_url + path, 'Valid deep links must remain intact'
    overview = client.call('quanly.workspace', 'get_overview', [])
    assert overview['role'] == role
    typo = client.response('/web/action/load', {'action_id': 'quanly_datn.missing_action_typo'})
    assert typo.get('error') and typo['error']['data']['name'].endswith('MissingActionError')


check_project_user(admin, 'bcn')

# Actual form login: old URL -> login form -> POST credentials -> canonical URL.
browser = Client()
login_url, login_html = browser.page('/odoo/action-160?' + urlencode({'db': database}))
assert '/web/login' in login_url
page = html.fromstring(login_html)
csrf = page.xpath('//input[@name="csrf_token"]/@value')[0]
redirect = parse_qs(urlsplit(login_url).query)['redirect'][0]
body = urlencode({'login': admin_login, 'password': 'admin',
                  'csrf_token': csrf, 'redirect': redirect}).encode()
with browser.opener.open(Request(login_url, data=body,
        headers={'Content-Type': 'application/x-www-form-urlencoded'}), timeout=120) as r:
    assert r.geturl() == canonical, r.geturl()
anonymous = Client().response('/web/action/load', {'action_id': 160})
assert anonymous.get('error'), 'Unauthenticated action RPC must remain blocked'
print('PASS: obsolete GET/breadcrumb/hash RPC recover; form login redirects correctly; valid links and authentication preserved')

if not readonly:
    def group(module, name):
        return admin.call('ir.model.data', 'search_read',
            [[['module', '=', module], ['name', '=', name]]], fields=['res_id'])[0]['res_id']

    internal = group('base', 'group_user')
    for role, suffix, role_group in (
        ('sinh_vien', 'sv', 'group_datn_sinh_vien'),
        ('giang_vien', 'gv', 'group_datn_giang_vien'),
        (False, 'plain', False),
    ):
        groups = [internal] + ([group('quanly_datn', role_group)] if role_group else [])
        login = 'test_nav_' + suffix
        admin.call('res.users', 'create', [{'login': login, 'name': 'Navigation test ' + suffix,
            'email': login + '@example.test', 'password': 'Nav123456', 'groups_id': [[6, 0, groups]]}])
        client = Client()
        client.login(login, 'Nav123456')
        if role:
            check_project_user(client, role)
        else:
            error = client.response('/web/action/load', {'action_id': 160})
            assert error.get('error') and error['error']['data']['name'].endswith('MissingActionError')
    print('PASS: lecturer/student recover to their own dashboard; non-project users keep the core error behavior')
