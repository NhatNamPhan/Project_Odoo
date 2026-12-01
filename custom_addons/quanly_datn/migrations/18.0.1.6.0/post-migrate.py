from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    env['quanly.nganhangdetai'].search([])._sync_selection_state()
