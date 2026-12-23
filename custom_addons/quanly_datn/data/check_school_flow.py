"""Odoo shell regression on a disposable DB. Requires no demo data."""
import base64
from io import BytesIO
import xlsxwriter
from lxml import etree
from odoo.exceptions import AccessError, UserError
from odoo.addons.quanly_datn.models.rubric import COUNCIL, REVIEW
from odoo.addons.quanly_datn.erd import ENUM_LABELS, PRIMARY_KEYS, PROJECTIONS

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
    sheet.write_row(0, 0, ['MSV', 'Họ tên', 'Ngày tháng năm sinh', 'Lớp sinh hoạt', 'Email sinh viên', 'Mã học phần'])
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


env.cr.execute("""
    SELECT t.typname, array_agg(e.enumlabel::text)
    FROM pg_type t JOIN pg_enum e ON e.enumtypid = t.oid
    WHERE t.typnamespace = 'erd'::regnamespace GROUP BY t.typname
""")
labels_by_type = {name: set(labels) for name, labels in env.cr.fetchall()}
# An upgrade preserves the two historical enum members that are no longer selectable.
labels_by_type['TrangThaiDeTai'].discard('Chờ phản biện')
labels_by_type['VaiTroHoiDong'].discard('Phản biện')
assert labels_by_type == {name: set(mapping.values()) for name, mapping in ENUM_LABELS.items()}
env.cr.execute("""
    SELECT name FROM (
        SELECT conname AS name FROM pg_constraint WHERE connamespace = 'erd'::regnamespace
        UNION ALL SELECT proname FROM pg_proc WHERE pronamespace = 'erd'::regnamespace
        UNION ALL SELECT relname FROM pg_class WHERE relnamespace = 'erd'::regnamespace
        UNION ALL SELECT column_name FROM information_schema.columns WHERE table_schema = 'erd'
        UNION ALL SELECT enumlabel FROM pg_enum e JOIN pg_type t ON t.oid=e.enumtypid
                  WHERE t.typnamespace = 'erd'::regnamespace
    ) objects WHERE strpos(name, '_') > 0
""")
assert not env.cr.fetchall(), 'ERD contains an underscore in an identifier or enum'
env.cr.execute('SELECT "idVaiTro", "tenVaiTro" FROM erd."VAITRO"')
assert dict(env.cr.fetchall()) == {
    'admin': 'Admin', 'lanhDaoKhoa': 'Lãnh đạo khoa', 'truongBoMon': 'Trưởng bộ môn', 'giangVien': 'Giảng viên', 'sinhVien': 'Sinh viên', 'doanhNghiep':'Đại diện doanh nghiệp',
}
assert admin.datn_role == 'bcn' and erd_user(admin) == ('admin', 'Hoạt động', admin.name, True)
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
assert erd_user(person)[0] == 'giangVien'
person.partner_id.write({'name': 'Updated contact'})
person.write({'active': False})
assert erd_user(person) == ('giangVien', 'Tạm khóa', 'Updated contact', True)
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
    'email': 'flow%d@example.test' % i, 'mat_khau_ban_dau': 'GV%d' % i,
}) for i in range(size+1)]
assert all(not teacher.mat_khau_ban_dau for teacher in teachers)
guide, head, secretary, reviewer = teachers[:4]
for code, label in (('thac_si', 'Thạc sĩ'), ('tien_si', 'Tiến sĩ'), ('pho_giao_su', 'Phó Giáo sư')):
    guide.write({'hoc_ham_hoc_vi': code})
    env.flush_all()
    env.cr.execute('SELECT "hocHamHocVi" FROM erd."GIANGVIEN" WHERE "maGV"=%s', [guide.ma_gv])
    assert env.cr.fetchone() == (label,)
gv, bm, tk, pb = [t.user_id for t in teachers[:4]]

from datetime import timedelta
from odoo import fields
now = fields.Datetime.now()
model('lopsinhhoat').create({'ma_lop':'TEST4','ten_lop':'TEST4','nien_khoa':'2022','chuyen_nganh_id':guide.chuyen_nganh_id.id})
manager, leader = model('giangvien').create([
    {'ma_gv': code, 'ho_ten': code, 'email': code+'@example.test', 'mat_khau_ban_dau': 'test'}
    for code in ('FLOWTBM', 'FLOWLDK')])
