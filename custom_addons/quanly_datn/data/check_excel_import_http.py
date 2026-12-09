"""Real upload/preview/import/login regression. Committed fixtures: copy ONLY."""
import base64
from io import BytesIO
import json
import sys
from http.cookiejar import CookieJar
from urllib.request import HTTPCookieProcessor, Request, build_opener
import xlsxwriter
from openpyxl import load_workbook
from lxml import etree

database=sys.argv[1]
assert database.startswith('datn_excel_import_') and database!='datn_db'
url='http://127.0.0.1:'+(sys.argv[2] if len(sys.argv)>2 else '8069')


class Client:
    def __init__(self, login, password='123456'):
        self.opener=build_opener(HTTPCookieProcessor(CookieJar()))
        self.uid=self.rpc('/web/session/authenticate',{'db':database,'login':login,'password':password})['uid']
        assert self.uid,login

    def request(self,route,params):
        body=json.dumps({'jsonrpc':'2.0','method':'call','params':params,'id':1}).encode()
        with self.opener.open(Request(url+route,data=body,headers={'Content-Type':'application/json'}),timeout=120) as response:
            return json.load(response)

    def rpc(self,route,params):
        result=self.request(route,params)
        assert 'error' not in result,result.get('error')
        return result.get('result')

    def call(self,model,method,positional,**kwargs):
        return self.rpc('/web/dataset/call_kw/'+model+'/'+method,{'model':model,'method':method,'args':positional,'kwargs':kwargs})

    def button(self,model,method,record_id,context=None):
        return self.rpc('/web/dataset/call_button/'+model+'/'+method,{'model':model,'method':method,'args':[[record_id]],'kwargs':{'context':context or {}}})

    def denied(self,model,method,positional,**kwargs):
        response=self.request('/web/dataset/call_kw/'+model+'/'+method,{'model':model,'method':method,'args':positional,'kwargs':kwargs})
        assert response.get('error') and response['error']['data']['name'].startswith('odoo.exceptions.'),response


admin=Client('admin@ute.udn.vn','admin')
old=admin.call('quanly.sinhvien','search_read',[[['ma_sv','=','23115053100020']]],fields=['ho_ten','email','lop_sinh_hoat_id'])[0]
old_class=admin.call('quanly.lopsinhhoat','read',[[old['lop_sinh_hoat_id'][0]]],fields=['ma_lop'])[0]['ma_lop']
old_user=Client('23115053100020')
batch=admin.call('quanly.dotdoan','create',[{'ten_dot':'HTTP Excel roster','nien_khoa':'2026 - 2027'}])
action=admin.button('quanly.dotdoan','action_import_sinh_vien',batch)
assert action['res_model']=='quanly.import.sinhvien' and action['target']=='new'
view=admin.call(action['res_model'],'get_view',[],view_type='form')
arch=etree.fromstring(view['arch'])
href=arch.xpath('.//a[@download]/@href')[0]
with admin.opener.open(url+href,timeout=40) as response:
    assert response.status==200
    template=load_workbook(BytesIO(response.read()),read_only=True)
    assert [template.active.cell(7,c).value for c in range(2,6)]==['MSSV','Họ tên','Email','Lớp sinh hoạt']
    template.close()
print('PASS HTTP: Excel template downloads directly before any required upload is filled')

buffer=BytesIO()
book=xlsxwriter.Workbook(buffer,{'in_memory':True,'strings_to_urls':False,'strings_to_numbers':False})
sheet=book.add_worksheet('Danh sach')
sheet.write_row(0,0,['MSSV','Họ tên','Email','Lớp sinh hoạt'])
rows=[['0099887700001','Nguyễn Nhập Excel','excel.http.1@example.test','23KTPM'],
      ['0099887700002','Trần Bảng Tính','excel.http.2@example.test','23KHMT'],
      ['23115053100020',old['ho_ten'],old['email'],old_class]]
for i,row in enumerate(rows,1):
    sheet.write_row(i,0,row)
book.close()
payload=base64.b64encode(buffer.getvalue()).decode()
model=action['res_model']
defaults=admin.call(model,'default_get',[['dot_do_an_id','mat_khau_ban_dau']],context=action['context'])
values=dict(defaults,ten_file='Danh_sach_truong.xlsx',file_excel=payload,mat_khau_ban_dau='ExcelHttp123')
wizard=admin.call(model,'web_save',[[],values],specification={'id':{}})[0]['id']
admin.button(model,'action_kiem_tra',wizard,{'bin_size':True})
spec={name:{} for name in ('trang_thai','so_dong','so_moi','so_co_san','so_bo_qua','so_loi','ket_qua')}
preview=admin.call(model,'web_read',[[wizard]],specification=spec)[0]
assert preview['trang_thai']=='preview' and preview['so_moi']==2 and preview['so_co_san']==1 and preview['so_loi']==0,preview
assert not admin.call('quanly.sinhvien','search_count',[[['ma_sv','in',[row[0] for row in rows[:2]]]]])
admin.button(model,'action_import',wizard,{'bin_size':True})
done=admin.call(model,'web_read',[[wizard]],specification=spec)[0]
assert done['trang_thai']=='done'
assert len(admin.call('quanly.dangky','search_read',[[['dot_do_an_id','=',batch]]],fields=['id']))==3
for row in rows[:2]:
    actor=Client(row[0],'ExcelHttp123')
    overview=actor.call('quanly.workspace','get_overview',[])
    assert overview['role']=='sinh_vien' and any(b['id']==batch for b in overview['batches'])
    profile=actor.call('quanly.sinhvien','search_read',[[]],fields=['ma_sv','email','chuyen_nganh_id'])[0]
    assert profile['ma_sv']==row[0] and profile['email']==row[2] and profile['chuyen_nganh_id']
assert Client('23115053100020').uid==old_user.uid
print('PASS HTTP: web_save/preview/import create real usable MSSV accounts; correct student role, own batch and major; existing account/password reused')

before=[admin.call(m,'search_count',[[]]) for m in ('quanly.sinhvien','res.users','quanly.dangky')]
admin.button(model,'action_import',wizard)
again=admin.call(model,'web_save',[[],values],specification={'id':{}})[0]['id']
admin.button(model,'action_kiem_tra',again)
assert admin.call(model,'read',[[again]],fields=['so_bo_qua'])[0]['so_bo_qua']==3
admin.button(model,'action_import',again)
assert before==[admin.call(m,'search_count',[[]]) for m in ('quanly.sinhvien','res.users','quanly.dangky')]
for actor in (old_user,Client('GV003')):
    actor.denied('quanly.dotdoan','action_import_sinh_vien',[[batch]])
    actor.denied(model,'default_get',[['mat_khau_ban_dau']])
    actor.denied(model,'web_save',[[],values],specification={'id':{}})
print('PASS HTTP: repeated clicks and repeated files do not duplicate users/enrollments; student/GV cannot import or read initial-password defaults')
