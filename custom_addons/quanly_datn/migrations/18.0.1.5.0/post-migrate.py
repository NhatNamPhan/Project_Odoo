import logging

from odoo import SUPERUSER_ID, api
from odoo.exceptions import UserError, ValidationError


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    topics = env['quanly.detai'].search([('trang_thai', '=', 'cho_bao_ve'), ('gvhd_da_duyet', '=', True)])
    for topic in topics:
        members = topic.hoi_dong_id.thanh_vien_ids
        graded = topic.phieu_cham_diem_ids.filtered(lambda p: p.trang_thai == 'da_cham').mapped('hoi_dong_giang_vien_id')
        if not topic.diem_gvhd_da_nhap or not members or members - graded:
            continue
        # Reconcile only confirmed historical defenses. A complete set of
        # signed score sheets is evidence of grading; never invent grades.
        try:
            with cr.savepoint():
                topic._check_bao_cao_dat()
                if topic.dot_do_an_id.trang_thai == 'dang_thuc_hien':
                    topic.dot_do_an_id.action_bat_dau_bao_ve()
                if topic.hoi_dong_id.trang_thai == 'da_chot_lich':
                    topic.hoi_dong_id.action_bat_dau_cham()
                topic._try_finish_defense()
        except (UserError, ValidationError):
            logging.getLogger(__name__).warning('Could not reconcile defense %s; requires review', topic.ma_de_tai, exc_info=True)
    all_topics = env['quanly.detai'].search([])
    for name in ('diem_bao_cao_tb', 'diem_do_an_tb', 'diem_tong_ket', 'xep_loai'):
        env.add_to_compute(all_topics._fields[name], all_topics)
    all_topics._recompute_recordset()