manager.action_toggle_head()
leader.action_toggle_lead()
tbm, ldk = manager.user_id, leader.user_id
assert erd_user(tbm)[0]=='truongBoMon' and erd_user(ldk)[0]=='lanhDaoKhoa'
year = model('namhoc').create({'nam_bat_dau': 2026})
assert year.ten_nam_hoc == '2026 - 2027'
denied(lambda: model('namhoc',tbm).create({'nam_bat_dau': 2027}))
denied(lambda: model('namhoc').create({'nam_bat_dau': 2027, 'nam_ket_thuc': 2029}))
attrs = {'nam_hoc_id':year.id,'ngay_bat_dau':'2026-09-10'}
for actor in (admin,gv,ldk):
    denied(lambda: model('dotdoan',actor).create(attrs))
batch = model('dotdoan',tbm).create(attrs)
assert batch.ma_dot == '2627-1'
summer = model('dotdoan',tbm).create(dict(attrs,hoc_ky='he'))
assert summer.ma_dot == '2627-H'
assert model('workspace',tbm)._semester_overview(summer,'tbm')[0]['action']['res_id'] == summer.id
summer.unlink()
new_year = model('namhoc').create({'nam_bat_dau': 2029})
future = model('dotdoan',tbm).create(dict(attrs, nam_hoc_id=new_year.id, ngay_bat_dau='2030-01-15'))
assert future.ma_dot == '2930-1'
future.unlink()
print('PASS batch codes from academic years, summer semester and repeated combinations')
denied(year.unlink)
denied(lambda: year.write({'nam_bat_dau':2027,'nam_ket_thuc':2028}))
other = model('dotdoan',tbm).create(dict(attrs,hoc_ky='2'))
assert other.ma_dot == '2627-2'
denied(lambda: other.with_user(admin).add_guides([guide.id]))
assert other.add_guides([guide.id,head.id,guide.id])['added']==2
assert other.add_guides([head.id])['added']==0
assert len(other.guide_ids)==2
for actor,title in ((gv,'Hệ thống Xây dựng A'),(bm,'Xây dựng B')):
    model('nganhangdetai',actor).create({'dot_do_an_id':other.id,'ten_de_tai':title,'mo_ta':'Test'})
assert model('nganhangdetai',gv).suggest_titles('xây',batch.id)==['Hệ thống Xây dựng A']
assert model('nganhangdetai',bm).suggest_titles('Xây',batch.id)==['Xây dựng B']
assert not model('nganhangdetai',gv).suggest_titles('xây',other.id)
assert not model('nganhangdetai',tbm).suggest_titles('xây',batch.id)
print('PASS role separation, years, courses, bulk guides and private title history')
assert batch.ten_dot == 'ĐATN HK1 2026 - 2027'
assert not batch.ngay_bat_dau_bao_ve and not batch.ngay_ket_thuc_bao_ve
denied(lambda: batch.write({'hoc_ky':'2'}))
assert len(model('workspace',tbm).get_overview()['semesters']) == 2
denied(lambda: batch.write({'ten_dot': 'Manual title'}))
denied(lambda: batch.write({'nien_khoa': '2026 - 2028'}))
rows = [[code,'SV '+code,'01/02/2004','TEST4',code+'@sv.ute.udn.vn','5505141' if code.endswith('1') else '5505323'] for code in ['00123451','00123452','00123453']]
assert preview_rows(batch,rows+rows[:1])[1]['counts']['bo_qua']==1
assert preview_rows(batch,rows+[rows[0][:-1]+['5505323']])[1]['counts']['loi']==2
assert confirm(batch,preview_rows(batch,rows+rows[:1]))['added']==3
assert confirm(batch,preview_rows(batch,rows))['added']==0
assert preview_rows(batch,[rows[0][:-1]+['5505323']])[1]['counts']['loi']==1
assert batch.quota_summary['bachelor']==1 and len(batch.roster_rows)==3
assert all('grade' not in row for row in batch.roster_rows)
roster = batch.dang_ky_ids.sorted('id')
assert roster[0].sinh_vien_id.user_id.active
picker = other.action_them_sinh_vien()['params']
assert {c['code'] for c in picker['courses']} == {'5505141', '5505323'}
assert picker['courses'] == other.action_import_sinh_vien()['params']['courses']
assert roster[0].sinh_vien_id.id in model('sinhvien',tbm).search(picker['domain']).ids
assert other.add_students(roster[0].sinh_vien_id.ids, '5505323')['added']==1
assert roster[0].sinh_vien_id.id not in model('sinhvien',tbm).search(other.action_them_sinh_vien()['params']['domain']).ids
assert other.dang_ky_ids.ma_hoc_phan == '5505323'
other.dang_ky_ids.unlink()
assert not other.dang_ky_ids
assert len(roster)==3 and str(roster[0].sinh_vien_id.ngay_sinh)=='2004-02-01'
denied(batch.action_mo_dang_ky)
slot = model('giangviendotdoan',tbm).create({'giang_vien_id': guide.id,'dot_do_an_id':batch.id,'han_muc':3})
def proposal(user,title):
    return model('nganhangdetai',user).create({'ten_de_tai':title,'mo_ta':'Description','dot_do_an_id':batch.id})
