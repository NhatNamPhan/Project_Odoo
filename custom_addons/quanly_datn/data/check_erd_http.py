"""HTTP regression with committed fixtures. ONLY use a disposable database copy.

Usage: python3 check_erd_http.py datn_erd_alignment_test 8071
"""
import base64
import json
import re
import sys
import uuid
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener
from test_dataset_support import LOGINS

database = sys.argv[1]
assert database.startswith(('datn_erd_', 'datn_auto_codes_', 'datn_dataset_', 'datn_workspace_')) and database != 'datn_db'
base_url = 'http://127.0.0.1:' + (sys.argv[2] if len(sys.argv) > 2 else '8071')
run_id = uuid.uuid4().hex[:8].upper()
prefix = 'RPC_ERD_' + run_id


class Client:
    def __init__(self, login, password):
        self.opener = build_opener(HTTPCookieProcessor(CookieJar()))
        session = self.rpc('/web/session/authenticate', {'db': database, 'login': login, 'password': password})
        assert session['uid']

    def raw_rpc(self, route, params):
        body = json.dumps({'jsonrpc': '2.0', 'method': 'call', 'params': params, 'id': 1}).encode()
        with self.opener.open(Request(base_url + route, data=body, headers={'Content-Type': 'application/json'}), timeout=40) as response:
            return json.load(response)

    def rpc(self, route, params):
        data = self.raw_rpc(route, params)
        assert 'error' not in data, data.get('error')
        return data.get('result')

    def call(self, model, method, args, **kwargs):
        return self.rpc('/web/dataset/call_kw/' + model + '/' + method, {
            'model': model, 'method': method, 'args': args, 'kwargs': kwargs,
        })

    def denied(self, model, method, args, text, **kwargs):
        result = self.raw_rpc('/web/dataset/call_kw/' + model + '/' + method, {
            'model': model, 'method': method, 'args': args, 'kwargs': kwargs,
        })
        assert result.get('error') and text in result['error']['data']['message'], result

    def download(self, path):
        with self.opener.open(base_url + path, timeout=40) as response:
            assert response.status == 200 and response.headers.get_content_type() != 'text/html'
            return response.read()

    def denied_download(self, path):
        try:
            self.download(path)
        except HTTPError as error:
            assert error.code in (403, 404), error.code
            return
        raise AssertionError('Other students must not download this report')


admin = Client('admin@ute.udn.vn', 'admin')
teacher = Client(LOGINS['teacher'], '123456')
old_student = Client(LOGINS['student'], '123456')
lecturer = admin.call('quanly.giangvien', 'search_read', [[['ma_gv', '=', LOGINS['teacher']]]], fields=['user_id', 'chuyen_nganh_id'])[0]
classroom = admin.call('quanly.lopsinhhoat', 'search_read', [[['chuyen_nganh_id', '=', lecturer['chuyen_nganh_id'][0]]]], fields=['id'], limit=1)[0]
profiles = []
for suffix in ('A', 'B'):
    profiles.append(admin.call('quanly.sinhvien', 'create', [{
        'ma_sv': prefix + suffix, 'ho_ten': 'HTTP ERD ' + suffix,
        'email': 'rpc.erd.' + run_id.lower() + suffix.lower() + '@example.test', 'lop_sinh_hoat_id': classroom['id'],
    }]))
a, b = Client(prefix + 'A', '123456'), Client(prefix + 'B', '123456')
admin.denied('res.users', 'write', [[lecturer['user_id'][0]], {'email': ' RPC.ERD.' + run_id + 'A@EXAMPLE.TEST '}], 'Email đã được sử dụng')
print('PASS HTTP: admin creates accounts without manual account selection; code/password login; duplicate email gives business error')

batch = admin.call('quanly.dotdoan', 'create', [{
    'ten_dot': 'HTTP ERD workflow', 'nien_khoa': '2026',
}])
rows = [admin.call('quanly.dangky', 'create', [{'dot_do_an_id': batch, 'sinh_vien_id': profile}]) for profile in profiles]
proposal = teacher.call('quanly.nganhangdetai', 'create', [{'dot_do_an_id': batch, 'ten_de_tai': 'HTTP lecturer proposal'}])
admin.call('quanly.nganhangdetai', 'action_duyet', [[proposal]])
admin.call('quanly.dotdoan', 'action_mo_dang_ky', [[batch]])
a.call('quanly.nganhangdetai', 'action_chon_de_tai', [[proposal]])
personal = b.call('quanly.nganhangdetai', 'create', [{'dot_do_an_id': batch, 'ten_de_tai': 'HTTP student proposal'}])
state = admin.call('quanly.nganhangdetai', 'read', [[personal]], fields=['trang_thai'])[0]['trang_thai']
assert state == 'cho_duyet'
admin.call('quanly.nganhangdetai', 'action_duyet', [[personal]])
topics = []
for index, row in enumerate(rows):
    action = admin.call('quanly.dangky', 'action_giao_de_tai', [[row]])
    values = {}
    if index:
        wrong = admin.call('quanly.giangvien', 'search_read', [[['ma_gv', '=', LOGINS['outsider']]]], fields=['id'])[0]
        admin.denied('quanly.detai', 'create', [dict(values, giang_vien_huong_dan_id=wrong['id'])], 'cùng chuyên ngành', context=action['context'])
        values['giang_vien_huong_dan_id'] = lecturer['id']
    admin.denied('quanly.detai', 'create', [dict(values, ma_de_tai='MANUAL')], 'tự sinh khi lưu', context=action['context'])
    topics.append(admin.call('quanly.detai', 'create', [values], context=action['context']))
assigned = admin.call('quanly.detai', 'read', [topics], fields=['ma_de_tai', 'ngan_hang_de_tai_id', 'giang_vien_huong_dan_id'])
assert all(t['ngan_hang_de_tai_id'] and t['giang_vien_huong_dan_id'][0] == lecturer['id'] for t in assigned)
assert all(re.fullmatch(r'DT-\d{4}-\d{4,}', t['ma_de_tai']) for t in assigned)
assert len({t['ma_de_tai'] for t in assigned}) == 2
print('PASS HTTP: lecturer proposal and student proposal both reach correct official sources and supervisors')

period = admin.call('quanly.dotbaocao', 'create', [{'dot_do_an_id': batch, 'ten_dot_bao_cao': 'HTTP period', 'han_nop': '2026-12-10'}])
admin.call('quanly.dotdoan', 'action_bat_dau_thuc_hien', [[batch]])
payload = b'ERD download permission test'
report = a.call('quanly.baocao', 'create', [{
    'de_tai_id': topics[0], 'dot_bao_cao_id': period, 'ten_tep': 'erd.txt',
    'file_bao_cao': base64.b64encode(payload).decode(),
}])
url = a.call('quanly.baocao', 'read', [[report]], fields=['url_tep'])[0]['url_tep']
teacher.denied_download(url)
b.denied_download(url)
a.call('quanly.baocao', 'action_nop_bao_cao', [[report]])
assert a.download(url) == payload and teacher.download(url) == payload and admin.download(url) == payload
b.denied_download(url)
old_student.denied_download(url)
print('PASS HTTP: calculated report URL downloads exact bytes; unrelated students denied')

# Existing report URLs and files remain usable after the migration.
old_report = old_student.call('quanly.baocao', 'search_read', [[]], fields=['url_tep'], limit=1)[0]
assert old_student.download(old_report['url_tep'])
print('PASS HTTP: migrated historical report file remains downloadable')
