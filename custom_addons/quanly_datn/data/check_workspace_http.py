"""Real HTTP upload/review/notification and asset checks on a disposable copy.

Creates committed test fixtures: never run on the application database.
Usage: python3 check_workspace_http.py datn_workspace_test 8069
"""
import base64
from datetime import datetime, timedelta, timezone
from http.cookiejar import CookieJar
import json
import sys
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener
from lxml import html

database = sys.argv[1]
assert database.startswith('datn_workspace_') and database != 'datn_db'
base_url = 'http://127.0.0.1:' + (sys.argv[2] if len(sys.argv) > 2 else '8069')


class Client:
    def __init__(self, login, password='123456'):
        self.opener = build_opener(HTTPCookieProcessor(CookieJar()))
        session = self.rpc('/web/session/authenticate', {'db': database, 'login': login, 'password': password})
        assert session.get('uid'), login
        self.uid = session['uid']

    def raw(self, model, method, args, **kwargs):
        return self.request('/web/dataset/call_kw/' + model + '/' + method,
                            {'model': model, 'method': method, 'args': args, 'kwargs': kwargs})

    def request(self, route, params):
        body = json.dumps({'jsonrpc': '2.0', 'method': 'call', 'params': params, 'id': 1}).encode()
        with self.opener.open(Request(base_url + route, data=body, headers={'Content-Type': 'application/json'}), timeout=90) as response:
            return json.load(response)

    def rpc(self, route, params):
        response = self.request(route, params)
        assert 'error' not in response, response.get('error')
        return response.get('result')

    def call(self, model, method, args, **kwargs):
        response = self.raw(model, method, args, **kwargs)
        assert 'error' not in response, response.get('error')
        return response.get('result')

    def denied(self, model, method, args, **kwargs):
        response = self.raw(model, method, args, **kwargs)
        assert response.get('error'), (model, method)
        assert response['error']['data']['name'] in ('odoo.exceptions.AccessError', 'odoo.exceptions.UserError', 'odoo.exceptions.ValidationError'), response

    def read(self, model, record_id, *fields):
        return self.call(model, 'read', [[record_id]], fields=list(fields))[0]

    def download(self, path):
        with self.opener.open(base_url + path, timeout=90) as response:
            assert response.status == 200
            return response.read()

    def denied_download(self, path):
        try:
            content = self.download(path)
        except HTTPError as error:
            assert error.code in (403, 404), error.code
            return
        raise AssertionError('Forbidden report download returned %s bytes' % len(content))


admin, guide = Client('admin@ute.udn.vn', 'admin'), Client('GV003')
student, peer = Client('23115053100019'), Client('23115053100020')
students = [student, peer]
profiles = [admin.call('quanly.sinhvien', 'search_read', [[['user_id', '=', actor.uid]]], fields=['id'])[0]['id'] for actor in students]
batch = admin.call('quanly.dotdoan', 'create', [{'ten_dot': 'HTTP workspace regression', 'nien_khoa': '2026 - 2027'}])
rows = [admin.call('quanly.dangky', 'create', [{'dot_do_an_id': batch, 'sinh_vien_id': profile}]) for profile in profiles]
admin.call('quanly.dotdoan', 'action_mo_dang_ky', [[batch]])
topics = []
for index, (actor, row) in enumerate(zip(students, rows)):
    proposal = guide.call('quanly.nganhangdetai', 'create', [{'dot_do_an_id': batch, 'ten_de_tai': 'HTTP workspace %s' % index}])
    admin.call('quanly.nganhangdetai', 'action_duyet', [[proposal]])
    actor.call('quanly.nganhangdetai', 'action_chon_de_tai', [[proposal]])
    action = admin.call('quanly.dangky', 'action_giao_de_tai', [[row]])
    topics.append(admin.call('quanly.detai', 'create', [{}], context=action['context']))
due = (datetime.now(timezone.utc) + timedelta(days=2)).strftime('%Y-%m-%d %H:%M:%S')
period = admin.call('quanly.dotbaocao', 'create', [{'dot_do_an_id': batch, 'ten_dot_bao_cao': 'HTTP workspace report', 'han_nop': due[:10], 'han_nop_luc': due}])
admin.call('quanly.dotdoan', 'action_bat_dau_thuc_hien', [[batch]])
payload = admin.call('quanly.baocao', 'search_read', [[['trang_thai', '!=', 'nhap']]], fields=['file_bao_cao'], limit=1)[0]['file_bao_cao']
expected = base64.b64decode(payload)

action = student.call('quanly.dotbaocao', 'action_nop_bao_cao', [[period]])
defaults = student.call('quanly.baocao', 'default_get', [['de_tai_id', 'dot_bao_cao_id']], context=action['context'])
assert defaults == {'de_tai_id': topics[0], 'dot_bao_cao_id': period}
saved = student.call('quanly.baocao', 'web_save', [[], dict(defaults, ten_tep='Draft.pdf', file_bao_cao=payload)],
                     specification={'id': {}, 'trang_thai': {}, 'phien_ban': {}, 'ngay_nop': {}, 'url_tep': {}})[0]