denied(lambda: proposal(tk,'not assigned'))
denied(lambda: proposal(gv,'Xây dựng B'))
a,b = proposal(gv,'Hệ thống Xây dựng A'),proposal(gv,'Test B')
denied(lambda: proposal(gv, 'HỆ THỐNG  XÂY DỰNG A'))
denied(lambda: a.with_user(admin).action_duyet())
assert a.trang_thai == 'da_duyet'
denied(lambda: a.with_user(tbm).action_duyet())
batch.han_dang_ky=now+timedelta(days=1)
denied(batch.action_mo_dang_ky)
c = proposal(gv, 'Test C')
denied(lambda: proposal(gv,'Over limit'))
batch.han_dang_ky=now+timedelta(days=1)
batch.action_mo_dang_ky()
s1,s2,s3=[r.sinh_vien_id.user_id for r in roster]
assert erd_user(s1)[0] == 'sinhVien'
options = roster[0].with_user(s1).action_open_topic_bank()['params']['teachers']
assert options[0]['name'] == guide.ho_ten and 'code' not in options[0]
assert len(options[0]['topics']) == 3
roster[0].with_user(s1).register_choice(guide.id,a.id)
assert len(roster[1].with_user(s2).action_open_topic_bank()['params']['teachers'][0]['topics'])==2
denied(lambda:a.with_user(s2).action_chon_de_tai())
b.with_user(s1).action_chon_de_tai()
assert a.trang_thai=='da_duyet' and roster[0].gvhd_id==guide
c.with_user(gv).unlink()
denied(lambda: proposal(s2,'No teacher'))
roster[1].with_user(s2).register_choice(guide.id,False,'My title','Student description')
own = roster[1].de_tai_chon_id.with_user(tbm)
own.feedback = 'Cần làm rõ phạm vi'
own.action_request_edit()
assert slot.held == 1
own.with_user(s2).write({'mo_ta':'New description'})
own.with_user(s2).action_resubmit()
own.action_tu_choi()
assert slot.held == 0 and slot.con_lai == 2
roster[1].with_user(s2).register_choice(guide.id,False,'My title 2','Student description')
own = roster[1].de_tai_chon_id.with_user(tbm)
assert slot.held == 1 and slot.con_lai == 1
# Odoo inherits the field's readonly flag when opening a one2many dialog.
batch_view = etree.fromstring(model('dotdoan',tbm).get_view(view_type='form')['arch'])
bank_field = batch_view.xpath("//field[@name='ngan_hang_de_tai_ids']")[0]
assert 'ui_manager' in bank_field.get('readonly', '')
assert bank_field.xpath("./list[@create='0' and @delete='0']")
assert own.eligible_guide_ids == guide and own.guide_id == guide
denied(lambda: own.with_user(s2).write({'guide_id': guide.id}))
denied(lambda: own.with_user(gv).write({'guide_id': guide.id}))
denied(lambda: own.write({'guide_id': head.id}))
denied(lambda:slot.write({'han_muc':1}))
slot.han_muc=2
assert slot.con_lai==0 and own.eligible_guide_ids==guide
denied(lambda:roster[2].with_user(s3).register_choice(guide.id,False,'Over','Details'))
slot.han_muc=3
assert own.trang_thai=='cho_duyet' and own.guide_id==guide
batch.han_dang_ky=now-timedelta(seconds=10)
denied(lambda:a.with_user(s3).action_chon_de_tai())
env.ref('quanly_datn.cron_allocate_topics').method_direct_trigger()
assert roster[2].de_tai_chon_id==a and not roster[1].de_tai_ids
own.guide_id=guide
own.action_duyet()
assert own.trang_thai == 'da_chon' and own.gvhd_hien_thi_id == guide
assert roster[1].gvhd_id == guide and roster[1].de_tai_ids.giang_vien_huong_dan_id == guide
assert b.gvhd_hien_thi_id == guide
denied(lambda: own.write({'guide_id': False}))
assert slot.con_lai==0
denied(lambda:slot.write({'han_muc':2}))
model('workspace',s1).get_overview()
guide.action_toggle_manager()
assert guide.is_datn_admin
assert erd_user(gv)[0] == 'admin'
assert model('workspace',gv).get_overview()['role']=='bcn'
guide.action_toggle_manager()
assert not guide.is_datn_admin
assert erd_user(gv)[0] == 'giangVien'
batch.action_bat_dau_thuc_hien()
print('PASS Excel, quota, unique choice, change, deadline, pending, random',flush=True)
assert not batch.dot_bao_cao_ids
period = model('dotbaocao',tbm).create({'dot_do_an_id':batch.id,'ten_dot_bao_cao':'ERD','can_cung':True,'nguoi_duyet':'admin','han_nop':'2030-01-01','thu_tu':1})
final = model('dotbaocao',tbm).create({'dot_do_an_id':batch.id,'ten_dot_bao_cao':'Quyển cuối','han_nop':'2030-01-02','thu_tu':2,'la_ban_cuoi':True})
model('dotbaocao',tbm).create({'dot_do_an_id':batch.id,'ten_dot_bao_cao':'Optional','bat_buoc':False,'han_nop':'2030-01-01','thu_tu':3})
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
c = model('hoidong',tbm).create({
    'dot_do_an_id': batch.id, 'ten_hoi_dong': 'Test PL09',
    'thoi_gian_bao_ve': '2027-01-05 01:00:00', 'dia_diem':'Test', 'ket_thuc':'2027-01-05 05:00:00',
    'thanh_vien_ids': [(0, 0, {'giang_vien_id': t.id, 'vai_tro': role})
                       for t, role in zip(teachers[1:], ['chu_tich','thu_ky']+['uy_vien']*(size-2))],
})
invite = {'ma_dn':'DNTEST','ho_ten':'Khách mời thử','don_vi':'Doanh nghiệp thử',
          'email':'guest.test@example.com','mat_khau':'Demo1234'}
