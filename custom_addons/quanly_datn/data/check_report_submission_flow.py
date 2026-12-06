"""Regression for staff scheduling -> student notice -> prefilled report upload.

Run through odoo shell on a database copy; no commit, all fixtures roll back.
"""

from odoo.addons.quanly_datn.data.test_workflow_support import submitted_report
from datetime import timedelta
from lxml import etree
from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.addons.quanly_datn.data.test_dataset_support import actor_code

assert env.cr.dbname != 'datn_db', 'Use a database copy.'
admin = env.ref('base.user_admin')
students = [env['quanly.sinhvien'].search([('ma_sv', '=', code)], limit=1)
            for code in ('23115053100019', '23115053100020')]
guide = env['quanly.giangvien'].search([('ma_gv', '=', actor_code(env, 'teacher'))], limit=1)
outsider = env['quanly.sinhvien'].search([('ma_sv', '=', actor_code(env, 'student'))], limit=1).user_id
assert all(students) and guide and outsider
payload = env['quanly.baocao'].search([], limit=1).file_bao_cao
assert payload


def denied(error, operation):
    try:
        with env.cr.savepoint():
            operation()
    except error:
        return
    raise AssertionError('Expected ' + error.__name__)


batch = env['quanly.dotdoan'].with_user(admin).create({'ten_dot': 'Report discovery regression', 'nien_khoa': '2026 - 2027'})
rows = env['quanly.dangky'].with_user(admin).create({'dot_do_an_id': batch.id, 'sinh_vien_id': students[0].id})
period = env['quanly.dotbaocao'].with_user(admin).create({
    'dot_do_an_id': batch.id, 'ten_dot_bao_cao': 'Báo cáo kiểm thử',
    'han_nop': fields.Date.context_today(batch) + timedelta(days=7), 'la_ban_cuoi': True,
})
notices = env['quanly.thongbao'].search([('dot_bao_cao_id', '=', period.id)])
assert len(notices) == 1 and notices.nguoi_gui_id == admin
assert students[0].user_id in notices.nguoi_nhan_ids.nguoi_nhan_id
assert 'Nộp báo cáo' in notices.noi_dung
period._notify_report_periods()
assert env['quanly.thongbao'].search_count([('dot_bao_cao_id', '=', period.id)]) == 1
rows |= env['quanly.dangky'].with_user(admin).create({'dot_do_an_id': batch.id, 'sinh_vien_id': students[1].id})
assert students[1].user_id in notices.nguoi_nhan_ids.nguoi_nhan_id
denied(AccessError, lambda: period.with_user(outsider).read(['ten_dot_bao_cao']))
denied(AccessError, lambda: period.with_user(admin).action_nop_bao_cao())
denied(AccessError, lambda: env['quanly.dotbaocao'].with_user(students[0].user_id).create({
    'dot_do_an_id': batch.id, 'ten_dot_bao_cao': 'Forbidden', 'thu_tu': 2, 'han_nop': period.han_nop,
}))
batch.action_mo_dang_ky()
topics = []
for student, row in zip(students, rows):
    proposal = env['quanly.nganhangdetai'].with_user(guide.user_id).create({
        'dot_do_an_id': batch.id, 'ten_de_tai': 'Report discovery ' + student.ma_sv,
    })
    proposal.with_user(admin).action_duyet()
    proposal.with_user(student.user_id).action_chon_de_tai()
    topic = env['quanly.detai'].with_user(admin).with_context(**row.action_giao_de_tai()['context']).create({})
    topics.append(topic)
    denied(UserError, lambda student=student: period.with_user(student.user_id).action_nop_bao_cao())
batch.action_bat_dau_thuc_hien()
denied(UserError, batch.action_bat_dau_bao_ve)
denied(UserError, lambda: batch.write({'trang_thai': 'dang_bao_ve'}))
for student, row, topic in zip(students, rows, topics):
    action = row.with_user(student.user_id).action_open_report_periods()
    assert action['domain'] == [('dot_do_an_id', '=', batch.id)]
    mine = period.with_user(student.user_id)
    assert mine.trang_thai_bai_nop == 'chua_nop' and mine.duoc_nop_bao_cao
    action = mine.action_nop_bao_cao()
    defaults = env['quanly.baocao'].with_user(student.user_id).with_context(**action['context']).default_get(['de_tai_id', 'dot_bao_cao_id'])
    assert defaults == {'de_tai_id': topic.id, 'dot_bao_cao_id': period.id}
    report = submitted_report(env['quanly.baocao'].with_user(student.user_id).create(dict(defaults, ten_tep='Report.pdf', file_bao_cao=payload)))
    assert mine.bai_nop_moi_nhat_id == report and mine.trang_thai_bai_nop == 'dang_cho'
    report.with_user(guide.user_id).action_can_sua()
    assert mine.trang_thai_bai_nop == 'can_sua'
    revision = submitted_report(env['quanly.baocao'].with_user(student.user_id).create(dict(defaults, ten_tep='Revision.pdf', file_bao_cao=payload)))
    assert revision.phien_ban == 2 and mine.bai_nop_moi_nhat_id == revision
    revision.with_user(guide.user_id).action_dat()
    assert mine.trang_thai_bai_nop == 'dat'
    topic.with_user(student.user_id).action_gui_xac_nhan_bao_ve()
    assert not mine.duoc_nop_bao_cao
    denied(UserError, mine.action_nop_bao_cao)
    denied(UserError, batch.action_bat_dau_bao_ve)
    topic.with_user(guide.user_id).action_xac_nhan_bao_ve()

before = env['quanly.thongbao'].search_count([('dot_bao_cao_id', '=', period.id)])
period.write({'han_nop': period.han_nop})
assert env['quanly.thongbao'].search_count([('dot_bao_cao_id', '=', period.id)]) == before
period.write({'han_nop': period.han_nop + timedelta(days=1)})
assert env['quanly.thongbao'].search_count([('dot_bao_cao_id', '=', period.id)]) == before + 1
batch.action_bat_dau_bao_ve()
assert batch.trang_thai == 'dang_bao_ve'

for actor in (admin, guide.user_id, students[0].user_id):
    views = env['quanly.dotbaocao'].with_user(actor).get_views([(False, 'list'), (False, 'form')])
    for kind in ('list', 'form'):
        tree = etree.fromstring(views['views'][kind]['arch'])
        assert bool(tree.xpath('.//button[@name="action_nop_bao_cao"]')) == (actor == students[0].user_id)
    tree = etree.fromstring(env['quanly.dangky'].with_user(actor).get_view(env.ref('quanly_datn.view_dangky_form').id, 'form')['arch'])
    assert bool(tree.xpath('.//button[@name="action_open_report_periods"]')) == (actor == students[0].user_id)
print('PASS: report notices reach enrolled and newly added students; no duplicate/no-op notices; unrelated student denied')
print('PASS: student finds own periods, opens prefilled form, uploads, revises and sees latest feedback; staff cannot impersonate submission')
print('PASS: batch cannot enter defense before all GVHD decisions; UI actions are limited to the correct actor')
