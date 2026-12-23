"""HTTP checks on a disposable blank DB. Imports commit fixtures: NEVER datn_db."""
import base64
from http.cookiejar import CookieJar
from io import BytesIO
import json
import sys
from urllib.request import HTTPCookieProcessor, Request, build_opener
from lxml import html
import xlsxwriter

database = sys.argv[1]
assert database.startswith('datn_v4_') and database != 'datn_db'
url = 'http://127.0.0.1:' + (sys.argv[2] if len(sys.argv) > 2 else '8071')

class Client:
    def __init__(self, login, password):
        self.opener = build_opener(HTTPCookieProcessor(CookieJar()))
        self.uid = self.rpc('/web/session/authenticate',
            {'db': database, 'login': login, 'password': password})['uid']
        assert self.uid, login

    def response(self, route, params):
        body = json.dumps({'jsonrpc': '2.0', 'method': 'call', 'params': params, 'id': 1}).encode()
        with self.opener.open(Request(url + route, data=body,
                headers={'Content-Type': 'application/json'}), timeout=120) as result:
            return json.load(result)

    def rpc(self, route, params):
        result = self.response(route, params)
        assert not result.get('error'), result.get('error')
        return result.get('result')

    def call(self, model, method, args, **kwargs):
        return self.rpc('/web/dataset/call_kw/' + model + '/' + method,
            {'model': model, 'method': method, 'args': args, 'kwargs': kwargs})

admin = Client(sys.argv[3] if len(sys.argv) > 3 else 'admin', 'admin')
overview = admin.call('quanly.workspace', 'get_overview', [])
assert overview['role'] == 'bcn'
assert not admin.call('quanly.sinhvien', 'search_count', [[]])
assert not admin.call('quanly.dotdoan', 'search_count', [[]])
for model in ('dotdoan', 'sinhvien', 'giangvien', 'nganhangdetai', 'detai',
              'dotbaocao', 'baocao', 'hoidong', 'phieuchamdiem', 'thongbao'):
    views = admin.call('quanly.' + model, 'get_views', [], views=[[False, 'list'], [False, 'form']])
    assert views['views']['form']['arch'] and views['views']['list']['arch']

# Fetch actual login/backend pages and compiled assets without desktop automation.
with admin.opener.open(url + '/odoo', timeout=120) as response:
    assert response.status == 200
    page = html.fromstring(response.read())
assets = set(page.xpath('//script/@src | //link[@rel="stylesheet"]/@href'))
assets = {src for src in assets if src.startswith('/web/assets/')}
assert assets, 'No web assets in backend page'
for asset in assets:
    with admin.opener.open(url + asset, timeout=180) as response:
        content = response.read()
        assert response.status == 200 and content
        if 'javascript' in response.headers.get('Content-Type', ''):
            assert b'quanly_datn' in content or 'web.assets_web' not in asset
print('PASS: admin login/dashboard, ten list/form views, backend HTML and %s compiled asset bundles' % len(assets))

major = admin.call('quanly.chuyennganh', 'search', [[]], limit=1)[0]
class_id = admin.call('quanly.lopsinhhoat', 'create', [{
    'ma_lop': 'HTTP22', 'ten_lop': 'HTTP22', 'nien_khoa': '2022', 'chuyen_nganh_id': major,
}])
if not admin.call('quanly.namhoc', 'search_count', [[['nam_bat_dau','=',2026]]]):
    admin.call('quanly.namhoc', 'create', [{'nam_bat_dau':2026}])
head_id = admin.call('quanly.giangvien', 'create', [{
    'ma_gv': 'HTTPHEAD', 'ho_ten': 'Trưởng bộ môn kiểm thử', 'email': 'head@example.test',
    'mat_khau_ban_dau': 'Test-head-only',
}])
admin.call('quanly.giangvien', 'action_toggle_head', [[head_id]])
head = Client('HTTPHEAD', 'Test-head-only')
batch = head.call('quanly.dotdoan', 'create', [{
    'nien_khoa': '2026 - 2027', 'hoc_ky': '1',
    'ngay_bat_dau': '2026-12-11', 'han_dang_ky': '2030-12-20 15:00:00',
}])
buffer = BytesIO()
book = xlsxwriter.Workbook(buffer, {'in_memory': True})
sheet = book.add_worksheet('Sinh viên')
sheet.write_row(0, 0, ['Mã sinh viên', 'Họ tên', 'Ngày sinh', 'Lớp sinh hoạt', 'Email sinh viên', 'Mã học phần'])
codes = ['0099999900301', '0099999900302']
for row, code in enumerate(codes, 1):
    sheet.write_row(row, 0, [code, 'Sinh Viên Kiểm Tra %s' % row,
        '11/12/2004', 'HTTP22', code + '@sv.ute.udn.vn', '5505141' if row == 1 else '5505323'])
