from odoo import SUPERUSER_ID, api
from odoo.addons.quanly_datn.erd import install_erd


def migrate(cr, version):
    install_erd(api.Environment(cr, SUPERUSER_ID, {}))
