"""Stateless Excel regression. Disposable database only; all fixtures roll back."""
import base64
from datetime import date
from io import BytesIO
from unittest.mock import patch
import xlsxwriter
import xlwt
from zipfile import ZipFile
from lxml import etree
from odoo.exceptions import AccessError, UserError
from odoo.addons.quanly_datn.services.excel_roster import read_roster

assert env.cr.dbname.startswith('datn_v4_') and env.cr.dbname != 'datn_db'
admin = env.ref('base.user_admin')
Student = env['quanly.sinhvien'].with_user(admin)
head = env['quanly.giangvien'].with_user(admin).create({'ma_gv':'GVTESTIMPORT', 'ho_ten':'Trưởng bộ môn'})
head.action_toggle_head()
env['quanly.namhoc'].with_user(admin).create({'nam_bat_dau':2026})
Enrollment = env['quanly.dangky'].with_user(head.user_id)
Batch = env['quanly.dotdoan'].with_user(head.user_id)
major = env['quanly.chuyennganh'].create({'ma_chuyen_nganh': 'KTIMPORT', 'ten_chuyen_nganh': 'Kiểm tra import'})
classroom = env['quanly.lopsinhhoat'].create({'ma_lop': '23KTPM', 'ten_lop': 'Kiểm tra lớp',
    'nien_khoa': '2023 - 2027', 'chuyen_nganh_id': major.id})
env['quanly.lopsinhhoat'].create({'ma_lop': '23KHMT', 'ten_lop': 'Kiểm tra lớp hai',
    'nien_khoa': '2023 - 2027', 'chuyen_nganh_id': major.id})
teacher = env['quanly.giangvien'].with_user(admin).create({'ma_gv': 'KTGVIMPORT',
    'ho_ten': 'Giảng Viên Kiểm Tra', 'chuyen_nganh_id': major.id}).user_id
existing = Student.create({'ma_sv': '0099999900050', 'ho_ten': 'Sinh Viên Hiện Có', 'lop_sinh_hoat_id': classroom.id})
batch = Batch.create({'nien_khoa': '2026 - 2027', 'ngay_bat_dau': '2026-12-10'})
headers = ['MSSV', 'Họ tên', 'Ngày tháng năm sinh', 'Lớp sinh hoạt', 'Email sinh viên']

def excel(rows, header=None, formula=False):
    buffer = BytesIO()
    workbook = xlsxwriter.Workbook(buffer, {'in_memory': True, 'strings_to_urls': False, 'strings_to_formulas': False})
    sheet = workbook.add_worksheet('Sinh vien')
    sheet.write_row(0, 0, header or headers)
    for i, row in enumerate(rows, 1):
        values = [row[0], row[1], row[4] if len(row) > 4 else date(2004, 12, 10), row[3], row[2]]
        values.extend(row[5:])
        for c, value in enumerate(values):
            if isinstance(value, date):
                sheet.write_datetime(i, c, value, workbook.add_format({'num_format': 'dd/mm/yyyy'}))
            else:
                sheet.write(i, c, value)
    if formula:
        sheet.write_formula(1, 0, '=123')
    workbook.close()
    return base64.b64encode(buffer.getvalue()).decode()

def denied(error, operation):
    try:
        with env.cr.savepoint():
            operation()
    except error:
        return
    raise AssertionError('Expected ' + str(error))

def counts():
    return tuple(env[name].sudo().with_context(active_test=False).search_count([])
                 for name in ('quanly.sinhvien', 'res.users', 'quanly.dangky'))

