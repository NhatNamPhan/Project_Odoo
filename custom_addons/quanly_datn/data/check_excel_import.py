"""Excel roster regression. Run in odoo shell on a copy; no commit."""
import base64
from io import BytesIO
from unittest.mock import patch
import xlsxwriter
import xlwt
from zipfile import ZipFile
from lxml import etree
from odoo.exceptions import AccessError, UserError
from odoo.addons.quanly_datn.wizard.excel_roster import read_roster

assert env.cr.dbname!='datn_db', 'Run mutating checks on a disposable copy.'
admin=env.ref('base.user_admin')
Wizard=env['quanly.import.sinhvien'].with_user(admin)
Student=env['quanly.sinhvien'].with_user(admin)
Enrollment=env['quanly.dangky'].with_user(admin)
existing=env.ref('quanly_datn_test.student_ktpm_20')
teacher=env.ref('quanly_datn_test.teacher_ktpm_03').user_id
batch=env['quanly.dotdoan'].with_user(admin).create({'ten_dot':'Excel regression','nien_khoa':'2026 - 2027'})
headers=['MSSV','Họ tên','Email','Lớp sinh hoạt']


def excel(rows, header=None, formula=False):
    buffer=BytesIO()
    workbook=xlsxwriter.Workbook(buffer,{'in_memory':True,'strings_to_urls':False,'strings_to_formulas':False})
    sheet=workbook.add_worksheet('Sinh vien')
    sheet.write_row(0,0,header or headers)
    for i,row in enumerate(rows,1):
        sheet.write_row(i,0,row)
    if formula:
        sheet.write_formula(1,0,'=123')
    workbook.close()
    return base64.b64encode(buffer.getvalue())


def wizard(rows, header=None, formula=False, target=None):
    return Wizard.create({'dot_do_an_id':(target or batch).id,'ten_file':'sinh_vien.xlsx',
        'file_excel':excel(rows,header,formula),'mat_khau_ban_dau':'Excel123456'})


def denied(error, operation):
    try:
        with env.cr.savepoint():
            operation()
    except error:
        return
    raise AssertionError('Expected '+error.__name__)


def counts():
    return tuple(env[model].sudo().with_context(active_test=False).search_count([]) for model in ('quanly.sinhvien','res.users','quanly.dangky'))


new_a=['0099999900001','Nguyễn Kiểm Thử','excel.new.1@example.test','23KTPM']
new_b=['0099999900002','Trần Nhập Danh Sách','excel.new.2@example.test','23KHMT']
old=[existing.ma_sv,existing.ho_ten,existing.email,existing.lop_sinh_hoat_id.ma_lop]
before=counts()
env.cr.execute('SELECT password FROM res_users WHERE id=%s',[existing.user_id.id])
old_password=env.cr.fetchone()[0]
w=wizard([new_a,new_b,old])
assert w.action_kiem_tra()['res_id']==w.id
assert w.so_moi==2 and w.so_co_san==1 and w.so_loi==0 and counts()==before
Enrollment.create({'dot_do_an_id':batch.id,'sinh_vien_id':existing.id})
denied(UserError,w.action_import)
w.action_kiem_tra()
assert w.so_moi==2 and w.so_bo_qua==1
w.action_import()
assert w.trang_thai=='done' and len(batch.dang_ky_ids)==3
for row in (new_a,new_b):
    sv=Student.search([('ma_sv','=',row[0])])
    assert len(sv)==1 and sv.user_id.login==row[0] and sv.user_id.active and sv.user_id.datn_role=='sinh_vien'
    assert sv.email==row[2] and sv.lop_sinh_hoat_id.ma_lop==row[3]
    assert sv.chuyen_nganh_id==sv.lop_sinh_hoat_id.chuyen_nganh_id
    assert sv.user_id in batch.dang_ky_ids.sinh_vien_id.user_id
env.cr.execute('SELECT password FROM res_users WHERE id=%s',[existing.user_id.id])
assert env.cr.fetchone()[0]==old_password
done_counts=counts()
w.action_import()
assert counts()==done_counts
again=wizard([new_a,new_b,old])
again.action_kiem_tra()
assert again.so_bo_qua==3 and not again.so_loi
again.action_import()
assert counts()==done_counts
print('PASS: preview creates no accounts; new profiles/users/enrollments, correct majors, leading-zero logins, existing passwords preserved, stale preview and repeat import handled')

