"""Run on a disposable copy. Rows roll back; PostgreSQL sequence numbers do not."""
import re
import runpy
from datetime import date
from unittest.mock import patch
from lxml import etree
from odoo import fields
from odoo.exceptions import ValidationError
from odoo.addons.quanly_datn.data.test_dataset_support import actor_code
from odoo.tools.safe_eval import safe_eval

assert env.cr.dbname != 'datn_db', 'Code allocation tests need a database copy.'
admin = env.ref('base.user_admin')
today = fields.Date.context_today(env['quanly.dotdoan'])
configs = [
    ('quanly.dotdoan', 'ma_dot', 'DOT', 'seq_dotdoan', 'view_dotdoan_form'),
    ('quanly.detai', 'ma_de_tai', 'DT', 'seq_detai', 'view_detai_form'),
    ('quanly.hoidong', 'ma_hoi_dong', 'HD', 'seq_hoidong', 'view_hoidong_form'),
]
legacy = {model: {r.id: r[field] for r in env[model].search([])} for model, field, *_ in configs}


def denied(operation):
    try:
        with env.cr.savepoint():
            operation()
            env.flush_all()
    except ValidationError:
        return
    raise AssertionError('Expected immutable/generated code rejection')


def counter(sequence_xmlid):
    period = env['ir.sequence.date_range'].search([
        ('sequence_id', '=', env.ref('quanly_datn.' + sequence_xmlid).id),
        ('date_from', '<=', today), ('date_to', '>=', today),
    ], limit=1)
    period.invalidate_recordset(['number_next_actual'])
    return period.number_next_actual


def code_matches(record, field, prefix, year=today.year):
    assert re.fullmatch(prefix + '-' + str(year) + r'-\d{4,}', record[field]), record[field]


for model, field, prefix, sequence_xmlid, view in configs:
    target = env[model].with_user(admin)
    before = counter(sequence_xmlid)
    for _ in range(3):
        assert target.with_context(**{'default_' + field: 'FORGED'}).default_get([field])[field] == 'Tự động khi lưu'
    assert counter(sequence_xmlid) == before
    arch = etree.fromstring(target.get_view(env.ref('quanly_datn.' + view).id, 'form')['arch'])
    assert all(n.get('readonly') in ('1', 'True') for n in arch.xpath(".//field[@name='" + field + "']"))
    assert target._fields[field].copy is False and target._fields[field].readonly

batches = env['quanly.dotdoan'].with_user(admin)
values = {'ten_dot': 'Automatic code test', 'nien_khoa': '2026', 'ma_hoc_phan': 'SCHOOL_HP_01'}
before = counter('seq_dotdoan')
denied(lambda: batches.create(dict(values, ma_dot='MY_MANUAL_CODE')))
assert counter('seq_dotdoan') == before
batch = batches.with_context(default_ma_dot='FORGED', ir_sequence_date='2050-01-01').create(values)
code_matches(batch, 'ma_dot', 'DOT')
others = batches.create([dict(values, ten_dot='Bulk A'), dict(values, ten_dot='Bulk B')])
copied = batch.copy()
assert len(set((batch | others | copied).mapped('ma_dot'))) == 4
denied(lambda: batch.write({'ma_dot': 'CHANGED'}))
denied(lambda: batch.copy({'ma_dot': 'FORGED_COPY'}))
denied(lambda: batch.write({'ma_hoc_phan': 'OTHER_HP'}))
batch.write({'ma_dot': batch.ma_dot, 'ten_dot': 'Updated title'})
assert batch.ten_dot == 'Updated title'

teacher = env['quanly.giangvien'].search([('ma_gv', '=', actor_code(env, 'teacher'))], limit=1)
room = env['quanly.lopsinhhoat'].search([('chuyen_nganh_id', '=', teacher.chuyen_nganh_id.id)], limit=1)
student = env['quanly.sinhvien'].with_user(admin).create({
    'ma_sv': 'SCHOOL_CODE_TEST', 'ho_ten': 'School account test',
    'email': 'school.code.test@example.test', 'lop_sinh_hoat_id': room.id,
})
account_login = student.user_id.login
for record, field in ((student, 'ma_sv'), (teacher, 'ma_gv'), (room, 'ma_lop'), (room.chuyen_nganh_id, 'ma_chuyen_nganh')):
    before = record[field]
    denied(lambda record=record, field=field: record.with_user(admin).write({field: 'REPLACED_CODE'}))
    assert record[field] == before