new_a = ['0099999900001', 'Nguyễn Kiểm Thử', '0099999900001@sv.ute.udn.vn', '23KTPM']
new_b = ['0099999900002', 'Trần Nhập Danh Sách', '0099999900002@sv.ute.udn.vn', '23KHMT']
old = [existing.ma_sv, existing.ho_ten, existing.email, existing.lop_sinh_hoat_id.ma_lop]
before = counts()
file = excel([new_a, new_b, old])
missing = batch.preview_students(file, 'sinhvien.xlsx')
assert missing['metadata']['needs_course'] and missing['counts']['loi'] == 3
denied(UserError, lambda: batch.import_students(file, 'sinhvien.xlsx', '', missing['digest'], 'test'))
with_course = headers + ['Mã học phần']
blank = excel([new_a, new_a], header=with_course)
assert batch.preview_students(blank, 'blank.xlsx')['metadata']['needs_course']
engineers = batch.preview_students(blank, 'blank.xlsx', course='5505323')
assert not engineers['metadata']['needs_course'] and engineers['counts']['bo_qua'] == 1
assert engineers['counts']['moi'] == 1 and engineers['rows'][0]['ma_hoc_phan'] == '5505323'
denied(UserError, lambda: batch.import_students(blank, 'blank.xlsx', '', engineers['digest'], 'test', '5505141'))
denied(UserError, lambda: batch.preview_students(blank, 'blank.xlsx', course='1234567'))
coded_a = new_a + [date(2004, 12, 10), '5505141']
partial = excel([coded_a, new_b], header=with_course)
assert batch.preview_students(partial, 'partial.xlsx')['counts']['loi'] == 1
assert batch.preview_students(partial, 'partial.xlsx', course='5505141')['counts']['moi'] == 2
conflict = batch.preview_students(partial, 'partial.xlsx', course='5505323')
assert conflict['counts']['loi'] == 1 and conflict['rows'][0]['ma_hoc_phan'] == '5505141'
denied(UserError, lambda: batch.import_students(partial, 'partial.xlsx', '', conflict['digest'], 'test', '5505323'))
mixed = excel([coded_a, new_b + [date(2004, 12, 10), '5505323']], header=with_course)
assert batch.preview_students(mixed, 'mixed.xlsx')['counts']['moi'] == 2
assert batch.preview_students(mixed, 'mixed.xlsx', course='5505141')['counts']['loi'] == 1
print('PASS: omitted, blank, partial and mixed courses, duplicate checks and conflict protection')
preview = batch.preview_students(file, 'sinhvien.xlsx', course='5505141')
assert preview['counts']['moi'] == 2 and preview['counts']['co_san'] == 1 and not preview['counts']['loi']
assert counts() == before and batch.ngay_bat_dau == date(2026, 12, 10)
env.cr.execute('SELECT password FROM res_users WHERE id=%s', [existing.user_id.id])
old_password = env.cr.fetchone()[0]
Enrollment.create({'dot_do_an_id': batch.id, 'sinh_vien_id': existing.id, 'ma_hoc_phan': '5505141'})
denied(UserError, lambda: batch.import_students(file, 'sinhvien.xlsx', '', preview['digest'], 'Excel123456','5505141'))
preview = batch.preview_students(file, 'sinhvien.xlsx', course='5505141')
assert preview['counts']['bo_qua'] == 1
result = batch.import_students(file, 'sinhvien.xlsx', '', preview['digest'], '123','5505141')
assert result['created'] == 2 and result['added'] == 2 and len(batch.dang_ky_ids) == 3
assert batch.ngay_bat_dau == date(2026, 12, 10)
for row in (new_a, new_b):
    student = Student.search([('ma_sv', '=', row[0])])
    assert student.user_id.login == row[0] and student.user_id.datn_role == 'sinh_vien'
    assert student.lop_sinh_hoat_id.ma_lop == row[3] and student.email == row[2]
    assert student.ngay_sinh == date(2004, 12, 10) and student.user_id.active
env.cr.execute('SELECT password FROM res_users WHERE id=%s', [existing.user_id.id])
assert env.cr.fetchone()[0] == old_password
done_counts = counts()
repeat = batch.preview_students(file, 'sinhvien.xlsx',course='5505141')
assert repeat['counts']['bo_qua'] == 3 and not repeat['counts']['loi']
assert batch.import_students(file, 'sinhvien.xlsx', '', repeat['digest'], 'Excel123456','5505141')['added'] == 0
assert counts() == done_counts
print('PASS: preview writes nothing; stale preview rejected; creation, roles, leading zeros, existing password and repeated import')

