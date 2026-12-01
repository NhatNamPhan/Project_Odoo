"""Regression checks for actual role permissions and served Odoo view modifiers.

Run in odoo shell. Fixtures are rolled back when the shell exits.
This checks view definitions and web_read, not browser pixels.
"""
import base64
from lxml import etree
from psycopg2.errors import UniqueViolation
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools.safe_eval import safe_eval

checks = 0


def denied(error, operation):
    global checks
    try:
        with env.cr.savepoint():
            operation()
    except error:
        checks += 1
        return
    raise AssertionError('Expected ' + error.__name__)


def arch(model, user, ref, kind='form'):
    data = env[model].with_user(user).get_view(env.ref('quanly_datn.' + ref).id, kind)
    return etree.fromstring(data['arch'])


def visible(node, values):
    return not safe_eval(node.get('invisible', 'False'), values)


manager = env.ref('base.user_admin')
student_profile = env['quanly.sinhvien'].search([('ma_sv', '=', '22115053122323')], limit=1)
lecturers = [env['quanly.giangvien'].search([('ma_gv', '=', code)], limit=1) for code in ('GV01', 'GV03', 'GV02', 'GV04')]
supervisor, first, second, outsider = lecturers
student = student_profile.user_id
assert student and all(lecturers)
other_student_profile = env['quanly.sinhvien'].search([('ma_sv', '=', '22115053122301')], limit=1)
other_student = other_student_profile.user_id

