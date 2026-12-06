import logging
from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    # Existing uploads remain submitted. Only new uploads start as private drafts.
    cr.execute("""UPDATE quanly_baocao SET bat_dau_duyet_luc=COALESCE(write_date,ngay_nop)
                  WHERE bat_dau_duyet_luc IS NULL AND trang_thai != 'nhap'
                  AND (trang_thai IN ('dat','can_sua','khong_dat') OR COALESCE(phan_hoi_gvhd,'') != '')""")
    home = env.ref('quanly_datn.action_workspace')
    users = env['res.users'].with_context(active_test=False).search([('datn_role','in',('bcn','giang_vien','sinh_vien'))])
    users.write({'action_id':home.id})
    users.filtered(lambda user:not user.tz).write({'tz':'Asia/Ho_Chi_Minh'})
    _logger.info('Workspace migration preserved existing submissions and assigned role-based home to %s DATN users',len(users))
