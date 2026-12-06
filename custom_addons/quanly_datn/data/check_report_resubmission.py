"""Resubmit a requested revision without overwriting files or older feedback.

Odoo shell, database copy only. All test feedback/uploads roll back on exit.
"""
from lxml import etree
from odoo.exceptions import AccessError, UserError

assert env.cr.dbname != 'datn_db', 'Use a disposable copy.'
first = env['quanly.baocao'].browse(139).exists()
second = env['quanly.baocao'].browse(140).exists()
assert first and second and first.de_tai_id == second.de_tai_id
student = second.de_tai_id.sinh_vien_id.user_id
guide = second.de_tai_id.giang_vien_huong_dan_id.user_id
outsider = env.ref('quanly_datn_test.student_ktpm_19').user_id
own_first, own_second = first.with_user(student), second.with_user(student)
pair_domain = [('de_tai_id','=',second.de_tai_id.id),('dot_bao_cao_id','=',second.dot_bao_cao_id.id)]


def denied(error, operation):
    try:
        with env.cr.savepoint():
            operation()
    except error:
        return
    raise AssertionError('Expected ' + error.__name__)


assert own_first.bai_nop_moi_nhat_id == second and not own_first.la_ban_moi_nhat
assert not own_first.duoc_nop_lai
assert own_first.action_xem_ban_moi_nhat()['res_id'] == second.id
assert own_second.la_ban_moi_nhat and own_second.trang_thai in ('dang_cho','dat') and not own_second.duoc_nop_lai
denied(UserError,own_first.action_nop_lai)
denied(UserError,own_second.action_nop_lai)
denied(AccessError,lambda:second.with_user(guide).action_nop_lai())
denied(AccessError,lambda:second.with_user(outsider).action_nop_lai())

second.with_user(guide).write({'phan_hoi_gvhd':'Bổ sung phần kiểm thử và nộp bản đã chỉnh sửa.'})
second.with_user(guide).action_can_sua()
assert own_second.duoc_nop_lai
original = {r.id:(r.file_bao_cao,r.ten_tep,r.phien_ban,r.ngay_nop,r.trang_thai,r.phan_hoi_gvhd) for r in (first,second)}
action = own_second.action_nop_lai()
assert action['target'] == 'current' and not action.get('res_id')
assert action['context']['default_ban_truoc_id'] == second.id
model = env['quanly.baocao'].with_user(student).with_context(**action['context'])
defaults = model.default_get(['de_tai_id','dot_bao_cao_id','phien_ban','file_bao_cao','ten_tep','ban_truoc_id'])
assert defaults['de_tai_id']==second.de_tai_id.id and defaults['dot_bao_cao_id']==second.dot_bao_cao_id.id
assert defaults['phien_ban']==0 and not defaults.get('file_bao_cao')
third = model.create(dict(defaults,ten_tep='Ban_da_sua.pdf',file_bao_cao=second.file_bao_cao))
assert third.trang_thai=='nhap' and not third.ngay_nop
third.action_nop_bao_cao()
assert third.phien_ban==3 and third.trang_thai=='dang_cho' and not third.phan_hoi_gvhd
assert own_second.bai_nop_moi_nhat_id==third and not own_second.duoc_nop_lai
for record in (first,second):
    assert (record.file_bao_cao,record.ten_tep,record.phien_ban,record.ngay_nop,record.trang_thai,record.phan_hoi_gvhd)==original[record.id]
assert second.dot_bao_cao_id.with_user(student).bai_nop_moi_nhat_id==third
assert second.dot_bao_cao_id.with_user(student).trang_thai_bai_nop=='dang_cho'
denied(UserError,lambda:model.create(dict(defaults,ten_tep='Stale.pdf',file_bao_cao=second.file_bao_cao)))
assert env['quanly.baocao'].search_count(pair_domain)==3
denied(AccessError,lambda:own_second.write({'file_bao_cao':third.file_bao_cao}))

tree = etree.fromstring(own_first.get_view(env.ref('quanly_datn.view_baocao_form').id,'form')['arch'])
assert tree.xpath('.//button[@name="action_nop_lai"]') and tree.xpath('.//button[@name="action_xem_ban_moi_nhat"]')
assert tree.xpath('.//div[contains(@class,"alert-info")]')
teacher_tree = etree.fromstring(second.with_user(guide).get_view(env.ref('quanly_datn.view_baocao_form').id,'form')['arch'])
assert not teacher_tree.xpath('.//button[@name="action_nop_lai"]')
third.with_user(guide).action_dat()
topic = third.de_tai_id
topic.with_user(student).action_gui_xac_nhan_bao_ve()
topic.with_user(guide).action_xac_nhan_bao_ve()
assert not third.with_user(student).duoc_nop_lai
denied(UserError,third.with_user(student).action_nop_lai)
print('PASS: old version opens newest pending submission; only latest requested revision offers resubmit')
print('PASS: resubmit creates next pending version, preserves prior files/feedback; stale form and wrong actors denied')
print('PASS: milestone uses newest version; submission stays blocked after eligibility confirmation')
