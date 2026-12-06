"""Readonly nested lists must provide a route to an editable review form.

Odoo shell, test database only. No commit: all feedback in this test rolls back.
"""
from lxml import etree
from odoo.exceptions import AccessError, UserError
from odoo.tools.safe_eval import safe_eval

assert env.cr.dbname != 'datn_db', 'Use a copy for feedback writes.'
report = env['quanly.baocao'].search([
    ('phien_ban', '>=', 2), ('trang_thai', 'in', ('dang_cho', 'dat', 'can_sua', 'khong_dat')),
    ('de_tai_id.trang_thai', '=', 'dang_thuc_hien'),
    ('dot_do_an_id.trang_thai', 'in', ('dang_thuc_hien', 'dang_bao_ve')),
], order='id desc', limit=1)
assert report, 'Use a copy with a revised report on an active thesis.'
assert report._latest_submission() == report
guide = report.de_tai_id.giang_vien_huong_dan_id.user_id
student = report.de_tai_id.sinh_vien_id.user_id
admin = env.ref('base.user_admin')
outsider = env.ref('quanly_datn_test.teacher_khmt_01').user_id
period = report.dot_bao_cao_id
before = (report.ten_tep,report.file_bao_cao,report.phien_ban,report.ngay_nop,report.trang_thai)


def denied(error, operation):
    try:
        with env.cr.savepoint():
            operation()
    except error:
        return
    raise AssertionError('Expected ' + error.__name__)


for actor in (guide,admin):
    # Staff must not gain permission to edit the period just to review its child.
    tree = etree.fromstring(period.with_user(actor).get_view(env.ref('quanly_datn.view_dotbaocao_form').id,'form')['arch'])
    assert tree.xpath('.//field[@name="bao_cao_ids"]')[0].get('readonly') == '1'
    assert tree.xpath('.//button[@name="action_open_submissions"]')
    action = period.with_user(actor).action_open_submissions()
    assert action['target'] == 'current' and action['domain'] == [('dot_bao_cao_id','=',period.id)]
    action = report.with_user(actor).action_nhan_xet()
    assert action['target'] == 'current' and action['res_id'] == report.id
    assert action['views'] == [(env.ref('quanly_datn.view_baocao_form').id,'form')]
    tree = etree.fromstring(report.with_user(actor).get_view(action['views'][0][0],'form')['arch'])
    assert tree.xpath('.//button[@name="action_nhan_xet"]')
    field = tree.xpath('.//field[@name="phan_hoi_gvhd"]')[0]
    assert not safe_eval(field.get('readonly'),{'ui_reviewer':report.with_user(actor).ui_reviewer})
    for name in ('de_tai_id','dot_bao_cao_id','ten_tep','file_bao_cao'):
        node = tree.xpath('.//field[@name="'+name+'"]')[0]
        assert safe_eval(node.get('readonly'),{'id':report.id, 'duoc_sua_nhap':False})

report.with_user(guide).write({'phan_hoi_gvhd':'Nhận xét kiểm thử: bổ sung minh chứng và mô tả kết quả.'})
assert report.with_user(student).phan_hoi_gvhd.startswith('Nhận xét kiểm thử:')
assert (report.ten_tep,report.file_bao_cao,report.phien_ban,report.ngay_nop,report.trang_thai)==before
denied(AccessError,lambda:report.with_user(student).action_nhan_xet())
denied(AccessError,lambda:report.with_user(outsider).action_nhan_xet())
denied(AccessError,lambda:report.with_user(guide).write({'ten_tep':'overwrite.pdf'}))
tree = etree.fromstring(report.with_user(student).get_view(env.ref('quanly_datn.view_baocao_form').id,'form')['arch'])
assert not tree.xpath('.//button[@name="action_nhan_xet"]')
locked = env.ref('quanly_datn_test.topic_defense_ktpm_05').bao_cao_ids[:1]
assert locked and not locked.with_user(locked.de_tai_id.giang_vien_huong_dan_id.user_id).ui_reviewer
denied(UserError,lambda:locked.with_user(locked.de_tai_id.giang_vien_huong_dan_id.user_id).action_nhan_xet())

# An edited form uses a NewId with a persisted origin. Computed permissions must
# remain correct while typing, before web_save or an outcome button is called.
current = report.with_user(guide)
feedback = 'Nhận xét kiểm thử: bản sửa đáp ứng yêu cầu.'
editing = env['quanly.baocao'].with_user(guide).new({'phan_hoi_gvhd': feedback}, origin=current)
assert editing.la_ban_moi_nhat and editing.ui_reviewer
assert editing.bai_nop_moi_nhat_id == current
old = env['quanly.baocao'].search([
    ('de_tai_id','=',report.de_tai_id.id), ('dot_bao_cao_id','=',period.id),
    ('trang_thai','!=','nhap'), ('id','!=',report.id),
], order='phien_ban desc', limit=1)
assert old
old_editing = env['quanly.baocao'].with_user(guide).new({'phan_hoi_gvhd': feedback}, origin=old.with_user(guide))
assert not old_editing.la_ban_moi_nhat and not old_editing.ui_reviewer
assert old_editing.bai_nop_moi_nhat_id == current

spec = {name: {} for name in ('id','trang_thai','phan_hoi_gvhd','la_ban_moi_nhat','ui_reviewer','duoc_nop_lai','duoc_thu_hoi','duoc_sua_nhap')}
spec.update({name: {'fields': {'id': {}}} for name in ('de_tai_id','dot_bao_cao_id','bai_nop_moi_nhat_id')})
values = {'de_tai_id':report.de_tai_id.id, 'dot_bao_cao_id':period.id,
          'trang_thai':report.trang_thai, 'phan_hoi_gvhd':feedback,
          'la_ban_moi_nhat':True, 'ui_reviewer':True,
          'bai_nop_moi_nhat_id':report.id}
response = current.onchange(values, ['phan_hoi_gvhd'], spec)['value']
assert response.get('la_ban_moi_nhat',True) and response.get('ui_reviewer',True), response

old_file = (report.file_bao_cao,report.ten_tep,report.phien_ban,report.ngay_nop)
old_history = (old.trang_thai,old.phan_hoi_gvhd,old.file_bao_cao)
for method, expected in (('action_dat','dat'),('action_can_sua','can_sua'),('action_khong_dat','khong_dat')):
    current.write({'phan_hoi_gvhd':feedback})
    action = getattr(current,method)()
    assert action['type']=='ir.actions.act_window' and action['target']=='current'
    assert action['res_model']=='quanly.baocao' and action['res_id']==report.id
    assert current.trang_thai==expected and current.phan_hoi_gvhd==feedback
    assert current.la_ban_moi_nhat and current.ui_reviewer
    assert (report.file_bao_cao,report.ten_tep,report.phien_ban,report.ngay_nop)==old_file
    assert (old.trang_thai,old.phan_hoi_gvhd,old.file_bao_cao)==old_history
    denied(AccessError,lambda:getattr(report.with_user(student),method)())
    denied(AccessError,lambda:getattr(report.with_user(outsider),method)())
    denied(UserError,lambda:getattr(old.with_user(guide),method)())

print('PASS: nested readonly period/report views offer a full-page review action; correct GVHD/Admin can edit feedback')
print('PASS: student reads saved feedback; upload/date/version/status preserved; students/outsiders/locked reports cannot review')
print('PASS: editing/onchange retains latest-version identity and review permissions; historical reports stay readonly')
print('PASS: all three outcome buttons reopen the same report, retain feedback and preserve uploaded files/history')
