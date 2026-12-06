"""End-to-end draft/submission/withdrawal/feedback/role-workspace regression.

Run in odoo shell on a copy. All fixtures roll back; no test messages reach main.
"""
from datetime import timedelta
from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError

assert env.cr.dbname != 'datn_db', 'Run mutating checks on a copy.'
admin = env.ref('base.user_admin')
guide = env.ref('quanly_datn_test.teacher_ktpm_03')
students = [env.ref('quanly_datn_test.student_ktpm_19'), env.ref('quanly_datn_test.student_ktpm_20')]
payload = env['quanly.baocao'].search([('trang_thai','!=','nhap')],limit=1).file_bao_cao
assert payload


def denied(error, operation):
    try:
        with env.cr.savepoint():
            operation()
    except error:
        return
    raise AssertionError('Expected ' + str(error))


batch = env['quanly.dotdoan'].with_user(admin).create({'ten_dot':'Workspace regression','nien_khoa':'2026 - 2027'})
rows = env['quanly.dangky'].with_user(admin).create([{'dot_do_an_id':batch.id,'sinh_vien_id':sv.id} for sv in students])
batch.action_mo_dang_ky()
topics=[]
for sv,row in zip(students,rows):
    proposal=env['quanly.nganhangdetai'].with_user(guide.user_id).create({'dot_do_an_id':batch.id,'ten_de_tai':'Workspace '+sv.ma_sv})
    proposal.with_user(admin).action_duyet()
    proposal.with_user(sv.user_id).action_chon_de_tai()
    topics.append(env['quanly.detai'].with_user(admin).with_context(**row.action_giao_de_tai()['context']).create({}))
period=env['quanly.dotbaocao'].with_user(admin).create({'dot_do_an_id':batch.id,'ten_dot_bao_cao':'Mốc workspace','han_nop':fields.Date.today()+timedelta(days=7)})
batch.action_bat_dau_thuc_hien()
sv=students[0].user_id
Report=env['quanly.baocao'].with_user(sv)
values={'de_tai_id':topics[0].id,'dot_bao_cao_id':period.id}
draft=Report.create(values)
assert draft.trang_thai=='nhap' and draft.phien_ban==0 and not draft.ngay_nop
assert not env['quanly.thongbao'].search_count([('bao_cao_id','=',draft.id)])
draft.write({'ten_tep':'Draft.pdf','file_bao_cao':payload})
draft.action_luu_nhap()
assert period.with_user(sv).ban_nhap_cua_toi_id==draft
denied(AccessError,lambda:draft.with_user(guide.user_id).read(['file_bao_cao']))
denied(AccessError,lambda:draft.with_user(students[1].user_id).read(['file_bao_cao']))
denied(AccessError,lambda:draft.write({'trang_thai':'dang_cho'}))
denied(AccessError,lambda:Report.create(dict(values,trang_thai='dat')))
denied(UserError,lambda:Report.create(values))
denied(UserError,lambda:topics[0].with_user(sv).action_gui_xac_nhan_bao_ve())
draft.action_nop_bao_cao()
assert draft.trang_thai=='dang_cho' and draft.phien_ban==1 and draft.ngay_nop
assert draft.with_user(guide.user_id).read(['ten_tep'])
notice=env['quanly.thongbao'].search([('bao_cao_id','=',draft.id)])
assert len(notice)==1 and notice.nguoi_gui_id==sv and notice.nguoi_nhan_ids.nguoi_nhan_id==guide.user_id
denied(AccessError,lambda:notice.with_user(students[1].user_id).read(['noi_dung']))
denied(UserError,lambda:notice.with_user(admin).action_dong_bo_nguoi_nhan())
denied(AccessError,lambda:draft.write({'file_bao_cao':payload}))
first_file=draft.file_bao_cao
withdraw_action=draft.action_thu_hoi()
assert draft.trang_thai=='da_thu_hoi' and draft.file_bao_cao==first_file and draft.thu_hoi_luc
revision=Report.browse(withdraw_action['res_id'])
assert revision.trang_thai=='nhap' and revision.ban_truoc_id==draft
denied(AccessError,lambda:revision.with_user(guide.user_id).read(['ten_tep']))
revision.write({'ten_tep':'Second.pdf'})
revision.action_nop_bao_cao()
assert revision.phien_ban==2 and revision.trang_thai=='dang_cho'
revision.with_user(guide.user_id).action_nhan_xet()
assert revision.bat_dau_duyet_luc
denied(UserError,revision.action_thu_hoi)
revision.with_user(guide.user_id).write({'phan_hoi_gvhd':'Bổ sung minh chứng kiểm thử.'})
revision.with_user(guide.user_id).action_can_sua()
feedback=env['quanly.thongbao'].search([('bao_cao_id','=',revision.id),('nguoi_gui_id','=',guide.user_id.id)])
assert len(feedback)==1 and feedback.nguoi_nhan_ids.nguoi_nhan_id==sv
assert feedback.with_user(sv).action_mo_lien_quan()['res_id']==revision.id
assert feedback.nguoi_nhan_ids.da_doc
action=revision.action_nop_lai()
third=Report.with_context(**action['context']).create({'ten_tep':'Third.pdf','file_bao_cao':payload})
assert third.trang_thai=='nhap' and not third.ngay_nop and third.ban_truoc_id==revision
third.action_nop_bao_cao()
assert third.phien_ban==3 and third.trang_thai=='dang_cho'
assert revision.phan_hoi_gvhd=='Bổ sung minh chứng kiểm thử.' and revision.ten_tep=='Second.pdf'
third.with_user(guide.user_id).action_dat()
assert third.trang_thai=='dat'
denied(UserError,lambda:revision.with_user(guide.user_id).action_nhan_xet())

# Opening/closing windows and due-vs-close behavior use the server, not only UI.
now=fields.Datetime.now()
other=env['quanly.baocao'].with_user(students[1].user_id).create({'de_tai_id':topics[1].id,'dot_bao_cao_id':period.id,'ten_tep':'Other.pdf','file_bao_cao':payload})
period.write({'ngay_mo':now+timedelta(hours=1)})
denied(UserError,other.action_nop_bao_cao)
period.write({'ngay_mo':False,'han_nop_luc':now-timedelta(hours=2),'ngay_dong':now-timedelta(hours=1)})
denied(ValidationError,lambda:period.write({'han_nop':fields.Date.today()+timedelta(days=7)}))
denied(UserError,other.action_nop_bao_cao)
period.write({'ngay_dong':now+timedelta(hours=1)})
other.action_nop_bao_cao()
assert other.nop_tre
denied(UserError,other.action_thu_hoi)

for actor,role in ((sv,'sinh_vien'),(guide.user_id,'giang_vien'),(admin,'bcn')):
    overview=env['quanly.workspace'].with_user(actor).get_overview()
    assert overview['role']==role and len(overview['cards'])==4
    assert all('action' in card for card in overview['cards'])
    if actor==sv:
        assert not any(students[1].ma_sv in str(item) for item in overview['tasks'])
denied(AccessError,lambda:env['quanly.workspace'].with_user(env.ref('base.public_user')).get_overview())
topics[0].with_user(sv).action_gui_xac_nhan_bao_ve()
topics[0].with_user(guide.user_id).action_xac_nhan_bao_ve()
denied(UserError,lambda:third.with_user(guide.user_id).action_can_sua())
print('PASS: private editable drafts, explicit submission, immutable upload history and targeted notifications attributed to real actors')
print('PASS: withdrawal before review/deadline, revision numbering, review locks and eligibility validation')
print('PASS: server-enforced open/due/close windows, late submission, role-based workspaces and forbidden-role access')
