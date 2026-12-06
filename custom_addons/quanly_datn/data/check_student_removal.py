"""Regression for admin bulk deletion and course withdrawal. Test database only.

Run in odoo shell. No commit: all changes roll back on exit.
"""

from odoo.addons.quanly_datn.data.test_workflow_support import submitted_report
import base64
from odoo.exceptions import AccessError, UserError
from odoo.addons.quanly_datn.data.test_dataset_support import actor_code

assert env.cr.dbname != 'datn_db', 'Run deletion checks on a database copy.'
manager = env.ref('base.user_admin')
students_model = env['quanly.sinhvien'].with_user(manager)
roster_model = env['quanly.dangky'].with_user(manager)
bank = env['quanly.nganhangdetai'].with_user(manager)
supervisor = env['quanly.giangvien'].search([('ma_gv', '=', actor_code(env, 'teacher'))], limit=1)
assert supervisor


def denied(error, operation):
    try:
        with env.cr.savepoint():
            operation()
    except error:
        return
    raise AssertionError('Expected ' + error.__name__)


# Reproduce the exact three-record bulk deletion reported by the user.
reported = students_model.search([('ma_sv', 'in', [
    *(['23115053100018', '23115053200018', '23115053300020'] if env.ref('quanly_datn_test.batch_selection', raise_if_not_found=False) else ['22115053122424', '22115053122121', '22115053122020']),
])])
assert len(reported) == 3
with env.cr.savepoint() as reproduction:
    accounts = reported.mapped('user_id')
    rows = roster_model.search([('sinh_vien_id', 'in', reported.ids)])
    topics = rows.mapped('de_tai_ids')
    proposals = topics.mapped('ngan_hang_de_tai_id')
    other_students = students_model.search([('id', 'not in', reported.ids)])
    other_topics = env['quanly.detai'].search([('id', 'not in', topics.ids)])
    denied(AccessError, lambda: reported.with_user(accounts[0]).unlink())
    reported.unlink()
    env.flush_all()
    assert not reported.exists() and not rows.exists() and not topics.exists()
    assert not any(accounts.mapped('active'))
    assert all(p.trang_thai == 'da_duyet' for p in proposals)
    assert len(other_students.exists()) == len(other_students)
    assert len(other_topics.exists()) == len(other_topics)
    reproduction.rollback()
assert len(reported.exists()) == 3
print('PASS: exact three-student bulk deletion; source proposals released; other students preserved')

classroom = env['quanly.lopsinhhoat'].search([('chuyen_nganh_id', '=', supervisor.chuyen_nganh_id.id)], limit=1)
profiles = students_model.create([
    {'ma_sv': 'TEST_WITHDRAW_' + code, 'ho_ten': 'Withdrawal ' + code,
     'email': 'withdrawal_' + code.lower() + '@example.test', 'lop_sinh_hoat_id': classroom.id}
    for code in ('A', 'B', 'C')
])
a, b, c = profiles
account_a, account_b, account_c = profiles.mapped('user_id')
batch_model = env['quanly.dotdoan'].with_user(manager)
batch, other_batch = batch_model.create([
    {'ten_dot': 'Withdrawal ' + code, 'nien_khoa': '2026'}
    for code in ('MAIN', 'OTHER')
])
row_a, row_b = roster_model.create([
    {'dot_do_an_id': batch.id, 'sinh_vien_id': profile.id} for profile in (a, b)
])
other_row = roster_model.create({'dot_do_an_id': other_batch.id, 'sinh_vien_id': a.id})
batch.action_mo_dang_ky()
proposal = bank.with_user(supervisor.user_id).create({
    'dot_do_an_id': batch.id, 'ten_de_tai': 'Lecturer withdrawal test',
})
proposal.with_user(manager).action_duyet()
proposal.with_user(account_a).action_chon_de_tai()
personal = bank.with_user(account_b).create({
    'dot_do_an_id': batch.id, 'ten_de_tai': 'Student withdrawal test',
})
# Withdrawal of a pending personal proposal must not leave an orphan choice.
with env.cr.savepoint() as pending:
    row_b.unlink()
    assert not row_b.exists() and not personal.exists()
    assert b.exists() and account_b.active
    pending.rollback()
