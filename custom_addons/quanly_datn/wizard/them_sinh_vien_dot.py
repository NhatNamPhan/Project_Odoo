from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError


class ThemSinhVienDot(models.TransientModel):
    _name = 'quanly.them.sinhvien.dot'
    _description = 'Thêm sinh viên từ danh sách học phần'

    dot_do_an_id = fields.Many2one('quanly.dotdoan', string='Đợt đồ án', required=True, readonly=True)
    sinh_vien_ids = fields.Many2many(
        'quanly.sinhvien', relation='quanly_them_sinh_vien_dot_rel',
        string='Sinh viên trong danh sách học phần', required=True,
    )
    da_co_sinh_vien_ids = fields.Many2many('quanly.sinhvien', compute='_compute_da_co_sinh_vien_ids')

    @api.depends('dot_do_an_id.dang_ky_ids.sinh_vien_id')
    def _compute_da_co_sinh_vien_ids(self):
        for wizard in self:
            wizard.da_co_sinh_vien_ids = wizard.dot_do_an_id.dang_ky_ids.sinh_vien_id

    def action_them(self):
        self.ensure_one()
        self.check_access('read')
        if not self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem'):
            raise AccessError(_('Chỉ Ban Chủ nhiệm Khoa được thêm sinh viên.'))
        students = self.sinh_vien_ids - self.da_co_sinh_vien_ids
        if not students:
            raise UserError(_('Sinh viên đã có trong danh sách của đợt.'))
        self.env['quanly.dangky'].create([
            {'dot_do_an_id': self.dot_do_an_id.id, 'sinh_vien_id': student.id}
            for student in students
        ])
        return {'type': 'ir.actions.act_window_close'}
