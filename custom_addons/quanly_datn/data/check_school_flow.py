"""Odoo shell regression on a disposable DB. Requires no demo data."""
import base64
from io import BytesIO
import xlsxwriter
from odoo.exceptions import AccessError, UserError
from odoo.addons.quanly_datn.models.rubric import COUNCIL

assert env.cr.dbname.startswith('datn_v4_')
admin = env.ref('base.user_admin')


def model(name, user=admin):
    return env['quanly.' + name].with_user(user)


def denied(operation):
    try:
        with env.cr.savepoint():
            operation()
            env.flush_all()
    except (UserError, AccessError):
        return
    raise AssertionError('Unexpected operation allowed')


def make_file(rows):
    output = BytesIO()
    book = xlsxwriter.Workbook(output, {'in_memory': True, 'strings_to_formulas': False})
    sheet = book.add_worksheet('Sinh vien')
    sheet.write_row(0, 0, ['MSV', 'Họ tên', 'Ngày tháng năm sinh', 'Lớp sinh hoạt', 'Email sinh viên'])
    for i, row in enumerate(rows, 1):
        sheet.write_row(i, 0, row)
    book.close()
    return base64.b64encode(output.getvalue())


def preview_rows(target, rows):
    file = make_file(rows).decode()
    return file, target.preview_students(file, 'roster.xlsx')


def confirm(target, request):
    file, plan = request
    return target.import_students(file, 'roster.xlsx', '', plan['digest'], 'Excel123456')


def erd_user(user):
    env.flush_all()
    env.cr.execute('''SELECT "idVaiTro", "trangThai", "hoTen", "matKhau" IS NULL
                      FROM erd."NGUOIDUNG" WHERE "idNguoiDung" = %s''', [str(user.id)])
    return env.cr.fetchone()


env.cr.execute('SELECT "idVaiTro", "tenVaiTro" FROM erd."VAITRO"')
assert dict(env.cr.fetchall()) == {
    'admin': 'Quản trị viên', 'giang_vien': 'Giảng viên', 'sinh_vien': 'Sinh viên',
}
assert admin.datn_role == 'bcn' and erd_user(admin) == ('admin', 'hoat_dong', admin.name, True)
for key in ('user_root', 'default_user', 'public_user', 'template_portal_user_id'):
    tech = env.ref('base.' + key)
    env.cr.execute('UPDATE res_partner SET name = name WHERE id = %s', [tech.partner_id.id])
    assert not erd_user(tech)

# A former participant may still be referenced by historical notifications.
person = env['res.users'].create({
    'name': 'Role test', 'login': 'role-test@example.test', 'email': 'role-test@example.test',
    'groups_id': [(6, 0, [env.ref('base.group_user').id])],
})
assert not erd_user(person)
teacher_group = env.ref('quanly_datn.group_datn_giang_vien')
person.write({'groups_id': [(4, teacher_group.id)]})
assert erd_user(person)[0] == 'giang_vien'
person.partner_id.write({'name': 'Updated contact'})
person.write({'active': False})
assert erd_user(person) == ('giang_vien', 'tam_khoa', 'Updated contact', True)
person.write({'active': True})
model('thongbao')._notify_users(person, 'Check role changes', 'Test')
link = model('nguoinhanthongbao').search([('nguoi_nhan_id', '=', person.id)], limit=1)
assert link
for command, expected in [(3, None), (4, str(person.id))]:
    person.write({'groups_id': [(command, teacher_group.id)]})
    assert bool(erd_user(person)) == bool(expected)
    env.cr.execute('''SELECT "idNguoiNhan" FROM erd."NGUOINHANTHONGBAO"
                      WHERE "idNguoiNhanThongBao" = %s''', [str(link.id)])
    assert env.cr.fetchone() == (expected,) and link.nguoi_nhan_id == person
    env.cr.execute('SET CONSTRAINTS ALL IMMEDIATE')
    env.cr.execute('SET CONSTRAINTS ALL DEFERRED')