first = saved['id']
assert saved['trang_thai'] == 'nhap' and saved['phien_ban'] == 0 and not saved['ngay_nop']
student.call('quanly.baocao', 'web_save', [[first], {'ten_tep': 'Ready.pdf'}], specification={'id': {}})
student.call('quanly.baocao', 'action_luu_nhap', [[first]])
assert student.download(saved['url_tep']) == expected
guide.denied('quanly.baocao', 'read', [[first]], fields=['file_bao_cao'])
guide.denied_download(saved['url_tep'])
peer.denied_download(saved['url_tep'])
assert not guide.call('quanly.thongbao', 'search_count', [[['bao_cao_id', '=', first]]])
print('PASS HTTP: web_save creates editable private draft, no submission date/version or premature notification; guide/peer cannot download')

student.call('quanly.baocao', 'action_nop_bao_cao', [[first]])
submitted = student.read('quanly.baocao', first, 'trang_thai', 'phien_ban', 'ngay_nop', 'duoc_thu_hoi')
assert submitted['trang_thai'] == 'dang_cho' and submitted['phien_ban'] == 1 and submitted['ngay_nop'] and submitted['duoc_thu_hoi']
assert guide.download(saved['url_tep']) == expected
notice = guide.call('quanly.thongbao', 'search_read', [[['bao_cao_id', '=', first]]], fields=['nguoi_gui_id', 'nguoi_nhan_ids'])[0]
assert notice['nguoi_gui_id'][0] == student.uid
assert not peer.call('quanly.thongbao', 'search_count', [[['bao_cao_id', '=', first]]])
student.denied('quanly.baocao', 'write', [[first], {'file_bao_cao': payload}])
student.denied('quanly.baocao', 'create', [dict(defaults, ten_tep='Unexpected.pdf')])
withdraw = student.call('quanly.baocao', 'action_thu_hoi', [[first]])
second = withdraw['res_id']
assert student.read('quanly.baocao', first, 'trang_thai')['trang_thai'] == 'da_thu_hoi'
assert student.read('quanly.baocao', second, 'trang_thai', 'ban_truoc_id')['ban_truoc_id'][0] == first
student.call('quanly.baocao', 'action_nop_bao_cao', [[second]])
assert student.read('quanly.baocao', second, 'phien_ban')['phien_ban'] == 2
guide.call('quanly.baocao', 'action_nhan_xet', [[second]])
student.denied('quanly.baocao', 'action_thu_hoi', [[second]])
guide.call('quanly.baocao', 'web_save', [[second], {'phan_hoi_gvhd': 'Bổ sung minh chứng kiểm thử.'}], specification={'id': {}})
guide.call('quanly.baocao', 'action_can_sua', [[second]])
feedback = student.call('quanly.thongbao', 'search_read', [[['bao_cao_id', '=', second], ['nguoi_gui_id', '=', guide.uid]]], fields=['id'])
assert len(feedback) == 1
opened = student.call('quanly.thongbao', 'action_mo_lien_quan', [[feedback[0]['id']]])
assert opened['res_id'] == second
assert not peer.call('quanly.thongbao', 'search_count', [[['bao_cao_id', '=', second]]])
print('PASS HTTP: submit/withdraw/resubmit preserve history; review blocks withdrawal; feedback targets the owning student and opens exact report')

revision = student.call('quanly.baocao', 'action_nop_lai', [[second]])
third = student.call('quanly.baocao', 'web_save', [[], {'ten_tep': 'Revised.pdf', 'file_bao_cao': payload}], context=revision['context'], specification={'id': {}})[0]['id']
student.call('quanly.baocao', 'action_nop_bao_cao', [[third]])
guide.call('quanly.baocao', 'action_dat', [[third]])
assert student.read('quanly.baocao', third, 'phien_ban', 'trang_thai')['phien_ban'] == 3
assert student.read('quanly.baocao', second, 'phan_hoi_gvhd')['phan_hoi_gvhd'] == 'Bổ sung minh chứng kiểm thử.'
guide.denied('quanly.baocao', 'action_nhan_xet', [[second]])
for actor, role in ((student, 'sinh_vien'), (guide, 'giang_vien'), (admin, 'bcn')):
    overview = actor.call('quanly.workspace', 'get_overview', [])
    assert overview['role'] == role and len(overview['cards']) == 4
    assert any(item['id'] == batch for item in overview['batches'])
    if actor == student:
        assert not any('00020' in task['title'] for task in overview['tasks'])
        assert any(task['key'] == 'eligibility_%s' % topics[0] for task in overview['tasks'])
print('PASS HTTP: revision receives next version, accepted report advances student task, all three workspaces respect actor data')

page = html.fromstring(admin.download('/odoo'))
asset_paths = page.xpath('//script[@src]/@src | //link[@rel="stylesheet"]/@href')
assert asset_paths
found_workspace = False
for path in asset_paths:
    if not path.startswith('/web/assets/'):
        continue
    content = admin.download(path)
    assert content and b'Error: Invalid CSS' not in content and b'Error: Undefined variable' not in content
    found_workspace = found_workspace or b'quanly_datn.workspace' in content
assert found_workspace, 'Workspace code/template missing from compiled backend bundle'
print('PASS HTTP: backend JavaScript, Owl template and SCSS assets compile and load successfully')
