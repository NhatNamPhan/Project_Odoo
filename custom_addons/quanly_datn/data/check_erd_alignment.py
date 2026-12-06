"""Check migration and ERD invariants on a copy. No commit; fixtures roll back."""

from odoo.addons.quanly_datn.data.test_workflow_support import submitted_report
import base64
import io
from PIL import Image
from psycopg2.errors import ForeignKeyViolation, NotNullViolation, UniqueViolation
from odoo.exceptions import AccessError, ValidationError
from odoo.addons.quanly_datn.data.test_dataset_support import actor_code

assert env.cr.dbname != 'datn_db', 'Use a database copy for ERD checks.'
manager = env.ref('base.user_admin')
student_model = env['quanly.sinhvien'].with_user(manager)
teacher = env['quanly.giangvien'].search([('ma_gv', '=', actor_code(env, 'teacher'))], limit=1)
assert teacher


def denied(error, operation):
    try:
        with env.cr.savepoint():
            operation()
            env.flush_all()
    except error:
        return
    raise AssertionError('Expected ' + str(error))


assert not env['quanly.detai'].search_count([('ngan_hang_de_tai_id', '=', False)])
for model in ('quanly.sinhvien', 'quanly.giangvien'):
    assert not env[model].search_count([('user_id', '=', False)])
    for profile in env[model].search([]):
        assert profile.email == profile.user_id.email
        assert profile.ho_ten == profile.user_id.name
        assert profile.sdt == profile.user_id.phone
old = env.ref('quanly_datn_test.topic_defense_ktpm_05', raise_if_not_found=False) or env.ref('quanly_datn.sample_topic_01', raise_if_not_found=False) or env['quanly.detai'].search([('ma_de_tai', '=', 'DT2026_01')], limit=1)
assert old.diem_tong_ket == 9.39 and old.da_khoa_diem
assert old.ngan_hang_de_tai_id.ten_de_tai == old.ten_de_tai
assert old.ngan_hang_de_tai_id.trang_thai == 'da_chon'
for report in env['quanly.baocao'].search([]):
    assert report.url_tep and f'id={report.id}&' in report.url_tep
    assert report.with_context(bin_size=True).file_bao_cao
print('PASS: migrated references, account contacts, report URLs; existing grade 9.39 and lock preserved')

classroom = env['quanly.lopsinhhoat'].search([('chuyen_nganh_id', '=', teacher.chuyen_nganh_id.id)], limit=1)
student = student_model.create({
    'ma_sv': 'TEST_ERD_STUDENT', 'ho_ten': 'ERD account test',
    'email': 'erd.student@example.test', 'sdt': '0901000000', 'lop_sinh_hoat_id': classroom.id,
})
account = student.user_id
assert account.login == student.ma_sv and account.datn_role == 'sinh_vien'
assert account.email == student.email and account.phone == student.sdt
denied(ValidationError, lambda: student.write({'user_id': False}))
denied(NotNullViolation, lambda: env.cr.execute('UPDATE quanly_sinhvien SET user_id=NULL WHERE id=%s', [student.id]))
denied(ForeignKeyViolation, lambda: env.cr.execute('DELETE FROM res_users WHERE id=%s', [account.id]))
denied(ValidationError, lambda: student.write({'user_id': teacher.user_id.id}))
denied(ValidationError, lambda: account.write({'groups_id': [(4, env.ref('quanly_datn.group_datn_giang_vien').id)]}))
denied(ValidationError, lambda: account.write({'groups_id': [(3, env.ref('quanly_datn.group_datn_sinh_vien').id)]}))
denied(ValidationError, lambda: account.write({'email': '  '}))
denied(AccessError, lambda: account.write({'datn_email_key': False}))
denied(AccessError, lambda: account.write({'datn_role': 'bcn'}))
denied((UniqueViolation, ValidationError), lambda: teacher.user_id.write({'email': '  ERD.STUDENT@EXAMPLE.TEST  '}))
student.with_user(account).write({'sdt': '0902000000'})
assert account.phone == '0902000000'
account.write({'email': 'erd.changed@example.test', 'name': 'Updated ERD account', 'phone': '0903000000'})
assert student.email == account.email and student.ho_ten == account.name and student.sdt == account.phone
assert account.datn_email_key == 'erd.changed@example.test'
account.partner_id.write({'email': 'erd.partner@example.test', 'phone': '0904000000'})
assert student.email == account.email == 'erd.partner@example.test' and student.sdt == account.phone == '0904000000'
denied(ValidationError, lambda: account.partner_id.write({'email': False}))
assert manager.datn_role == 'bcn' and teacher.user_id.datn_role == 'giang_vien'
print('PASS: required account, exclusive student role, unique normalized email, contact synchronization')

