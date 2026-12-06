"""Regression for typing feedback and clicking review buttons in Odoo's web API.

Writes test feedback/outcomes. Run ONLY on a disposable copy:
python3 check_report_review_http.py datn_review_ui_test 8069
"""
from http.cookiejar import CookieJar
import json
import sys
from urllib.request import HTTPCookieProcessor, Request, build_opener
from lxml import etree
from odoo.tools.safe_eval import safe_eval

database = sys.argv[1]
assert database.startswith('datn_review_ui_') and database != 'datn_db'
base_url = 'http://127.0.0.1:' + (sys.argv[2] if len(sys.argv)>2 else '8069')


class Client:
    def __init__(self, login, password='123456'):
        self.opener = build_opener(HTTPCookieProcessor(CookieJar()))
        assert self.rpc('/web/session/authenticate', {'db':database,'login':login,'password':password})['uid']

    def request(self, route, params):
        body = json.dumps({'jsonrpc':'2.0','method':'call','params':params,'id':1}).encode()
        with self.opener.open(Request(base_url+route,data=body,headers={'Content-Type':'application/json'}),timeout=40) as response:
            return json.load(response)

    def rpc(self, route, params):
        response = self.request(route, params)
        assert 'error' not in response, response.get('error')
        return response.get('result')

    def call(self, model, method, args, **kwargs):
        return self.rpc('/web/dataset/call_kw/'+model+'/'+method, {'model':model,'method':method,'args':args,'kwargs':kwargs})


admin = Client('admin@ute.udn.vn','admin')
report = admin.call('quanly.baocao','search_read',[[
    ['phien_ban','>=',2], ['trang_thai','in',['dang_cho','dat','can_sua','khong_dat']],
    ['de_tai_id.trang_thai','=','dang_thuc_hien'],
    ['dot_do_an_id.trang_thai','in',['dang_thuc_hien','dang_bao_ve']],
    ['de_tai_id.giang_vien_huong_dan_id.ma_gv','=','GV003'],
]], fields=['id','de_tai_id','dot_bao_cao_id','file_bao_cao','ten_tep','phien_ban','ngay_nop'],order='id desc',limit=1)[0]
record_id = report['id']
topic = admin.call('quanly.detai','read',[[report['de_tai_id'][0]]],fields=['sinh_vien_id'])[0]
owner = admin.call('quanly.sinhvien','read',[[topic['sinh_vien_id'][0]]],fields=['ma_sv'])[0]['ma_sv']
guide, student = Client('GV003'), Client(owner)
history = admin.call('quanly.baocao','search_read',[[
    ['de_tai_id','=',report['de_tai_id'][0]], ['dot_bao_cao_id','=',report['dot_bao_cao_id'][0]],
    ['trang_thai','!=','nhap'], ['id','!=',record_id],
]],fields=['id','trang_thai','phan_hoi_gvhd','file_bao_cao','phien_ban','ngay_nop'],order='phien_ban desc')
assert history
spec = {name:{} for name in ('id','trang_thai','phan_hoi_gvhd','la_ban_moi_nhat','ui_reviewer','duoc_nop_lai','duoc_thu_hoi','duoc_sua_nhap','ten_tep','phien_ban','ngay_nop')}
spec.update({name:{'fields':{'id':{}}} for name in ('de_tai_id','dot_bao_cao_id','bai_nop_moi_nhat_id')})
view = guide.call('quanly.baocao','get_view',[],view_type='form')
tree = etree.fromstring(view['arch'])
banner = tree.xpath('.//div[contains(string(.),"Bạn đang xem một phiên bản cũ") and contains(@class,"alert-info")]')[0]
field = tree.xpath('.//field[@name="phan_hoi_gvhd"]')[0]
for method,state in (('action_dat','dat'),('action_can_sua','can_sua'),('action_khong_dat','khong_dat')):
    values = guide.call('quanly.baocao','web_read',[[record_id]],specification=spec)[0]
    assert values['la_ban_moi_nhat'] and values['ui_reviewer']
    feedback = 'Nhận xét từ form: ' + state
    for name in ('de_tai_id','dot_bao_cao_id','bai_nop_moi_nhat_id'):
        values[name] = values[name]['id'] if values[name] else False
    values['phan_hoi_gvhd'] = feedback
    change = guide.call('quanly.baocao','onchange',[[record_id],values,['phan_hoi_gvhd'],spec])['value']
    assert change.get('la_ban_moi_nhat',True) and change.get('ui_reviewer',True),change
    saved = guide.call('quanly.baocao','web_save',[[record_id],{'phan_hoi_gvhd':feedback}],specification=spec)[0]
    assert saved['phan_hoi_gvhd']==feedback and saved['la_ban_moi_nhat'] and saved['ui_reviewer']
    action = guide.rpc('/web/dataset/call_button/quanly.baocao/'+method, {
        'model':'quanly.baocao','method':method,'args':[[record_id]],
        'kwargs':{'context':{'active_id':history[0]['id'],'active_model':'quanly.baocao'}},
    })
    assert action['type']=='ir.actions.act_window' and action['target']=='current' and action['res_id']==record_id,action
    current = guide.call('quanly.baocao','web_read',[[action['res_id']]],specification=spec)[0]
    assert current['trang_thai']==state and current['phan_hoi_gvhd']==feedback
    assert current['la_ban_moi_nhat'] and current['ui_reviewer']
    assert safe_eval(banner.get('invisible'),current)
    assert not safe_eval(field.get('readonly'),current)
    mine = student.call('quanly.baocao','web_read',[[record_id]],specification=spec)[0]
    assert mine['trang_thai']==state and mine['phan_hoi_gvhd']==feedback and not mine['ui_reviewer']
    assert all(current[name]==report[name] for name in ('ten_tep','phien_ban','ngay_nop'))
    print('PASS HTTP:',method,'preserves feedback; form stays on report',record_id,'with state',state,'and no false history banner')
assert admin.call('quanly.baocao','read',[[record_id]],fields=['file_bao_cao'])[0]['file_bao_cao']==report['file_bao_cao']
after = admin.call('quanly.baocao','read',[[r['id'] for r in history]],fields=['trang_thai','phan_hoi_gvhd','file_bao_cao','phien_ban','ngay_nop'])
assert after==history
print('PASS HTTP: current upload and previous versions unchanged; student sees exact saved feedback/outcome')