print('PASS ERD roles, system account exclusion, contact sync and notification history')


size = globals().get('council_size',3)
assert size in (3,5)
teachers = [model('giangvien').create({
    'ma_gv': 'FLOW0%d' % i, 'ho_ten': 'Test lecturer %d' % i,
    'email': 'flow%d@example.test' % i, 'mat_khau_ban_dau': 'ExampleOnly-%d' % i,
}) for i in range(size+1)]
assert all(not teacher.mat_khau_ban_dau for teacher in teachers)
guide, head, secretary, reviewer = teachers[:4]
gv, bm, tk, pb = [t.user_id for t in teachers[:4]]

from datetime import timedelta
from odoo import fields
now = fields.Datetime.now()
model('lopsinhhoat').create({'ma_lop':'TEST4','ten_lop':'TEST4','nien_khoa':'2022','chuyen_nganh_id':guide.chuyen_nganh_id.id})
batch = model('dotdoan').create({'nien_khoa':'2026-2027','ngay_bat_dau':'2026-09-10','ma_hoc_phan':'1234'})
assert batch.ten_dot == 'ĐATN HK1 2026 - 2027'
assert not batch.ngay_bat_dau_bao_ve and not batch.ngay_ket_thuc_bao_ve
batch.write({'hoc_ky': '2'})
assert batch.ten_dot == 'ĐATN HK2 2026 - 2027'
batch.write({'hoc_ky': '1'})
denied(lambda: batch.write({'ten_dot': 'Manual title'}))
denied(lambda: batch.write({'nien_khoa': '2026 - 2028'}))
rows = [[code,'SV '+code,'01/02/2004','TEST4',code+'@sv.ute.udn.vn'] for code in ['00123451','00123452','00123453']]
confirm(batch,preview_rows(batch,rows))
roster = batch.dang_ky_ids.sorted('id')
assert roster[0].sinh_vien_id.user_id.sudo().datn_initial_password
assert len(roster)==3 and str(roster[0].sinh_vien_id.ngay_sinh)=='2004-02-01'
denied(batch.action_mo_dang_ky)
slot = model('giangviendotdoan').create({'giang_vien_id': guide.id,'dot_do_an_id':batch.id,'han_muc':3})
def proposal(user,title):
    return model('nganhangdetai',user).create({'ten_de_tai':title,'mo_ta':'Description','dot_do_an_id':batch.id})
denied(lambda: proposal(tk,'not assigned'))
a,b = proposal(gv,'Test A'),proposal(gv,'Test B')
for p in (a,b):
    p.with_user(admin).action_duyet()