denied(lambda: model('doanhnghiep', tbm).create(dict(invite)))
guest_seat = {'hoi_dong_id': c.id, 'vai_tro':'uy_vien', 'guest_invitation':invite}
members = model('hoidonggiangvien', tbm)
denied(lambda: model('hoidonggiangvien', gv).create(dict(guest_seat)))
denied(lambda: members.create(dict(guest_seat, vai_tro='thu_ky')))
denied(lambda: members.create(dict(guest_seat, guest_invitation=dict(invite, user_id=gv.id))))
assert not model('doanhnghiep').search_count([('ma_dn','=','DNTEST')])
with_guest = globals().get('with_guest', False)
if with_guest:
    c.thanh_vien_ids.sorted('id')[-1].unlink()
    c.write({'thanh_vien_ids':[fields.Command.create({'guest_invitation': invite, 'vai_tro':'uy_vien'})]})
    last = c.thanh_vien_ids.filtered('doanh_nghiep_id')
    guest = last.doanh_nghiep_id.sudo()
    assert not last.guest_invitation and not guest.mat_khau and last.vai_tro=='uy_vien'
    denied(lambda: last.write({'guest_invitation': invite}))
    last.unlink()
    last = members.create({'hoi_dong_id':c.id, 'doanh_nghiep_id':guest.id})
    assert len(c.thanh_vien_ids) == size and not last.giang_vien_id
