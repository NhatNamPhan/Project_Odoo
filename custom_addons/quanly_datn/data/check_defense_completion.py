"""Regression: last score confirmation completes one thesis, not its peers.

Run with odoo shell. No commit: fixtures roll back when the shell exits.
"""

from odoo.addons.quanly_datn.data.test_workflow_support import submitted_report
import base64
from odoo.exceptions import AccessError, UserError
from odoo.addons.quanly_datn.data.test_dataset_support import actor_code


def denied(error, operation):
    try:
        with env.cr.savepoint():
            operation()
    except error:
        return
    raise AssertionError('Expected ' + error.__name__)


manager = env.ref('base.user_admin')
students = [env['quanly.sinhvien'].search([('ma_sv', '=', code)], limit=1)
            for code in (actor_code(env, 'student'), actor_code(env, 'other_student'))]
supervisor = env['quanly.giangvien'].search([('ma_gv', '=', actor_code(env, 'teacher'))], limit=1)
graders = [env['quanly.giangvien'].search([('ma_gv', '=', code)], limit=1)
           for code in (actor_code(env, 'council'), actor_code(env, 'second'))]
assert all(students) and supervisor and all(graders)
batch = env['quanly.dotdoan'].with_user(manager).create({
    'ten_dot': 'Defense regression', 'nien_khoa': '2026',
})
registrations = env['quanly.dangky'].with_user(manager).create([
    {'dot_do_an_id': batch.id, 'sinh_vien_id': student.id} for student in students
])
batch.action_mo_dang_ky()
period = env['quanly.dotbaocao'].with_user(manager).create({
    'dot_do_an_id': batch.id, 'ten_dot_bao_cao': 'Progress', 'han_nop': '2026-12-01',
})
topics = []
for index, (student, registration) in enumerate(zip(students, registrations)):
    proposal = env['quanly.nganhangdetai'].with_user(supervisor.user_id).create({
        'dot_do_an_id': batch.id, 'ten_de_tai': f'Thesis {index}',
    })
    proposal.with_user(manager).action_duyet()
    proposal.with_user(student.user_id).action_chon_de_tai()
    topic = env['quanly.detai'].with_user(manager).create({
        'ten_de_tai': f'Thesis {index}',
        'dang_ky_id': registration.id, 'giang_vien_huong_dan_id': supervisor.id,
        'ngan_hang_de_tai_id': proposal.id,
    })
    topics.append(topic)
batch.action_bat_dau_thuc_hien()
for student, topic in zip(students, topics):
    report = submitted_report(env['quanly.baocao'].with_user(student.user_id).create({
        'de_tai_id': topic.id, 'dot_bao_cao_id': period.id,
        'ten_tep': 'progress.txt', 'file_bao_cao': base64.b64encode(b'progress'),
    }))
    report.with_user(supervisor.user_id).action_dat()
    topic.with_user(student.user_id).action_gui_xac_nhan_bao_ve()
    topic.with_user(supervisor.user_id).action_xac_nhan_bao_ve()
    assert topic.trang_thai == 'cho_bao_ve'
    assert topic.diem_bao_cao_tb == topic.diem_do_an_tb == topic.diem_tong_ket == 0
    assert topic.xep_loai == 'chua_du_diem'
council = env['quanly.hoidong'].with_user(manager).create({
    'ten_hoi_dong': 'Defense regression',
    'dot_do_an_id': batch.id, 'chuyen_nganh_id': students[0].chuyen_nganh_id.id,
    'thoi_gian_bao_ve': '2026-12-02 01:00:00', 'dia_diem': 'Test room',
})
for lecturer in graders:
    env['quanly.hoidonggiangvien'].with_user(manager).create({
        'hoi_dong_id': council.id, 'giang_vien_id': lecturer.id,
    })
for topic in topics:
    topic.write({'hoi_dong_id': council.id})
council.action_chot_lich()
denied(UserError, lambda: registrations.with_user(manager).unlink())
batch.action_bat_dau_bao_ve()
council.action_bat_dau_cham()
a, b = topics
a.with_user(supervisor.user_id).write({'diem_gvhd': 8})


def grade(topic, lecturer, value, confirm=True):
    paper = topic.sudo().phieu_cham_diem_ids.filtered(lambda p: p.giang_vien_id == lecturer).with_user(lecturer.user_id)
    paper.write({'diem_bao_cao': value, 'diem_do_an': value})
    if confirm:
        paper.action_xac_nhan_diem()
    return paper


grade(a, graders[0], 10)
assert a.trang_thai == 'cho_bao_ve' and a.diem_tong_ket == 0
last = grade(a, graders[1], 8, confirm=False)
assert a.trang_thai == 'cho_bao_ve' and a.diem_tong_ket == 0
last.action_xac_nhan_diem()
assert a.trang_thai == 'da_bao_ve' and a.da_khoa_diem
assert (a.diem_bao_cao_tb, a.diem_do_an_tb, a.diem_tong_ket, a.xep_loai) == (9, 9, 8.7, 'gioi')
assert b.trang_thai == 'cho_bao_ve' and council.trang_thai == 'dang_cham'
denied(AccessError, lambda: last.write({'diem_do_an': 7}))
denied(UserError, lambda: a.write({'da_khoa_diem': False}))
denied(UserError, lambda: council.action_hoan_thanh())

# Archiving A must not depend on B having finished its defense.
a.with_user(students[0].user_id).write({'link_github': 'https://example.com/source'})
env['quanly.hinhanhdetai'].with_user(students[0].user_id).create({
    'de_tai_id': a.id, 'ten_hinh': 'Product', 'url': 'https://example.com/product.png',
})
a.action_luu_chieu()
grade(b, graders[0], 8)
grade(b, graders[1], 8)
assert b.trang_thai == 'cho_bao_ve' and b.diem_tong_ket == 0
assert not b.diem_gvhd_da_nhap
b.with_user(supervisor.user_id).action_xac_nhan_diem_gvhd()
assert b.trang_thai == 'da_bao_ve' and b.da_khoa_diem
assert b.diem_gvhd == 0 and b.diem_tong_ket == 5.6
council.action_hoan_thanh()
assert council.trang_thai == 'hoan_thanh' and a.trang_thai == 'da_luu_chieu'
print('PASS: partial/draft grades remain pending; last confirmation completes only its thesis; late GVHD zero completes correctly; archived peers do not block council closure')