batch.han_dang_ky=now+timedelta(days=1)
batch.action_mo_dang_ky()
s1,s2,s3=[r.sinh_vien_id.user_id for r in roster]
assert erd_user(s1)[0] == 'sinh_vien'
a.with_user(s1).action_chon_de_tai()
denied(lambda:a.with_user(s2).action_chon_de_tai())
b.with_user(s1).action_chon_de_tai()
assert a.trang_thai=='da_duyet' and roster[0].gvhd_id==guide
own = proposal(s2,'My title').with_user(admin)
batch.han_dang_ky=now-timedelta(seconds=10)
denied(lambda:a.with_user(s3).action_chon_de_tai())
env.ref('quanly_datn.cron_allocate_topics').method_direct_trigger()
assert roster[2].de_tai_chon_id==a and not roster[1].de_tai_ids
own.guide_id=guide
own.action_duyet()
assert slot.con_lai==0
denied(lambda:slot.write({'han_muc':2}))
model('workspace',s1).get_overview()
guide.action_toggle_manager()
assert guide.is_datn_admin
assert erd_user(gv)[0] == 'admin'
assert model('workspace',gv).get_overview()['role']=='bcn'
guide.action_toggle_manager()
assert not guide.is_datn_admin
assert erd_user(gv)[0] == 'giang_vien'
batch.action_bat_dau_thuc_hien()
print('PASS Excel, quota, unique choice, change, deadline, pending, random',flush=True)
assert not batch.dot_bao_cao_ids
period = model('dotbaocao').create({'dot_do_an_id':batch.id,'ten_dot_bao_cao':'ERD','can_cung':True,'nguoi_duyet':'admin','han_nop':'2030-01-01','thu_tu':1})
final = model('dotbaocao').create({'dot_do_an_id':batch.id,'ten_dot_bao_cao':'Quyển cuối','han_nop':'2030-01-02','thu_tu':2,'la_ban_cuoi':True})
model('dotbaocao').create({'dot_do_an_id':batch.id,'ten_dot_bao_cao':'Optional','bat_buoc':False,'han_nop':'2030-01-01','thu_tu':3})
file=base64.b64encode(b'%PDF-1.4 Test')
topics=roster.de_tai_ids
for topic in topics:
    sv=topic.sinh_vien_id.user_id
    for m in (period,final):
        report=model('baocao',sv).create({'dot_bao_cao_id':m.id,'de_tai_id':topic.id,'ten_tep':'test.pdf','file_bao_cao':file})
        if m==period:
            files = env['ir.attachment'].with_user(sv).create([
                {'res_model':report._name,'res_id':report.id,'name':name,'datas':file}
                for name in ('signed.pdf','erd.drawio')])
            report.write({'file_bao_cao':False,'tep_ids':[(6,0,files.ids)]})
        report.action_nop_bao_cao()
        if m==period:
            assert len(report.with_user(admin).tep_ids)==2
            denied(lambda:report.write({'tep_ids':[(5,)]}))
            denied(lambda:files.write({'name':'rewrite.pdf'}))
            if sv == s1:
                report.action_thu_hoi()
                report=model('baocao',sv).search([('de_tai_id','=',topic.id),('trang_thai','=','nhap')])
                assert len(report.tep_ids)==2
                report.action_nop_bao_cao()
        if m==period:
            denied(report.with_user(gv).action_dat)
            denied(report.with_user(admin).action_dat)
            report.with_user(admin).action_receive()
            report.with_user(admin).action_dat()
        else:
            report.with_user(gv).action_dat()
    topic.with_user(sv).action_gui_xac_nhan_bao_ve()
    topic.with_user(gv).write({'diem_gvhd':9})
    topic.with_user(gv).action_xac_nhan_bao_ve()
    denied(topic.with_user(gv).action_tu_choi_bao_ve)
    assert topic.trang_thai=='cho_bao_ve'
print('PASS reports and final supervisor approval',flush=True)
c = model('hoidong').create({
    'dot_do_an_id': batch.id, 'ten_hoi_dong': 'Test PL09',
    'thoi_gian_bao_ve': '2027-01-05 01:00:00', 'dia_diem':'Test', 'ket_thuc':'2027-01-05 05:00:00',
    'thanh_vien_ids': [(0, 0, {'giang_vien_id': t.id, 'vai_tro': role})
                       for t, role in zip(teachers[1:], ['chu_tich','thu_ky']+['uy_vien']*(size-2))],
})
c.add_topics(topics.ids)
c.action_chot_lich()
conflict = model('hoidong').create({'dot_do_an_id':batch.id,'ten_hoi_dong':'Overlap','thoi_gian_bao_ve':'2027-01-05 02:00:00',
    'ket_thuc':'2027-01-05 06:00:00','dia_diem':'Test'})