bad_cases = [
    [new_a, [new_a[0],'Khác tên',*new_a[2:]]],
    [['0099999900007', 'Thiếu lớp', '', '']],
    [['0099999900008', 'Ngày sai', '', '23KTPM', '31/02/2004']],
    [['0099999900009', 'Sai ngày sinh', '', '23KTPM', '01/01/2999']],
    [['0099999900010', 'Sai Lớp', '', 'KHONG_CO_LOP']],
    [['0099999900011', 'Sai Email', 'not-an-email', '23KTPM']],
    [['0099999900012', 'Trùng Email', existing.email, '23KTPM']],
    [[existing.ma_sv, 'Người khác', existing.email, '23KTPM']],
    [['KTGVIMPORT', 'Trùng Tài Khoản', '', '23KTPM']],
]
for rows in bad_cases:
    invalid_file = excel(rows)
    invalid = batch.preview_students(invalid_file, 'sinhvien.xlsx',course='5505141')
    assert invalid['counts']['loi']
    denied(UserError, lambda: batch.import_students(invalid_file, 'sinhvien.xlsx', '', invalid['digest'], 'Excel123456','5505141'))
    assert counts() == done_counts
formula = batch.preview_students(excel([new_a], formula=True), 'formula.xlsx')
assert formula['counts']['loi'] and 'công thức' in formula['rows'][0]['ghi_chu']
denied(UserError, lambda: batch.preview_students(excel([new_a], header=['MSSV', 'Họ tên', 'Email', 'Khác']), 'missing.xlsx'))
denied(UserError, lambda: read_roster(b'not excel', 'sinhvien.xlsx'))
for invalid in ('p' * 1025,):
    denied(UserError, lambda: batch.import_students(file, 'sinhvien.xlsx', '', repeat['digest'], invalid))
denied(UserError, lambda: batch.import_students(file, 'sinhvien.xlsx', '', 'fake-digest', 'Excel123456','5505141'))
denied(UserError, lambda: batch.import_students(file, 'sinhvien.xlsx', '', 'đ' * 64, 'Excel123456','5505141'))
denied(UserError, lambda: batch.preview_students('not-base64', 'invalid.xlsx'))
denied(UserError, lambda: batch.preview_students(file, None))
for actor in (existing.user_id, teacher, admin):
    denied(AccessError, lambda: batch.with_user(actor).preview_students(file, 'sinhvien.xlsx'))
    denied(AccessError, lambda: batch.with_user(actor).import_students(file, 'sinhvien.xlsx', '', repeat['digest'], 'Excel123456','5505141'))
    denied(AccessError, lambda: batch.with_user(actor).add_students(existing.ids, '5505141'))
rollback_batch = Batch.create({'hoc_ky':'2', 'nien_khoa': '2026 - 2027', 'ngay_bat_dau': '2026-12-10'})
rollback_file = excel([['0099999900099', 'Kiểm Tra Hoàn Tác', '', '23KTPM']])
rollback = rollback_batch.preview_students(rollback_file, 'rollback.xlsx',course='5505141')
with patch.object(type(Enrollment), 'create', side_effect=UserError('Simulated enrollment failure')):
    denied(UserError, lambda: rollback_batch.import_students(rollback_file, 'rollback.xlsx', '', rollback['digest'], 'Excel123456','5505141'))
assert rollback_batch.ngay_bat_dau == date(2026, 12, 10)
assert not Student.search_count([('ma_sv', '=', '0099999900099')])
assert not env['res.users'].sudo().search_count([('login', '=', '0099999900099')])
assert counts() == done_counts
print('PASS: invalid/duplicate/formula/corrupt/forged input and wrong roles rejected; failures roll back accounts, enrollment and metadata')

# Legacy XLS and displayed zero-padding must keep the exact login identifier.
legacy=xlwt.Workbook()
sheet=legacy.add_sheet('Danh sach')
for c,title in enumerate(headers):
    sheet.write(0,c,title)
sheet.write(1,0,123, xlwt.easyxf(num_format_str='0000000000000'))
sheet.write(1,1,'Nguyễn Số Không')
sheet.write(1,2,date(2004,12,10),xlwt.easyxf(num_format_str='DD/MM/YYYY'))
sheet.write(1,3,'23KTPM')
sheet.write(1,4,'0000000000123@sv.ute.udn.vn')
buffer=BytesIO()
legacy.save(buffer)
assert read_roster(buffer.getvalue(),'roster.xls')[1][0]['code']=='0000000000123'
assert read_roster(buffer.getvalue(),'roster.xls')[1][0]['birth']=='2004-12-10'
assert read_roster(buffer.getvalue(),'roster.xls')[1][0]['class']=='23KTPM'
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

env.cr.rollback()
