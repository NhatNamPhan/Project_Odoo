from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    pending_rows = env['quanly.dangky'].search([
        ('trang_thai', '=', 'da_duyet'),
        ('dot_do_an_id.trang_thai', '=', 'dang_dang_ky'),
        ('de_tai_ids', '=', False), ('de_tai_chon_id', '=', False),
    ])
    for row in pending_rows:
        proposals = env['quanly.nganhangdetai'].search([
            ('loai_de_tai', '=', 'sv_de_xuat'),
            ('dot_do_an_id', '=', row.dot_do_an_id.id),
            ('sinh_vien_de_xuat_id', '=', row.sinh_vien_id.id),
            ('chuyen_nganh_id', '=', row.sinh_vien_id.chuyen_nganh_id.id),
            ('trang_thai', 'in', ('cho_duyet', 'da_duyet')),
        ], limit=2)
        if len(proposals) == 1:
            row._set_topic_choice(proposals)