batch = env['quanly.dotdoan'].with_user(manager).create({
    'ten_dot': 'ERD alignment test', 'nien_khoa': '2026',
})
row = env['quanly.dangky'].with_user(manager).create({'dot_do_an_id': batch.id, 'sinh_vien_id': student.id})
batch.action_mo_dang_ky()
denied(ValidationError, lambda: env['quanly.detai'].with_user(manager).create({
    'ten_de_tai': 'Missing source',
    'dang_ky_id': row.id, 'giang_vien_huong_dan_id': teacher.id,
}))
proposal = env['quanly.nganhangdetai'].with_user(teacher.user_id).create({
    'dot_do_an_id': batch.id, 'ten_de_tai': 'ERD source test',
})
proposal.with_user(manager).action_duyet()
proposal.with_user(account).action_chon_de_tai()
topic = env['quanly.detai'].with_user(manager).with_context(**row.action_giao_de_tai()['context']).create({

})
assert topic.ngan_hang_de_tai_id == proposal and topic.giang_vien_huong_dan_id == teacher
batch.action_bat_dau_thuc_hien()
denied(ValidationError, lambda: topic.write({'ngan_hang_de_tai_id': False}))
denied(NotNullViolation, lambda: env.cr.execute('UPDATE quanly_detai SET ngan_hang_de_tai_id=NULL WHERE id=%s', [topic.id]))
denied(ForeignKeyViolation, lambda: env.cr.execute('DELETE FROM quanly_nganhangdetai WHERE id=%s', [proposal.id]))
period = env['quanly.dotbaocao'].with_user(manager).create({
    'dot_do_an_id': batch.id, 'ten_dot_bao_cao': 'Progress', 'han_nop': '2026-12-10',
})
report_values = {'de_tai_id': topic.id, 'dot_bao_cao_id': period.id, 'ten_tep': 'erd.txt'}
denied(ValidationError, lambda: submitted_report(env['quanly.baocao'].with_user(account).create(report_values)))
report = submitted_report(env['quanly.baocao'].with_user(account).create(dict(report_values, file_bao_cao=base64.b64encode(b'ERD report'))))
assert f'id={report.id}&' in report.url_tep and 'field=file_bao_cao' in report.url_tep

denied(ValidationError, lambda: env['quanly.hinhanhdetai'].with_user(account).create({'de_tai_id': topic.id, 'ten_hinh': 'Empty'}))
buffer = io.BytesIO()
Image.new('RGB', (2, 2), 'white').save(buffer, format='PNG')
image = env['quanly.hinhanhdetai'].with_user(account).create({
    'de_tai_id': topic.id, 'ten_hinh': 'Uploaded product', 'hinh_anh': base64.b64encode(buffer.getvalue()),
})
assert image.url and 'field=hinh_anh' in image.url
denied(ValidationError, lambda: image.write({'hinh_anh': False}))
notice = env['quanly.thongbao'].with_user(manager).create({
    'dot_do_an_id': batch.id, 'tieu_de': 'ERD file test', 'noi_dung': '<p>Test</p>',
})
files = env['quanly.tepthongbao'].with_user(manager)
denied(ValidationError, lambda: files.create({'thong_bao_id': notice.id, 'ten_tep': 'Empty'}))
attachment = files.create({'thong_bao_id': notice.id, 'ten_tep': 'erd.txt', 'file_dinh_kem': base64.b64encode(b'ERD attachment')})
assert attachment.url_tep and 'field=file_dinh_kem' in attachment.url_tep
denied(ValidationError, lambda: attachment.write({'file_dinh_kem': False}))
print('PASS: mandatory approved source, protected FKs, report download URLs, no empty images or notice files')
