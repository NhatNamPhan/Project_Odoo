"""Readonly nested lists must provide a route to an editable review form.

Odoo shell, test database only. No commit: all feedback in this test rolls back.
"""
from lxml import etree
from odoo.exceptions import AccessError, UserError
from odoo.tools.safe_eval import safe_eval

assert env.cr.dbname != 'datn_db', 'Use a copy for feedback writes.'
report = env['quanly.baocao'].browse(140).exists()
assert report and report.de_tai_id.ma_de_tai == 'DT-2026-0044'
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
print('PASS: nested readonly period/report views offer a full-page review action; correct GVHD/Admin can edit feedback')
print('PASS: student reads saved feedback; upload/date/version/status preserved; students/outsiders/locked reports cannot review')
