"""Read-only HTTP smoke check of the actual web client's views for sample roles.

Usage: python3 check_actor_http.py datn_db
Uses sample credentials documented in DANH_SACH_TEST_CASE.md; changes none.
"""
import json
import sys
from http.cookiejar import CookieJar
from urllib.request import HTTPCookieProcessor, Request, build_opener
from lxml import etree
from test_dataset_support import LOGINS

database = sys.argv[1] if len(sys.argv) > 1 else 'datn_db'
port = int(sys.argv[2]) if len(sys.argv) > 2 else 8069
url = f'http://127.0.0.1:{port}'
models = ['quanly.dotdoan', 'quanly.dangky', 'quanly.nganhangdetai', 'quanly.detai',
          'quanly.dotbaocao', 'quanly.baocao', 'quanly.hoidong', 'quanly.phieuchamdiem',
          'quanly.sinhvien', 'quanly.giangvien', 'quanly.hinhanhdetai', 'quanly.thongbao', 'quanly.tinnhan']

for role, login, password in [
    ('BCN', 'admin@ute.udn.vn', 'admin'),
    ('SV', LOGINS['student'], '123456'),
    ('GVHD', LOGINS['teacher'], '123456'),
    ('Council', LOGINS['council'], '123456'),
]:
    opener = build_opener(HTTPCookieProcessor(CookieJar()))

    def rpc(route, params):
        body = json.dumps({'jsonrpc': '2.0', 'method': 'call', 'params': params, 'id': 1}).encode()
        with opener.open(Request(url + route, data=body, headers={'Content-Type': 'application/json'}), timeout=40) as response:
            result = json.load(response)
        assert 'error' not in result, (role, route, result.get('error'))
        return result['result']

    session = rpc('/web/session/authenticate', {'db': database, 'login': login, 'password': password})
    assert session.get('uid'), role
    for model in models:
        result = rpc('/web/dataset/call_kw/' + model + '/get_views', {
            'model': model, 'method': 'get_views', 'args': [],
            'kwargs': {'views': [[False, 'list'], [False, 'form']], 'options': {'toolbar': True}},
        })
        for kind in ('list', 'form'):
            tree = etree.fromstring(result['views'][kind]['arch'])
            assert tree.tag == kind, (role, model, kind)
        if model == 'quanly.dangky' and role == 'BCN':
            assert etree.fromstring(result['views']['list']['arch']).xpath("./button[@name='action_duyet']")
        if model == 'quanly.dangky':
            for kind in ('list', 'form'):
                tree = etree.fromstring(result['views'][kind]['arch'])
                assert bool(tree.xpath(".//button[@name='action_huy_tham_gia']")) == (role == 'BCN')
        if model == 'quanly.dangky' and role == 'SV':
            tree = etree.fromstring(result['views']['list']['arch'])
            assert tree.get('create') in ('0', 'false', 'False')
            assert not tree.xpath("./button[@name='action_giao_de_tai']")
        if model == 'quanly.nganhangdetai':
            tree = etree.fromstring(result['views']['form']['arch'])
            assert bool(tree.xpath(".//div[@name='lua_chon_sinh_vien']")) == (role == 'SV')
            assert bool(tree.xpath(".//button[@name='action_chon_de_tai']")) == (role == 'SV')
            assert bool(tree.xpath(".//button[@name='action_giao_tu_ngan_hang']")) == (role == 'BCN')
            assert bool(tree.xpath(".//field[@name='luot_chon_ids']")) == (role == 'BCN')
        if model == 'quanly.phieuchamdiem':
            assert etree.fromstring(result['views']['list']['arch']).get('create') in ('0', 'false', 'False')
    print('PASS HTTP:', role, 'authenticated; 13 models served list/form views')
