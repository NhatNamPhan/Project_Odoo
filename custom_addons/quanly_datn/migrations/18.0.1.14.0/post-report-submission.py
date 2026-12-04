"""Repair only an untouched defense phase opened before reports/eligibility.

Keep enrollments, choices, official topics and report plans. Never rewind a
scheduled council, an eligibility decision, a score (including entered zero),
or a finalized record. No test accounts or demo records are created here.
"""
import logging
from odoo import SUPERUSER_ID, api
from odoo.addons.quanly_datn.models.dot_do_an import DotDoAn

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    admin = env.ref('base.user_admin')
    for batch in env['quanly.dotdoan'].search([('trang_thai', '=', 'dang_bao_ve')]):
        topics = env['quanly.detai'].search([('dot_do_an_id', '=', batch.id)])
        if not topics or batch.hoi_dong_ids:
            continue
        if any(topic.trang_thai != 'dang_thuc_hien' or topic.gvhd_da_duyet
               or topic.diem_gvhd_da_nhap or topic.diem_gvhd or topic.da_khoa_diem
               or topic.phieu_cham_diem_ids for topic in topics):
            continue
        # Maintenance migration only; public transitions remain forward-only.
        super(DotDoAn, batch.with_user(admin)).write({'trang_thai': 'dang_thuc_hien'})
        periods = env['quanly.dotbaocao'].with_user(admin).search([('dot_do_an_id', '=', batch.id)])
        periods._notify_report_periods()
        _logger.info('Restored premature defense batch %s to execution; preserved %s topics and announced %s report periods', batch.ma_dot, len(topics), len(periods))