batch = env['quanly.dotdoan'].with_user(manager).create({
    'ma_dot': 'AUDIT_ACTOR_UI', 'ten_dot': 'Actor and view audit', 'nien_khoa': '2026',
})
denied(ValidationError, lambda: batch.write({'ngay_bat_dau': '2026-12-02', 'ngay_bat_dau_bao_ve': '2026-12-01'}))
denied(ValidationError, lambda: batch.write({'ngay_bat_dau_bao_ve': '2026-12-02', 'ngay_ket_thuc_bao_ve': '2026-12-01'}))
denied(UserError, batch.action_mo_dang_ky)
denied(AccessError, lambda: env['quanly.dangky'].with_user(student).create({
    'sinh_vien_id': student_profile.id, 'dot_do_an_id': batch.id,
}))
registration = env['quanly.dangky'].with_user(manager).create({
    'sinh_vien_id': student_profile.id, 'dot_do_an_id': batch.id,
})
assert registration.trang_thai == 'da_duyet'
assert registration.with_user(student).action_open_topic_bank()['domain'] == [('dot_do_an_id', '=', batch.id)]
tree = arch('quanly.dotdoan', manager, 'view_dotdoan_form')
button = tree.xpath(".//field[@name='dang_ky_ids']/list/button[@name='action_duyet']")
assert len(button) == 1 and visible(button[0], {'ui_manager': True, 'trang_thai': 'cho_duyet'})
assert not visible(button[0], {'ui_manager': False, 'trang_thai': 'cho_duyet'})
assert not visible(button[0], {'ui_manager': True, 'trang_thai': 'da_duyet'})
assert arch('quanly.dangky', manager, 'view_dangky_tree', 'list').xpath("./button[@name='action_duyet']")
denied(AccessError, lambda: registration.with_user(student).action_duyet())
proposal = env['quanly.nganhangdetai'].with_user(supervisor.user_id).create({
    'dot_do_an_id': batch.id, 'ten_de_tai': 'Actor audit proposal',
    'giang_vien_de_xuat_id': outsider.id, 'trang_thai': 'da_duyet',
})
assert proposal.giang_vien_de_xuat_id == supervisor and proposal.trang_thai == 'cho_duyet'
denied(AccessError, lambda: proposal.with_user(student).action_chon_de_tai())
denied(AccessError, proposal.action_duyet)
proposal.with_user(manager).action_duyet()
assert proposal.trang_thai == 'da_duyet'
denied(UserError, lambda: proposal.with_user(student).action_chon_de_tai())
batch.action_mo_dang_ky()
denied(UserError, batch.action_bat_dau_thuc_hien)
personal = env['quanly.nganhangdetai'].with_user(student).create({
    'dot_do_an_id': batch.id, 'ten_de_tai': 'Student proposal',
    'giang_vien_de_xuat_id': supervisor.id, 'trang_thai': 'da_duyet',
})
assert personal.trang_thai == 'cho_duyet' and personal.sinh_vien_de_xuat_id == student_profile
assert registration.de_tai_chon_id == personal
assert registration.trang_thai_giao_de_tai == 'cho_duyet_de_xuat'
denied(UserError, registration.action_giao_de_tai)
denied(AccessError, lambda: batch.with_user(other_student).read(['ten_dot']))
denied(AccessError, lambda: env['quanly.nganhangdetai'].with_user(other_student).create({
    'dot_do_an_id': batch.id, 'ten_de_tai': 'Outsider proposal',
}))
denied(UserError, personal.action_chon_de_tai)
personal.with_user(manager).action_duyet()
assert registration.de_tai_chon_id == personal
assert registration.trang_thai_giao_de_tai == 'cho_giao'
assert not registration.action_giao_de_tai()['context']['default_giang_vien_huong_dan_id']
denied(ValidationError, lambda: env['quanly.detai'].with_user(manager).with_context(
    **registration.action_giao_de_tai()['context']
).create({'ma_de_tai': 'AUDIT_WRONG_MAJOR', 'giang_vien_huong_dan_id': outsider.id}))
proposal.with_user(student).action_chon_de_tai()
assert registration.de_tai_chon_id == proposal
assert registration.with_user(student).trang_thai_giao_de_tai == 'cho_giao'
assert proposal.with_user(student).da_chon_cua_toi
assert not proposal.with_user(manager).da_chon_cua_toi
assert proposal.with_user(manager).so_sinh_vien_cho_giao == 1
denied(AccessError, lambda: proposal.with_user(manager).action_chon_de_tai())
denied(AccessError, lambda: proposal.with_user(student).action_giao_tu_ngan_hang())
denied(UserError, lambda: proposal.with_user(manager).write({'trang_thai': 'da_chon'}))
denied(UserError, lambda: proposal.with_user(manager).unlink())
assert registration.action_giao_de_tai()['context']['default_ngan_hang_de_tai_id'] == proposal.id
denied(AccessError, lambda: registration.with_user(student).write({'de_tai_chon_id': personal.id}))
denied(AccessError, lambda: registration.with_user(student).action_giao_de_tai())
denied(ValidationError, lambda: env['quanly.detai'].with_user(manager).create({
    'ma_de_tai': 'AUDIT_WRONG_CHOICE', 'ten_de_tai': personal.ten_de_tai,
    'dang_ky_id': registration.id, 'giang_vien_huong_dan_id': supervisor.id,
    'ngan_hang_de_tai_id': personal.id,
}))
denied(ValidationError, lambda: env['quanly.detai'].with_user(manager).with_context(
    **registration.action_giao_de_tai()['context']
).create({'ma_de_tai': 'AUDIT_WRONG_PROPOSER', 'giang_vien_huong_dan_id': second.id}))

def assign_primary(action):
    return env['quanly.detai'].with_user(manager).with_context(**action['context']).create({'ma_de_tai': 'AUDIT_ACTOR_UI'})


