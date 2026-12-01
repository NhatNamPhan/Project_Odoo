from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    users = env['res.users'].with_context(active_test=False).search([])
    env.add_to_compute(users._fields['datn_role'], users)
    users._recompute_recordset(['datn_role', 'datn_email_key'])
    users._check_datn_identity()
    for model in ('quanly.sinhvien', 'quanly.giangvien'):
        env[model].search([])._datn_sync_contact_from_user()
    reports = env['quanly.baocao'].search([])
    env.add_to_compute(reports._fields['url_tep'], reports)
    reports._recompute_recordset(['url_tep'])
    env['quanly.hinhanhdetai'].search([])._sync_image_url()
    env['quanly.tepthongbao'].search([])._sync_file_url()
    env.flush_all()