else:
    guest = model('doanhnghiep').create(dict(invite))
dn = guest.user_id
assert dn.datn_role == 'doanh_nghiep' and erd_user(dn)[0]=='doanhNghiep'
denied(lambda: dn.write({'groups_id':[fields.Command.link(env.ref('quanly_datn.group_datn_giang_vien').id)]}))
assert not model('workspace',dn).get_overview()['invitations']
for key in ('detai','sinhvien','dangky','phieuphanbien','phieuchamdiem','baocao'):
    denied(lambda: model(key,dn).search([]))
if with_guest:
    denied(lambda: last.write({'vai_tro':'chu_tich'}))
    second_guest = model('doanhnghiep').create({'ma_dn':'DNTEST2','ho_ten':'Khách mời thứ hai',
        'don_vi':'Doanh nghiệp thử','email':'guest2.test@example.com','mat_khau':'Demo1234'})
    denied(lambda: c.thanh_vien_ids[0].write({'giang_vien_id':False,'doanh_nghiep_id':second_guest.id,'vai_tro':'uy_vien'}))
print('PASS council member picker permissions, enterprise invitations and existing guest reuse', flush=True)
c.add_topics(topics.ids)
denied(c.action_chot_lich)
denied(c.with_user(ldk).action_chot_lich)
denied(lambda: topics[0].write({'gvpb_id':guide.id}))
denied(lambda: topics[0].write({'gvpb_id':manager.id}))
denied(lambda: c.thanh_vien_ids[0].write({'giang_vien_id':guide.id}))
denied(lambda: c.write({'review_delta':-1}))
topics[0].write({'gvpb_id':head.id})
assert c.review_pending == 2
if size==3:
    c.write({'review_delta':0})
    denied(lambda: topics[1].write({'gvpb_id':head.id}))
    c.write({'review_delta':2})
c.action_assign_reviewers()
assert not c.review_pending and topics[0].gvpb_id==head
assert all(t.gvpb_id in c.thanh_vien_ids.giang_vien_id for t in topics)
assert sum(c.thanh_vien_ids.mapped('review_load')) == len(topics)
print('PASS reviewer quota, manual and balanced automatic assignment',flush=True)
c.with_user(ldk).action_chot_lich()
conflict = model('hoidong',tbm).create({'dot_do_an_id':batch.id,'ten_hoi_dong':'Overlap','thoi_gian_bao_ve':'2027-01-05 02:00:00',
    'ket_thuc':'2027-01-05 06:00:00','dia_diem':'Test'})
denied(conflict._check_schedule)
conflict.unlink()
denied(lambda: topics[0].write({'gvpb_id':False}))
denied(c.action_assign_reviewers)
batch.action_bat_dau_bao_ve()
c.action_bat_dau_cham()
if with_guest:
    invitations = model('workspace',dn).get_overview()['invitations']
    assert len(invitations)==1 and len(invitations[0]['topics'])==3
    assert all(row['files'] and row['paper'] for row in invitations[0]['topics'])
    denied(lambda: model('workspace',dn).grade_guest(topics[0].phieu_cham_diem_ids.filtered('giang_vien_id')[0].id,dict.fromkeys(COUNCIL,'0')))
assert len(topics.phieu_pb_ids)==3
# Explicit zeros are accepted. A spread over two must block automatic completion.
first = topics[0]
trial = first.phieu_cham_diem_ids
for index, sheet in enumerate(trial):
    if not sheet.giang_vien_id:
        model('workspace',dn).grade_guest(sheet.id, dict(zip(COUNCIL,['10','10','20','10','5','5','20'])))
        continue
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