with env.cr.savepoint() as trial:
    other_row = env['quanly.dangky'].with_user(manager).create({
        'sinh_vien_id': other_student_profile.id, 'dot_do_an_id': batch.id,
    })
    denied(AccessError, lambda: personal.with_user(other_student).read(['ten_de_tai']))
    other_proposal = env['quanly.nganhangdetai'].with_user(other_student).create({
        'dot_do_an_id': batch.id, 'ten_de_tai': 'Another student proposal',
    })
    assert other_proposal.trang_thai == 'cho_duyet' and other_row.de_tai_chon_id == other_proposal
    denied(UserError, other_proposal.action_chon_de_tai)
    denied(AccessError, lambda: other_proposal.with_user(student).read(['ten_de_tai']))
    proposal.with_user(other_student).action_chon_de_tai()
    assert proposal.with_user(manager).so_sinh_vien_cho_giao == 2
    shortlist = proposal.with_user(manager).action_giao_tu_ngan_hang()
    assert shortlist['res_model'] == 'quanly.dangky'
    assert set(shortlist['domain'][0][2]) == {registration.id, other_row.id}
    stale_form = other_row.action_giao_de_tai()
    assign_primary(registration.action_giao_de_tai())
    assert other_row.with_user(other_student).trang_thai_giao_de_tai == 'can_chon_lai'
    denied(UserError, other_row.action_giao_de_tai)
    denied(UserError, lambda: env['quanly.detai'].with_user(manager).with_context(
        **stale_form['context']
    ).create({'ma_de_tai': 'AUDIT_STALE_ASSIGNMENT'}))
    denied(UniqueViolation, lambda: env['quanly.detai'].with_user(manager).create({
        'ma_de_tai': 'AUDIT_DUPLICATE_SOURCE', 'ten_de_tai': proposal.ten_de_tai,
        'dang_ky_id': other_row.id, 'giang_vien_huong_dan_id': supervisor.id, 'ngan_hang_de_tai_id': proposal.id,
    }))
    other_proposal.with_user(manager).action_duyet()
    other_proposal.action_chon_de_tai()
    env['quanly.detai'].with_user(manager).with_context(
        **other_row.action_giao_de_tai()['context']
    ).create({'ma_de_tai': 'AUDIT_ACTOR_UI_B', 'giang_vien_huong_dan_id': supervisor.id})
    assert other_row.trang_thai_giao_de_tai == 'da_giao'
    trial.rollback()

topic = assign_primary(proposal.with_user(manager).action_giao_tu_ngan_hang())
assert proposal.trang_thai == 'da_chon'
assert topic.dang_ky_id == registration and topic.ngan_hang_de_tai_id == proposal
assert topic.giang_vien_huong_dan_id == supervisor
assert registration.da_giao_de_tai
assert registration.with_user(student).trang_thai_giao_de_tai == 'da_giao'
assert not proposal.with_user(manager).so_sinh_vien_cho_giao
denied(UserError, personal.action_chon_de_tai)
with env.cr.savepoint() as withdrawal:
    registration.unlink()
    assert not registration.exists() and not topic.exists()
    assert proposal.trang_thai == 'da_duyet'
    withdrawal.rollback()
assert topic.with_user(supervisor.user_id).ui_supervisor
assert not topic.with_user(manager).ui_supervisor
topic_tree = arch('quanly.detai', manager, 'view_detai_form')
button = topic_tree.xpath("./header/button[@name='action_xac_nhan_bao_ve']")[0]
assert not visible(button, {'ui_supervisor': False, 'trang_thai': 'cho_xac_nhan_bao_ve'})
assert visible(button, {'ui_supervisor': True, 'trang_thai': 'cho_xac_nhan_bao_ve'})
assert first.with_user(first.user_id).ui_owner
assert not second.with_user(first.user_id).ui_owner
profile_tree = arch('quanly.giangvien', first.user_id, 'view_giangvien_form')
assert safe_eval(profile_tree.xpath(".//field[@name='sdt']")[0].get('readonly'), {'ui_manager': False, 'ui_owner': False})

period = env['quanly.dotbaocao'].with_user(manager).create({
    'dot_do_an_id': batch.id, 'ten_dot_bao_cao': 'Actor audit period', 'han_nop': '2026-12-01',
})
batch.action_bat_dau_thuc_hien()
report = env['quanly.baocao'].with_user(student).create({
    'de_tai_id': topic.id, 'dot_bao_cao_id': period.id,
    'ten_tep': 'audit.txt', 'file_bao_cao': base64.b64encode(b'audit'),
})
report.with_user(supervisor.user_id).action_dat()
topic.with_user(student).action_gui_xac_nhan_bao_ve()
denied(AccessError, lambda: topic.with_user(manager).action_xac_nhan_bao_ve())
topic.with_user(supervisor.user_id).action_xac_nhan_bao_ve()
topic.with_user(supervisor.user_id).write({'diem_gvhd': 8})
council = env['quanly.hoidong'].with_user(manager).create({
    'ma_hoi_dong': 'AUDIT_ACTOR_UI', 'ten_hoi_dong': 'Actor audit council',
    'dot_do_an_id': batch.id, 'chuyen_nganh_id': student_profile.chuyen_nganh_id.id,
    'thoi_gian_bao_ve': '2026-12-02 01:00:00', 'dia_diem': 'Audit room',
    'thanh_vien_ids': [(0, 0, {'giang_vien_id': lecturer.id}) for lecturer in (first, second)],
})
denied(AccessError, lambda: council.with_user(student).read(['ten_hoi_dong']))
denied(AccessError, lambda: council.with_user(outsider.user_id).read(['ten_hoi_dong']))
topic.write({'hoi_dong_id': council.id})
assert council.with_user(student).read(['ten_hoi_dong'])
assert len(council.thanh_vien_ids.with_user(first.user_id).read(['giang_vien_id'])) == 2
assert report.with_user(first.user_id).read(['ten_tep'])
denied(AccessError, lambda: report.with_user(first.user_id).action_can_sua())