bad_cases=[
    [new_a,new_a],
    [['0099999900010','Sai Lớp','excel.class@example.test','KHONG_CO_LOP']],
    [['0099999900011','Sai Email','not-an-email','23KTPM']],
    [['0099999900012','Trùng Email',existing.email,'23KTPM']],
    [[existing.ma_sv,'Người khác',existing.email,existing.lop_sinh_hoat_id.ma_lop]],
    [['0099999900013','Thiếu Email','','23KTPM']],
    [['GV003','Trùng Tài Khoản','excel.login@example.test','23KTPM']],
]
for rows in bad_cases:
    invalid=wizard(rows)
    invalid.action_kiem_tra()
    assert invalid.so_loi
    denied(UserError,invalid.action_import)
    assert counts()==done_counts
formula=wizard([new_a],formula=True)
formula.action_kiem_tra()
assert formula.so_loi and 'công thức' in formula.dong_ids.ghi_chu
missing=wizard([new_a],header=['MSSV','Họ tên','Email','Cột khác'])
denied(UserError,missing.action_kiem_tra)
denied(UserError,lambda:read_roster(b'not excel','sinhvien.xlsx'))
for actor in (existing.user_id,teacher):
    denied(AccessError,lambda:batch.with_user(actor).action_import_sinh_vien())
    denied(AccessError,lambda:Wizard.with_user(actor).default_get(['mat_khau_ban_dau']))
    denied(AccessError,lambda:Wizard.with_user(actor).create({'dot_do_an_id':batch.id,'ten_file':'x.xlsx','file_excel':excel([new_a]),'mat_khau_ban_dau':'123456'}))
late=env.ref('quanly_datn_test.batch_progress').with_user(admin)
denied(UserError,late.action_import_sinh_vien)
denied(UserError,lambda:wizard([new_a],target=late).action_kiem_tra())

rollback_row=['0099999900099','Kiểm Tra Hoàn Tác','excel.rollback@example.test','23KTPM']
rollback=wizard([rollback_row])
rollback.action_kiem_tra()
with patch.object(type(Enrollment),'create',side_effect=UserError('Simulated enrollment failure')):
    try:
        rollback.action_import()
    except UserError:
        pass
    else:
        raise AssertionError('Expected enrollment failure')
assert not Student.search_count([('ma_sv','=',rollback_row[0])])
assert not env['res.users'].sudo().search_count([('login','=',rollback_row[0])])
assert counts()==done_counts
form=etree.fromstring(Wizard.get_view(env.ref('quanly_datn.view_import_sinh_vien_form').id,'form')['arch'])
assert form.xpath('.//a[@download]') and not form.xpath('.//button[@name="action_tai_mau"]')
print('PASS: invalid/duplicate/unknown/forged data, formulas, corrupt files, wrong role and late batch rejected; enrollment failure rolls back new profile/account completely')

# Legacy XLS and displayed zero-padding must keep the exact login identifier.
legacy=xlwt.Workbook()
sheet=legacy.add_sheet('Danh sach')
for c,title in enumerate(headers):
    sheet.write(0,c,title)
sheet.write(1,0,123, xlwt.easyxf(num_format_str='0000000000000'))
for c,value in enumerate(['Nguyễn Số Không','excel.zero@example.test','23KTPM'],1):
    sheet.write(1,c,value)
buffer=BytesIO()
legacy.save(buffer)
assert read_roster(buffer.getvalue(),'roster.xls')[1][0]['code']=='0000000000123'
dimensionless=BytesIO()
with ZipFile(BytesIO(base64.b64decode(excel([new_a])))) as source, ZipFile(dimensionless,'w') as dest:
    for item in source.infolist():
        content=source.read(item.filename)
        if item.filename=='xl/worksheets/sheet1.xml':
            tree=etree.fromstring(content)
            dimension=tree.find('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}dimension')
            assert dimension is not None
            tree.remove(dimension)
            content=etree.tostring(tree)
        dest.writestr(item,content)
assert read_roster(dimensionless.getvalue(),'dimensionless.xlsx')[1][0]['code']==new_a[0]
template='/mnt/extra-addons/quanly_datn/static/templates/danh_sach_sinh_vien.xlsx'
denied(UserError,lambda:read_roster(open(template,'rb').read(),'template.xlsx'))
print('PASS: XLS zero-padding, XLSX without dimensions and blank templates handled correctly')