denied(lambda: student.user_id.sudo().write({'login': 'REPLACED_LOGIN'}))
denied(lambda: teacher.user_id.sudo().write({'login': 'REPLACED_LOGIN'}))
assert student.user_id.login == account_login == student.ma_sv

for model, field, view in (
    ('quanly.sinhvien', 'ma_sv', 'view_sinhvien_form'),
    ('quanly.giangvien', 'ma_gv', 'view_giangvien_form'),
    ('quanly.lopsinhhoat', 'ma_lop', 'view_lopsinhhoat_form'),
    ('quanly.chuyennganh', 'ma_chuyen_nganh', 'view_chuyennganh_form'),
    ('quanly.dotdoan', 'ma_hoc_phan', 'view_dotdoan_form'),
):
    arch = etree.fromstring(env[model].with_user(admin).get_view(env.ref('quanly_datn.' + view).id, 'form')['arch'])
    node = arch.xpath(".//field[@name='" + field + "']")[0]
    assert not safe_eval(node.get('readonly', 'False'), {'ui_manager': True, 'id': False})
    assert safe_eval(node.get('readonly', 'False'), {'ui_manager': True, 'id': 123})
print('PASS: New does not consume codes; create/bulk/copy generate unique codes; all school codes and linked logins stay fixed')

row = env['quanly.dangky'].with_user(admin).create({'dot_do_an_id': batch.id, 'sinh_vien_id': student.id})
batch.action_mo_dang_ky()
proposal = env['quanly.nganhangdetai'].with_user(teacher.user_id).create({'dot_do_an_id': batch.id, 'ten_de_tai': 'Automatic topic'})
proposal.with_user(admin).action_duyet()
proposal.with_user(student.user_id).action_chon_de_tai()
topics = env['quanly.detai'].with_user(admin).with_context(**row.action_giao_de_tai()['context'])
denied(lambda: topics.create({'ma_de_tai': 'MANUAL_TOPIC'}))
topic = topics.create({})
code_matches(topic, 'ma_de_tai', 'DT')
denied(lambda: topic.write({'ma_de_tai': 'EDITED_TOPIC'}))
councils = env['quanly.hoidong'].with_user(admin)
council_values = {'dot_do_an_id': batch.id, 'chuyen_nganh_id': student.chuyen_nganh_id.id,
                  'ten_hoi_dong': 'Automatic council', 'thoi_gian_bao_ve': '2026-12-10 01:00:00', 'dia_diem': 'Room'}
denied(lambda: councils.create(dict(council_values, ma_hoi_dong='MANUAL_COUNCIL')))
council = councils.create(council_values)
code_matches(council, 'ma_hoi_dong', 'HD')
denied(lambda: council.write({'ma_hoi_dong': 'EDITED_COUNCIL'}))
assert council.copy().ma_hoi_dong != council.ma_hoi_dong

future = today.year + 1
with patch('odoo.fields.Date.context_today', return_value=date(future, 1, 1)):
    future_rows = batches.create([dict(values, ten_dot='Next year A'), dict(values, ten_dot='Next year B')])
    assert future_rows[0].ma_dot == f'DOT-{future}-0001'
    assert future_rows[1].ma_dot == f'DOT-{future}-0002'
print('PASS: official topic/council codes are automatic, immutable, and counters reset independently each year')

# Existing codes resembling the new format must not collide after an upgrade.
env.cr.execute('UPDATE quanly_dotdoan SET ma_dot=%s WHERE id=%s', [f'DOT-{today.year}-9000', copied.id])
copied.invalidate_recordset(['ma_dot'])
migrate = runpy.run_path('/mnt/extra-addons/quanly_datn/migrations/18.0.1.13.0/post-migrate.py')['migrate']
migrate(env.cr, '18.0.1.12.0')
assert batches.create(dict(values, ten_dot='After migration')).ma_dot == f'DOT-{today.year}-9001'
next_number = counter('seq_dotdoan')
migrate(env.cr, '18.0.1.12.0')
assert counter('seq_dotdoan') == next_number
for model, field, *_ in configs:
    assert {r.id:r[field] for r in env[model].browse(list(legacy[model]))} == legacy[model]
print('PASS: upgrade aligns counters without resetting or renaming legacy codes')