photo_new = env['quanly.hinhanhdetai'].with_user(student).new({})
assert not photo_new.ui_owner
photo_new.de_tai_id = topic
assert photo_new.ui_owner, 'UI permissions must update after selecting a thesis'
photo = env['quanly.hinhanhdetai'].with_user(student).create({
    'de_tai_id': topic.id, 'ten_hinh': 'Audit image', 'url': 'https://example.com/image.png',
})
denied(UserError, lambda: photo.write({'de_tai_id': topic.id}))
assert photo.with_user(first.user_id).read(['ten_hinh'])

notice = env['quanly.thongbao'].with_user(manager).create({
    'dot_do_an_id': batch.id, 'tieu_de': 'Actor audit notice', 'noi_dung': '<p>Audit</p>',
})
recipients = notice.nguoi_nhan_ids.mapped('nguoi_nhan_id')
assert set((student | supervisor.user_id | first.user_id | second.user_id).ids) <= set(recipients.ids)
assert not notice.with_user(manager).ui_can_mark_read
assert notice.with_user(supervisor.user_id).ui_can_mark_read
notice.with_user(supervisor.user_id).action_danh_dau_da_doc()
assert not notice.with_user(supervisor.user_id).ui_can_mark_read
denied(UserError, lambda: notice.write({'nguoi_gui_id': first.user_id.id}))
message = env['quanly.tinnhan'].with_user(student).create({'de_tai_id': topic.id, 'noi_dung': 'Audit'})
assert not message.with_user(student).ui_can_mark_read
assert not message.with_user(manager).ui_can_mark_read
assert message.with_user(supervisor.user_id).ui_can_mark_read
message.with_user(supervisor.user_id).action_danh_dau_da_doc()
assert not message.with_user(supervisor.user_id).ui_can_mark_read
denied(UserError, lambda: message.with_user(manager).write({'nguoi_gui_id': first.user_id.id}))

council.action_chot_lich()
batch.action_bat_dau_bao_ve()
council.action_bat_dau_cham()
for index, lecturer in enumerate((first, second)):
    paper = topic.sudo().phieu_cham_diem_ids.filtered(lambda p: p.giang_vien_id == lecturer).with_user(lecturer.user_id)
    paper.write({'diem_bao_cao': 9, 'diem_do_an': 9})
    paper.action_xac_nhan_diem()
    assert not paper.ui_reviewer
    if index == 0:
        assert topic.trang_thai == 'cho_bao_ve'
        denied(UserError, lambda: paper.write({'diem_do_an': 7}))
        denied(UserError, lambda: paper.write({'trang_thai': 'chua_cham'}))
        denied(UserError, lambda: paper.with_user(manager).unlink())
assert topic.trang_thai == 'da_bao_ve' and topic.diem_tong_ket == 8.7
for user in (student, supervisor.user_id, first.user_id, manager):
    records = (topic, council, photo, report)
    for rec in records:
        served = rec.with_user(user).read()
        assert served
topic.with_user(student).write({'link_github': 'https://example.com/source'})
topic.action_luu_chieu()
assert not photo.with_user(student).ui_owner
assert not topic.with_user(supervisor.user_id).ui_supervisor
council.action_hoan_thanh()
batch.action_ket_thuc()
assert not batch.ui_manager and not council.ui_manager and not registration.with_user(manager).ui_manager
print(f'PASS: topic selection, assignment, and existing role workflows; {checks} invalid actions rejected')