def confirm_review(topic):
    review = topic.phieu_pb_ids.with_user(topic.gvpb_id.user_id)
    denied(review.action_confirm)
    denied(lambda:review.with_user(gv).write({'pb_moi':'10'}))
    review.write(dict(zip(REVIEW,['10','15','20','10','15','5'])))
    assert not topic.da_khoa_diem and not topic.pb_da_cham
    review.action_confirm()
    denied(review.action_confirm)
    denied(lambda:review.write({'pb_moi':'0'}))


for topic in topics:
    sv = topic.sinh_vien_id.user_id
    sheets = topic.phieu_cham_diem_ids
    assert len(sheets) == size
    if topic == first:
        confirm_review(topic)
        assert topic.pb_da_cham and not topic.da_khoa_diem
    for sheet in sheets:
        if not sheet.giang_vien_id:
            model('workspace',dn).grade_guest(sheet.id, dict(zip(COUNCIL,['10','10','20','10','5','5','20'])))
            denied(lambda: model('workspace',dn).grade_guest(sheet.id,dict.fromkeys(COUNCIL,'0')))
            continue
        paper = sheet.with_user(sheet.giang_vien_id.user_id)
        if topic != first:
            denied(paper.action_xac_nhan_diem)
        denied(lambda: paper.write({'diem_cham': 8}))
        paper.write(dict(zip(COUNCIL, ['10','10','20','10','5','5','20'])))
        assert not topic.with_user(sv).phieu_cham_diem_ids
        paper.action_xac_nhan_diem()
    denied(lambda:topic.with_user(pb).write({'diem_quyen':9}))
    denied(lambda:topic.write({'diem_phan_bien':9}))
    if topic != first:
        assert not topic.da_khoa_diem
        confirm_review(topic)
    assert topic.pb_da_cham and topic.diem_phan_bien==7.5 and topic.diem_hoi_dong_tb==8
    assert topic.da_khoa_diem and topic.diem_tong_ket == 8.2
    denied(lambda: topic.with_user(sv).read(['diem_tong_ket']))
    assert not topic.with_user(sv).ket_qua_cong_bo
    denied(topic.action_luu_chieu)
c.with_user(bm).action_chair_complete()
c.with_user(ldk).action_hoan_thanh()
batch.action_archive_phase()
assert all('grade' not in row for row in batch.roster_rows)
for topic in topics:
    sv = topic.sinh_vien_id.user_id
    assert topic.with_user(sv).ket_qua_cong_bo and len(topic.with_user(sv).phieu_cham_diem_ids) == size
    denied(topic.action_luu_chieu)
    topic.with_user(sv).write({'ten_luu_chieu': 'final.pdf', 'bao_cao_luu_chieu': file})
    denied(topic.action_luu_chieu)
    topic.with_user(gv).action_review_archive()
    topic.with_user(admin).action_luu_chieu()
denied(batch.action_ket_thuc)
batch.with_user(ldk).action_ket_thuc()
assert batch.trang_thai == 'ket_thuc'
denied(lambda: batch.with_user(s1).read(['roster_rows']))
denied(lambda: batch.with_user(gv).read(['roster_rows']))
results = {row['id']: row for row in batch.roster_rows}
for topic in topics:
    result = results[topic.dang_ky_id.id]
    assert result['code'] == topic.sinh_vien_id.ma_sv
    assert result['topic'] == topic.ten_de_tai
    assert result['grade'] == {
        'council': c.ma_hoi_dong, 'supervisor': topic.diem_gvhd, 'mean': topic.diem_hoi_dong_tb,
        'reviewer':topic.gvpb_id.ho_ten,'legacy':False,'report':None,'review':7.5, 'total': 8.2, 'rank': 'Giỏi', 'failed': False,
    }
print('PASS published grade breakdown on closed rosters by registration, staff access restrictions')

