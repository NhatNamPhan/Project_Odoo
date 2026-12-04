"""Read-only checks of the comprehensive fixture over real HTTP sessions.

Usage: python3 check_test_dataset_http.py datn_db 8069
Run before manual testing changes the prepared fixture states.
"""
import json
import sys
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener

database = sys.argv[1] if len(sys.argv)>1 else 'datn_db'
url = 'http://127.0.0.1:'+(sys.argv[2] if len(sys.argv)>2 else '8069')


class Client:
    def __init__(self,login,password='123456',inactive=False):
        self.opener=build_opener(HTTPCookieProcessor(CookieJar()))
        result=self.raw('/web/session/authenticate',{'db':database,'login':login,'password':password})
        if inactive:
            assert result.get('error') or not result.get('result',{}).get('uid')
        else:
            assert 'error' not in result and result['result'].get('uid'),login
            self.uid=result['result']['uid']

    def raw(self,route,params):
        payload=json.dumps({'jsonrpc':'2.0','method':'call','params':params,'id':1}).encode()
        with self.opener.open(Request(url+route,data=payload,headers={'Content-Type':'application/json'}),timeout=40) as response:
            return json.load(response)

    def call(self,model,method,args,**kwargs):
        result=self.raw('/web/dataset/call_kw/'+model+'/'+method,{'model':model,'method':method,'args':args,'kwargs':kwargs})
        assert 'error' not in result,result.get('error')
        return result['result']

    def search(self,model,domain,fields):
        return self.call(model,'search_read',[domain],fields=fields)

    def download(self,path):
        with self.opener.open(url+path,timeout=40) as response:
            assert response.status==200 and response.headers.get_content_type()!='text/html'
            return response.read()

    def denied_download(self,path):
        try:
            self.download(path)
        except HTTPError as error:
            assert error.code in (403,404)
            return
        raise AssertionError('Unrelated student downloaded a protected file')


admin=Client('admin@ute.udn.vn','admin')
batch_rows=admin.search('quanly.dotdoan',[('ten_dot','ilike','ĐATN HK')],['ten_dot','trang_thai'])
assert len(batch_rows)==5 and {b['trang_thai'] for b in batch_rows}=={'ket_thuc','dang_bao_ve','dang_thuc_hien','dang_dang_ky','chuan_bi'}
progress=Client('23115053100009')
retake=Client('22115053100013')
newcomer=Client('23115053100020')
assert len(progress.search('quanly.dotdoan',[],['ten_dot']))==1
assert len(retake.search('quanly.dotdoan',[],['ten_dot']))==2
assert not newcomer.search('quanly.dotdoan',[],['ten_dot'])
assert not newcomer.search('quanly.detai',[],['ten_de_tai'])
Client('23115053100022',inactive=True)
for login in ('GV001','GV003','GV005','GV009','23115053200009','23115053300009'):
    Client(login)
print('PASS DATASET HTTP: Admin and actors authenticate by code; inactive account denied; student batch visibility follows enrollment')

for suffix,expected in [(14,'cho_giao'),(15,'cho_duyet_de_xuat'),(16,'cho_giao'),(17,'can_chon_lai'),(18,'da_giao')]:
    actor=Client('231150531000'+str(suffix))
    rows=actor.search('quanly.dangky',[],['trang_thai_giao_de_tai'])
    assert len(rows)==1 and rows[0]['trang_thai_giao_de_tai']==expected,(suffix,rows)
print('PASS DATASET HTTP: selected, pending personal proposal, approved, rejected and assigned cases match student screens')

reports=progress.search('quanly.baocao',[],['url_tep','nop_tre','phien_ban'])
assert len(reports)==3 and any(r['nop_tre'] and r['phien_ban']==2 for r in reports)
payload=progress.download(reports[0]['url_tep'])
assert payload.startswith(b'%PDF-')
assert Client('GV003').download(reports[0]['url_tep'])==payload
newcomer.denied_download(reports[0]['url_tep'])
print('PASS DATASET HTTP: real PDF downloads for student/GVHD; unrelated student denied; late revision visible')

topic_fields=['trang_thai','diem_tong_ket','xep_loai','da_khoa_diem','diem_gvhd_da_nhap']
for login in ('23115053200006','23115053200007'):
    topic=Client(login).search('quanly.detai',[],topic_fields)[0]
    assert topic['trang_thai']=='cho_bao_ve' and not topic['da_khoa_diem']
    assert topic['diem_tong_ket']==0 and topic['xep_loai']=='chua_du_diem'
done=Client('23115053100005').search('quanly.detai',[],topic_fields)[0]
assert done['trang_thai']=='da_bao_ve' and done['diem_tong_ket']==9.39 and done['da_khoa_diem']
archived=Client('23115053100006')
topic=archived.search('quanly.detai',[],['link_github','trang_thai'])[0]
assert topic['trang_thai']=='da_luu_chieu' and archived.download(topic['link_github']).startswith(b'PK')
picture=archived.search('quanly.hinhanhdetai',[],['id'])[0]
assert archived.download('/web/image?model=quanly.hinhanhdetai&id='+str(picture['id'])+'&field=hinh_anh').startswith(b'\x89PNG')
notices=progress.search('quanly.thongbao',[],['nguoi_gui_id'])
assert notices and all(n['nguoi_gui_id'][0]==admin.uid for n in notices)
print('PASS DATASET HTTP: incomplete grades stay pending; full grades finish/lock; archive ZIP and PNG download; official notice sender is Admin')