personal.with_user(manager).action_duyet()
topic_a = env['quanly.detai'].with_user(manager).with_context(
    **row_a.action_giao_de_tai()['context']
).create({})
topic_b = env['quanly.detai'].with_user(manager).with_context(
    **row_b.action_giao_de_tai()['context']
).create({'giang_vien_huong_dan_id': supervisor.id})
batch.action_bat_dau_thuc_hien()
period = env['quanly.dotbaocao'].with_user(manager).create({
    'dot_do_an_id': batch.id, 'ten_dot_bao_cao': 'Progress', 'han_nop': '2026-12-01',
})
report = submitted_report(env['quanly.baocao'].with_user(account_a).create({
    'de_tai_id': topic_a.id, 'dot_bao_cao_id': period.id,
    'ten_tep': 'withdraw.txt', 'file_bao_cao': base64.b64encode(b'withdrawal'),
}))
report.with_user(supervisor.user_id).action_dat()
image = env['quanly.hinhanhdetai'].with_user(account_a).create({
    'de_tai_id': topic_a.id, 'ten_hinh': 'Product', 'url': 'https://example.test/product.png',
})
message = env['quanly.tinnhan'].with_user(account_a).create({
    'de_tai_id': topic_a.id, 'noi_dung': 'Withdrawal test',
})
notice = env['quanly.thongbao'].with_user(manager).create({
    'dot_do_an_id': batch.id, 'tieu_de': 'Withdrawal test', 'noi_dung': '<p>Test</p>',
})
other_notice = env['quanly.thongbao'].with_user(manager).create({
    'dot_do_an_id': other_batch.id, 'tieu_de': 'Other course', 'noi_dung': '<p>Test</p>',
})
recipient_a = notice.nguoi_nhan_ids.filtered(lambda r: r.nguoi_nhan_id == account_a)
recipient_b = notice.nguoi_nhan_ids.filtered(lambda r: r.nguoi_nhan_id == account_b)
other_recipient = other_notice.nguoi_nhan_ids.filtered(lambda r: r.nguoi_nhan_id == account_a)
assert recipient_a and recipient_b and other_recipient
denied(AccessError, lambda: row_a.with_user(account_a).action_huy_tham_gia())
denied(AccessError, lambda: row_a.with_user(supervisor.user_id).action_huy_tham_gia())

# A legitimate zero is still an entered grade. A failed bulk action is atomic.
with env.cr.savepoint() as grading:
    topic_a.with_user(supervisor.user_id).write({'diem_gvhd': 0})
    assert topic_a.diem_gvhd_da_nhap
    denied(UserError, row_a.unlink)
    denied(UserError, lambda: (c | a).unlink())
    assert c.exists() and a.exists() and topic_a.exists() and account_c.active
    assert report.exists() and recipient_a.exists()
    grading.rollback()
assert not topic_a.diem_gvhd_da_nhap

action = row_a.action_huy_tham_gia()
assert action['res_model'] == 'quanly.dotdoan' and action['res_id'] == batch.id
env.flush_all()
assert not row_a.exists() and not topic_a.exists()
assert not report.exists() and not image.exists() and not message.exists()
assert not env['ir.attachment'].search_count([('res_model', '=', 'quanly.baocao'), ('res_id', '=', report.id)])
assert not recipient_a.exists()
assert recipient_b.exists() and other_recipient.exists()
assert a.exists() and account_a.active and other_row.exists()
assert b.exists() and row_b.exists() and topic_b.exists() and personal.exists()
assert proposal.exists() and proposal.trang_thai == 'da_duyet'
print('PASS: course withdrawal removes only this course; reviewed reports cleaned; account and other course retained')

b.unlink()
c.unlink()
env.flush_all()
assert not b.exists() and not c.exists() and not row_b.exists() and not topic_b.exists()
assert not personal.exists() and not account_b.active and not account_c.active
assert a.exists() and account_a.active and other_row.exists() and proposal.exists()
print('PASS: profile deletion removes personal proposals and disables student accounts; zero grades prevent deletion atomically')