book.close()
file = base64.b64encode(buffer.getvalue()).decode()
action = head.call('quanly.dotdoan', 'action_import_sinh_vien', [[batch]])
assert action['tag'] == 'quanly_datn.import_students' and action['params']['batchId'] == batch
preview = head.call('quanly.dotdoan', 'preview_students', [[batch], file, 'kiemtra.xlsx', ''])
assert preview['counts']['moi'] == 2 and preview['counts']['loi'] == 0, preview
assert not admin.call('quanly.sinhvien', 'search_count', [[]]), 'Preview must not create accounts'
result = head.call('quanly.dotdoan', 'import_students', [[batch], file, 'kiemtra.xlsx', '', preview['digest'], 'Example-123456'])
assert result['created'] == result['added'] == 2
state = head.call('quanly.dotdoan', 'read', [[batch]],
    fields=['ten_dot', 'ngay_bat_dau'])[0]
assert state['ten_dot'] == 'ĐATN HK1 2026 - 2027'
assert state['ngay_bat_dau'] == '2026-12-11'
duplicate = head.call('quanly.dotdoan', 'preview_students', [[batch], file, 'kiemtra.xlsx', ''])
assert duplicate['counts']['bo_qua'] == 2 and duplicate['counts']['moi'] == duplicate['counts']['loi'] == 0
head.call('quanly.dotdoan', 'import_students', [[batch], file, 'kiemtra.xlsx', '', duplicate['digest'], 'Example-123456'])
assert admin.call('quanly.sinhvien', 'search_count', [[]]) == 2
for code in codes:
    student = Client(code, 'Example-123456')
    assert student.call('quanly.workspace', 'get_overview', [])['role'] == 'sinh_vien'
    roster = student.call('quanly.dangky', 'search_read', [[]], fields=['dot_do_an_id', 'sinh_vien_id', 'ma_hoc_phan'])
    assert roster[0]['ma_hoc_phan'] == ('5505141' if code == codes[0] else '5505323')
    assert len(roster) == 1 and roster[0]['dot_do_an_id'][0] == batch
    own = student.call('quanly.sinhvien', 'search_read', [[]], fields=['ma_sv', 'lop_sinh_hoat_id'])
    assert len(own) == 1 and own[0]['ma_sv'] == code and own[0]['lop_sinh_hoat_id'][0] == class_id
    denied = student.response('/web/dataset/call_kw/quanly.dotdoan/create',
        {'model': 'quanly.dotdoan', 'method': 'create', 'args': [{'nien_khoa': '2027 - 2028'}], 'kwargs': {}})
    assert denied.get('error'), 'Student must not create batches'
print('PASS: five-column import, metadata, duplicate import, two new student logins, own-batch access and role isolation')

teacher = admin.call('quanly.giangvien', 'create', [{
    'ma_gv': 'HTTPGV01', 'chuyen_nganh_id': major, 'ho_ten': 'Giảng viên kiểm thử', 'email': 'teacher@example.test',
    'mat_khau_ban_dau': 'Test-login-only-7381',
}])
assert not admin.call('quanly.giangvien', 'read', [[teacher]], fields=['mat_khau_ban_dau'])[0]['mat_khau_ban_dau']
lecturer = Client('HTTPGV01', 'Test-login-only-7381')
assert head.call('quanly.dotdoan', 'add_guides', [[batch], [teacher]])['added'] == 1
assert lecturer.call('quanly.workspace', 'get_overview', [])['role'] == 'giang_vien'
topic = lecturer.call('quanly.nganhangdetai', 'create', [{
    'dot_do_an_id': batch, 'ten_de_tai': 'Đề tài kiểm thử HTTP', 'mo_ta': 'Kiểm thử đăng ký',
}])
head.call('quanly.nganhangdetai', 'action_duyet', [[topic]])
head.call('quanly.dotdoan', 'action_mo_dang_ky', [[batch]])
student.call('quanly.nganhangdetai', 'action_chon_de_tai', [[topic]])
item = student.call('quanly.dangky', 'search_read', [[]], fields=['trang_thai_giao_de_tai', 'gvhd_id'])[0]
assert item['trang_thai_giao_de_tai'] == 'da_giao' and item['gvhd_id'][0] == teacher
print('PASS: lecturer login, assignment, approved bank topic and immediate student enrollment over HTTP')
