from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {'active_test': False})
    for model, code_field, other_model in (
        ('quanly.sinhvien', 'ma_sv', 'quanly.giangvien'),
        ('quanly.giangvien', 'ma_gv', 'quanly.sinhvien'),
    ):
        for profile in env[model].search([('user_id', '!=', False)]):
            profile.user_id._datn_sync_profile_login(profile[code_field], other_model)