env.flush_all()
env.cr.execute('SET CONSTRAINTS ALL IMMEDIATE')
env.cr.execute('SELECT count(*) FROM erd."DETAI" WHERE "diemGVPB"=7.5 AND "diemQuyen" IS NULL AND "diemTongKet"=8.2')
assert env.cr.fetchone()[0]==3
print('PASS three grades, publication, archive, ERD')
env.cr.execute('SELECT DISTINCT "xepLoai", "trangThai" FROM erd."DETAI" WHERE "daKhoaDiem"')
assert env.cr.fetchall() == [('Giỏi', 'Đã nộp lưu chiểu')]
env.cr.execute("""
    SELECT t.relname, array_agg(a.attname ORDER BY k.ord)
    FROM pg_constraint c JOIN pg_class t ON t.oid=c.conrelid
    CROSS JOIN LATERAL unnest(c.conkey) WITH ORDINALITY k(num,ord)
    JOIN pg_attribute a ON a.attrelid=t.oid AND a.attnum=k.num
    WHERE c.connamespace='erd'::regnamespace AND c.contype='p'
    GROUP BY t.relname
""")
assert {name: tuple(keys) for name, keys in env.cr.fetchall()} == {
    **PRIMARY_KEYS, 'VAITRO': ('idVaiTro',), 'HOCPHAN': ('maHocPhan',)
}
env.cr.execute('''SELECT s."maSV", t."maGVHuongDan", count(*)
    FROM erd."SINHVIEN" s JOIN erd."DANGKY" d USING ("maSV")
    JOIN erd."DETAI" t USING ("maDot", "maSV")
    JOIN erd."PHIEUCHAMDIEM" p USING ("maDeTai", "maHoiDong")
    JOIN erd."HOIDONGGIANGVIEN" h ON (h."maHoiDong", h."idNguoiDung")=(p."maHoiDong", p."idNguoiDung")
    WHERE d."maDot"=%s GROUP BY 1,2 ORDER BY 1''', [batch.ma_dot])
assert env.cr.fetchall() == [(row[0], guide.ma_gv, size) for row in rows]
# Exercise multi-level cascades without keeping artificial changes in Odoo.
env.cr.execute('SAVEPOINT change_codes')
env.cr.execute("UPDATE public.sinhvien SET ma_sv='00999999' WHERE ma_sv='00123451'")
env.cr.execute("UPDATE public.giangvien SET ma_gv='TEST99' WHERE id=%s", [head.id])
env.cr.execute('''SELECT count(*) FROM erd."DETAI" JOIN erd."PHIEUCHAMDIEM"
                  USING ("maDeTai", "maHoiDong") WHERE "maSV"='00999999' AND "maGV"='TEST99' ''')
assert env.cr.fetchone() == (1,)
env.cr.execute('DELETE FROM public.hoidonggiangvien WHERE giang_vien_id=%s', [head.id])
env.cr.execute('''SELECT count(*) FROM erd."PHIEUCHAMDIEM" WHERE "maGV"='TEST99' ''')
assert env.cr.fetchone() == (0,)
env.cr.execute('ROLLBACK TO SAVEPOINT change_codes')
env.cr.execute('RELEASE SAVEPOINT change_codes')
print('PASS ERD primary keys, leading zeroes, joins, code updates and cascaded deletes')
for table,projection in PROJECTIONS.items():
    env.cr.execute('SELECT column_name FROM information_schema.columns WHERE table_schema=%s AND table_name=%s',['erd',table])
    assert set(projection)=={r[0] for r in env.cr.fetchall()},table
for u in [admin,gv,tk,bm,s1,tbm,ldk]:
    model('workspace',u).get_overview()
    for key in ('dotdoan','dangky','nganhangdetai','detai','baocao','dotbaocao','hoidong','phieuchamdiem','doanhnghiep','phieuphanbien'):
        dest = model(key,u)
        if dest.has_access('read'):
            dest.get_views([(False,'form'),(False,'list')])
for xmlid,record in [('report_receipt_list',period),('report_personal_grade',trial[0]),('report_review',topics[0].phieu_pb_ids)]:
    body,_ = env['ir.actions.report'].with_user(admin)._render_qweb_html('quanly_datn.'+xmlid,record.ids)
    assert b'0012345' in body, xmlid
print('PASS role dashboards, views and print templates')
env.cr.rollback()