denied(conflict._check_schedule)
conflict.unlink()
batch.action_bat_dau_bao_ve()
c.action_bat_dau_cham()
# Explicit zeros are accepted. A spread over two must block automatic completion.
first = topics[0]
trial = first.phieu_cham_diem_ids
for index, sheet in enumerate(trial):
    tester = sheet.with_user(sheet.giang_vien_id.user_id)
    denied(tester.action_xac_nhan_diem)
    tester.write(dict.fromkeys(COUNCIL, '0') if index == 0 else
                 dict(zip(COUNCIL, ['10','10','20','10','5','5','20'])))
    tester.action_xac_nhan_diem()
assert first.canh_bao_chenh_lech_diem and not first.da_khoa_diem
denied(c.action_hoan_thanh)
first.with_user(bm).action_mo_lai_cham_diem()
assert all(r.trang_thai == 'chua_cham' for r in trial)
print('PASS intentional zero, spread check and chair reopening')
for topic in topics:
    sv = topic.sinh_vien_id.user_id
    sheets = topic.phieu_cham_diem_ids
    assert len(sheets) == size
    for sheet in sheets:
        paper = sheet.with_user(sheet.giang_vien_id.user_id)
        if topic != first:
            denied(paper.action_xac_nhan_diem)
        denied(lambda: paper.write({'diem_cham': 8}))
        paper.write(dict(zip(COUNCIL, ['10','10','20','10','5','5','20'])))
        assert not topic.with_user(sv).phieu_cham_diem_ids
        paper.action_xac_nhan_diem()
    assert not topic.da_khoa_diem
    denied(lambda:topic.with_user(pb).write({'diem_quyen':9}))
    topic.with_user(tk).write({'diem_quyen':8})
    denied(topic.with_user(bm).action_confirm_book)
    topic.with_user(tk).action_record_book()
    topic.with_user(bm).action_confirm_book()
    assert topic.da_khoa_diem and topic.diem_tong_ket == 8.3
    denied(lambda: topic.with_user(sv).read(['diem_tong_ket']))
    assert not topic.with_user(sv).ket_qua_cong_bo
    denied(topic.action_luu_chieu)
c.with_user(bm).action_chair_complete()
c.action_hoan_thanh()
batch.action_archive_phase()
for topic in topics:
    sv = topic.sinh_vien_id.user_id
    assert topic.with_user(sv).ket_qua_cong_bo and len(topic.with_user(sv).phieu_cham_diem_ids) == size
    denied(topic.action_luu_chieu)
    topic.with_user(sv).write({'ten_luu_chieu': 'final.pdf', 'bao_cao_luu_chieu': file})
    denied(topic.action_luu_chieu)
    topic.with_user(gv).action_review_archive()
    topic.action_luu_chieu()
batch.action_ket_thuc()
assert batch.trang_thai == 'ket_thuc'

env.flush_all()
env.cr.execute('SET CONSTRAINTS ALL IMMEDIATE')
env.cr.execute('SELECT count(*) FROM erd."DETAI" WHERE "diemQuyen"=8 AND "diemTongKet"=8.3')
assert env.cr.fetchone()[0]==3
print('PASS three grades, publication, archive, ERD')
from odoo.addons.quanly_datn.erd import PROJECTIONS
for table,projection in PROJECTIONS.items():
    env.cr.execute('SELECT column_name FROM information_schema.columns WHERE table_schema=%s AND table_name=%s',['erd',table])
    assert set(projection)=={r[0] for r in env.cr.fetchall()},table
for u in [admin,gv,tk,bm,s1]:
    model('workspace',u).get_overview()
    for key in ('dotdoan','dangky','nganhangdetai','detai','baocao','dotbaocao','hoidong','phieuchamdiem'):
        dest = model(key,u)
        if dest.has_access('read'):
            dest.get_views([(False,'form'),(False,'list')])
for xmlid,record in [('report_receipt_list',period),('report_personal_grade',trial[0])]:
    body,_ = env['ir.actions.report'].with_user(admin)._render_qweb_html('quanly_datn.'+xmlid,record.ids)
    assert b'0012345' in body
print('PASS role dashboards, views and print templates')
env.cr.rollback()
