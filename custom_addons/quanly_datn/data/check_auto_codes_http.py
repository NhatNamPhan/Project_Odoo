"""Concurrent HTTP saves on a disposable, freshly installed database only."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from http.cookiejar import CookieJar
from urllib.request import HTTPCookieProcessor, Request, build_opener
from lxml import etree

database = sys.argv[1]
assert database.startswith('datn_v4_') and database != 'datn_db'
url = 'http://127.0.0.1:' + (sys.argv[2] if len(sys.argv) > 2 else '8071')
login = sys.argv[3] if len(sys.argv) > 3 else 'admin'


class Client:
    def __init__(self, login=login, password='admin'):
        self.opener = build_opener(HTTPCookieProcessor(CookieJar()))
        assert self.rpc('/web/session/authenticate', {'db': database, 'login': login, 'password': password})['uid']

    def raw(self, route, params):
        data = json.dumps({'jsonrpc': '2.0', 'method': 'call', 'params': params, 'id': 1}).encode()
        with self.opener.open(Request(url + route, data=data, headers={'Content-Type': 'application/json'}), timeout=90) as response:
            return json.load(response)

    def rpc(self, route, params):
        data = self.raw(route, params)
        assert 'error' not in data, data.get('error')
        return data.get('result')

    def call(self, model, method, args, **kwargs):
        return self.rpc('/web/dataset/call_kw/' + model + '/' + method, {'model': model, 'method': method, 'args': args, 'kwargs': kwargs})

    def denied(self, model, method, args, text):
        data = self.raw('/web/dataset/call_kw/' + model + '/' + method, {'model': model, 'method': method, 'args': args, 'kwargs': {}})
        assert data.get('error') and text in data['error']['data']['message'], data


admin = Client()
for model, field in (('quanly.dotdoan', 'ma_dot'), ('quanly.detai', 'ma_de_tai'), ('quanly.hoidong', 'ma_hoi_dong')):
    views = admin.call(model, 'get_views', [], views=[[False, 'form']], options={})
    arch = etree.fromstring(views['views']['form']['arch'])
    assert all(n.get('readonly') in ('1', 'True') for n in arch.xpath(".//field[@name='" + field + "']"))
    for _ in range(2):
        assert admin.call(model, 'default_get', [[field]], context={'default_' + field: 'FORGED'})[field] == 'Tự động khi lưu'
print('PASS HTTP: New forms display readonly placeholders and ignore forged default codes')


if not admin.call('quanly.namhoc', 'search_count', [[['nam_bat_dau','=',2026]]]):
    admin.call('quanly.namhoc', 'create', [{'nam_bat_dau':2026}])
head_id = admin.call('quanly.giangvien', 'create', [{
    'ma_gv': 'CODEHEAD', 'ho_ten': 'Trưởng bộ môn kiểm thử', 'email': 'codehead@example.test',
    'mat_khau_ban_dau': 'Test-head-only',
}])
admin.call('quanly.giangvien', 'action_toggle_head', [[head_id]])
head = Client('CODEHEAD', 'Test-head-only')


def save(index):
    client = Client('CODEHEAD', 'Test-head-only')
    values = {'ngay_bat_dau': '2027-01-10', 'nien_khoa': '2026-2027', 'hoc_ky': '2'}
    result = client.raw('/web/dataset/call_kw/quanly.dotdoan/create', {
        'model':'quanly.dotdoan', 'method':'create', 'args':[values], 'kwargs':{}})
    if result.get('error'):
        assert 'đợt' in result['error']['data']['message'].lower(), result
        return None
    return result['result']


with ThreadPoolExecutor(max_workers=8) as pool:
    ids = [item for item in pool.map(save, range(8)) if item]
assert len(ids) == 1
assert admin.call('quanly.dotdoan', 'read', [ids], fields=['ma_dot'])[0]['ma_dot'] == '2627-2'
print('PASS HTTP one semester created across eight concurrent requests')
head.denied('quanly.dotdoan', 'create', [{'ngay_bat_dau': '2026-09-10', 'nien_khoa': '2026-2027', 'ma_dot': 'MANUAL'}], 'không được nhập tay')
head.denied('quanly.dotdoan', 'write', [[ids[0]], {'ma_dot': 'EDITED'}], 'Không thể thay đổi')
head.denied('quanly.dotdoan', 'write', [[ids[0]], {'hoc_ky': '1'}], 'không thể thay đổi')
print('PASS HTTP fixed semester and code')
