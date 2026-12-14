"""Concurrent HTTP saves on a disposable, freshly installed database only."""
import json
import re
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from http.cookiejar import CookieJar
from urllib.request import HTTPCookieProcessor, Request, build_opener
from lxml import etree

database = sys.argv[1]
assert database.startswith('datn_v4_') and database != 'datn_db'
url = 'http://127.0.0.1:' + (sys.argv[2] if len(sys.argv) > 2 else '8071')
login = sys.argv[3] if len(sys.argv) > 3 else 'admin'
run_id = uuid.uuid4().hex[:8]


class Client:
    def __init__(self):
        self.opener = build_opener(HTTPCookieProcessor(CookieJar()))
        assert self.rpc('/web/session/authenticate', {'db': database, 'login': login, 'password': 'admin'})['uid']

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


def save(index):
    client = Client()
    return client.call('quanly.dotdoan', 'create', [{
        'ngay_bat_dau': '2026-09-10', 'nien_khoa': '2026-2027', 'ma_hoc_phan': f'HP_{run_id}_{index}',
    }])


with ThreadPoolExecutor(max_workers=8) as pool:
    ids = list(pool.map(save, range(8)))
rows = admin.call('quanly.dotdoan', 'read', [ids], fields=['ma_dot'])
codes = [row['ma_dot'] for row in rows]
assert len(set(codes)) == 8 and all(re.fullmatch(r'DOT-\d{4}-\d{4,}', code) for code in codes)
print('PASS HTTP: 8 concurrent saves allocate distinct valid codes, including first allocation of a year')
admin.denied('quanly.dotdoan', 'create', [{'ngay_bat_dau': '2026-09-10', 'ma_hoc_phan': 'HP', 'nien_khoa': '2026-2027', 'ma_dot': 'MANUAL'}], 'không được nhập tay')
admin.denied('quanly.dotdoan', 'write', [[ids[0]], {'ma_dot': 'EDITED'}], 'Không thể thay đổi')
admin.denied('quanly.dotdoan', 'write', [[ids[0]], {'ma_hoc_phan': ''}], 'không được để trống')
copied = admin.call('quanly.dotdoan', 'copy', [[ids[0]], {'ngay_bat_dau': '2026-09-10', 'ma_hoc_phan': 'HP_COPY'}])
copied = copied[0] if isinstance(copied, list) else copied
copy_code = admin.call('quanly.dotdoan', 'read', [[copied]], fields=['ma_dot'])[0]['ma_dot']
assert copy_code not in codes and re.fullmatch(r'DOT-\d{4}-\d{4,}', copy_code)
print('PASS HTTP: manual create/edit rejected with business messages; duplicate receives a new code')
