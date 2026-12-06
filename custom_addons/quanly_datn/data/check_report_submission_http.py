"""Real web_save regression against the copied TEST_DEMO_01; never main DB."""
import base64
import json
import sys
from http.cookiejar import CookieJar
from urllib.request import HTTPCookieProcessor, Request, build_opener

database = sys.argv[1]
assert database.startswith('datn_step6_') and database != 'datn_db'
url = 'http://127.0.0.1:' + (sys.argv[2] if len(sys.argv)>2 else '8071')


class Client:
    def __init__(self, login, password='123456'):
        self.opener = build_opener(HTTPCookieProcessor(CookieJar()))
        result = self.rpc('/web/session/authenticate', {'db':database,'login':login,'password':password})
        assert result.get('uid'), login
        self.uid = result['uid']

    def raw(self, route, params):
        data=json.dumps({'jsonrpc':'2.0','method':'call','params':params,'id':1}).encode()
        with self.opener.open(Request(url+route,data=data,headers={'Content-Type':'application/json'}),timeout=40) as response:
            return json.load(response)

    def rpc(self, route, params):
        result=self.raw(route,params)
        assert 'error' not in result,result.get('error')
        return result.get('result')

    def call(self, model, method, args, **kwargs):
        return self.rpc('/web/dataset/call_kw/'+model+'/'+method, {'model':model,'method':method,'args':args,'kwargs':kwargs})

    def denied(self, model, method, args):
        result=self.raw('/web/dataset/call_kw/'+model+'/'+method, {'model':model,'method':method,'args':args,'kwargs':{}})
        assert result.get('error'), (model,method)


admin=Client('admin@ute.udn.vn','admin')
guide=Client('GV004')
students=[Client('23115053100019'),Client('23115053100020')]
batch=admin.call('quanly.dotdoan','search_read',[[['ten_dot','=','TEST_DEMO_01']]],fields=['trang_thai'])[0]
assert batch['trang_thai']=='dang_thuc_hien'
payload=admin.call('quanly.baocao','search_read',[[]],fields=['file_bao_cao'],limit=1)[0]['file_bao_cao']
assert base64.b64decode(payload).startswith(b'%PDF-')
admin.denied('quanly.dotdoan','action_bat_dau_bao_ve',[[batch['id']]])
for position,student in enumerate(students):
    row=student.call('quanly.dangky','search_read',[[['dot_do_an_id','=',batch['id']]]],fields=['id'])[0]
    action=student.call('quanly.dangky','action_open_report_periods',[[row['id']]])
    periods=student.call('quanly.dotbaocao','search_read',[action['domain']],fields=['ten_dot_bao_cao','duoc_nop_bao_cao','trang_thai_bai_nop','bai_nop_moi_nhat_id'])
    assert len(periods)==1 and periods[0]['duoc_nop_bao_cao'] and periods[0]['trang_thai_bai_nop']=='chua_nop'
    period=periods[0]
    notice=student.call('quanly.thongbao','search_read',[[['dot_bao_cao_id','=',period['id']]]],fields=['nguoi_gui_id','noi_dung'])[0]
    assert notice['nguoi_gui_id'][0]==admin.uid and 'Nộp báo cáo' in notice['noi_dung']
    upload=student.call('quanly.dotbaocao','action_nop_bao_cao',[[period['id']]])
    defaults=student.call('quanly.baocao','default_get',[['de_tai_id','dot_bao_cao_id']],context=upload['context'])
    saved=student.call('quanly.baocao','web_save',[[],dict(defaults,ten_tep='Bai_nop_TEST.pdf',file_bao_cao=payload)],specification={'id':{},'trang_thai':{},'url_tep':{}})[0]
    assert saved['trang_thai']=='nhap'
    student.call('quanly.baocao','action_nop_bao_cao',[[saved['id']]])
    with student.opener.open(url+saved['url_tep'],timeout=40) as response:
        assert response.read()==base64.b64decode(payload)
    mine=student.call('quanly.dotbaocao','read',[[period['id']]],fields=['trang_thai_bai_nop','bai_nop_moi_nhat_id'])[0]
    assert mine['trang_thai_bai_nop']=='dang_cho' and mine['bai_nop_moi_nhat_id'][0]==saved['id']
    guide.call('quanly.baocao','action_dat',[[saved['id']]])
    student.call('quanly.detai','action_gui_xac_nhan_bao_ve',[[defaults['de_tai_id']]])
    admin.denied('quanly.dotdoan','action_bat_dau_bao_ve',[[batch['id']]])
    guide.call('quanly.detai','action_xac_nhan_bao_ve',[[defaults['de_tai_id']]])
    guide.call('quanly.detai','write',[[defaults['de_tai_id']],{'diem_gvhd':8-position}])
    print('PASS HTTP: student',position+1,'sees notice and own deadline, uploads via prefilled web_save, downloads PDF and receives GVHD approval')
outsider=Client('23115053100015')
assert not outsider.call('quanly.dotbaocao','search_read',[[['dot_do_an_id','=',batch['id']]]],fields=['id'])
outsider.denied('quanly.dotbaocao','action_nop_bao_cao',[[period['id']]])
admin.call('quanly.dotdoan','action_bat_dau_bao_ve',[[batch['id']]])
print('PASS HTTP: unrelated student cannot read/submit; defense opens only after both supervisors decisions')
