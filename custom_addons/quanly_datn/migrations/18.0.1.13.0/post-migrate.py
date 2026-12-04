"""Initialize counters without renaming any existing business identifier."""
import re
from datetime import date
from odoo import SUPERUSER_ID, api, fields


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    year_now = fields.Date.context_today(env['quanly.dotdoan']).year
    for model_name, field_name, prefix, xmlid in (
        ('quanly.dotdoan', 'ma_dot', 'DOT', 'seq_dotdoan'),
        ('quanly.detai', 'ma_de_tai', 'DT', 'seq_detai'),
        ('quanly.hoidong', 'ma_hoi_dong', 'HD', 'seq_hoidong'),
    ):
        sequence = env.ref('quanly_datn.' + xmlid)
        maximum = {year_now: 0}
        for code in env[model_name].search([]).mapped(field_name):
            match = re.fullmatch(prefix + r'-(\d{4})-(\d+)', code or '')
            if match and 1 <= int(match[1]) <= 9999:
                year, number = int(match[1]), int(match[2])
                maximum[year] = max(maximum.get(year, 0), number)
        for year, number in maximum.items():
            period = env['ir.sequence.date_range'].search([
                ('sequence_id', '=', sequence.id),
                ('date_from', '<=', date(year, 1, 1)), ('date_to', '>=', date(year, 12, 31)),
            ], limit=1)
            if not period:
                period = sequence._create_date_range_seq(date(year, 1, 1))
            if period.number_next_actual <= number:
                period.write({'number_next': number + 1})
