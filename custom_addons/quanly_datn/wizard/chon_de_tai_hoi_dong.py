from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError


class ChonDeTaiHoiDong(models.TransientModel):
    _name = 'quanly.chon.detai.hoidong'
    _description = 'Chọn đề tài đã đủ điều kiện vào hội đồng'

    hoi_dong_id = fields.Many2one('quanly.hoidong', string='Hội đồng', required=True, readonly=True)
    dot_do_an_id = fields.Many2one(related='hoi_dong_id.dot_do_an_id', string='Đợt đồ án')
    chuyen_nganh_id = fields.Many2one(related='hoi_dong_id.chuyen_nganh_id', string='Chuyên ngành')
    de_tai_ids = fields.Many2many('quanly.detai', relation='quanly_chon_detai_hoidong_rel', string='Đề tài được chọn', required=True)
    de_tai_hop_le_ids = fields.Many2many('quanly.detai', compute='_compute_de_tai_hop_le')

    @api.depends('hoi_dong_id', 'hoi_dong_id.dot_do_an_id', 'hoi_dong_id.chuyen_nganh_id', 'hoi_dong_id.de_tai_ids')
    def _compute_de_tai_hop_le(self):
        for wizard in self:
            wizard.de_tai_hop_le_ids = self.env['quanly.detai'].search(wizard.hoi_dong_id._eligible_topic_domain()) if wizard.hoi_dong_id else False

    def action_them(self):
        self.ensure_one()
        self.check_access('read')
        if not self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem'):
            raise AccessError(_('Chỉ Ban Chủ nhiệm Khoa được phân đề tài vào hội đồng.'))
        council = self.hoi_dong_id
        council.check_access('write')
        # Recheck after locking: another session may have closed this council or
        # assigned one of the selected topics since the picker was opened.
        self.env.cr.execute('SELECT id FROM quanly_hoidong WHERE id=%s FOR UPDATE', [council.id])
        council.invalidate_recordset(['trang_thai', 'dot_do_an_id', 'chuyen_nganh_id'])
        council.dot_do_an_id._check_open()
        if council.trang_thai != 'du_thao':
            raise UserError(_('Hội đồng đã chốt lịch, không thể thêm đề tài.'))
        topics = self.de_tai_ids.exists()
        if not topics:
            raise UserError(_('Hãy chọn ít nhất một đề tài đủ điều kiện bảo vệ.'))
        topics.check_access('write')
        self.env.cr.execute('SELECT id FROM quanly_detai WHERE id IN %s ORDER BY id FOR UPDATE', [tuple(sorted(topics.ids))])
        topics.invalidate_recordset(['hoi_dong_id', 'trang_thai', 'gvhd_da_duyet', 'da_khoa_diem', 'dot_do_an_id', 'sinh_vien_id'])
        valid = self.env['quanly.detai'].search(council._eligible_topic_domain() + [('id', 'in', topics.ids)])
        invalid = topics - valid
        if invalid:
            raise UserError(_(
                'Không thể phân các đề tài: %s. Đề tài phải cùng đợt/chuyên ngành, được GVHD xác nhận đủ điều kiện và chưa có hội đồng. Hãy mở lại danh sách để chọn.',
                ', '.join(invalid.mapped('ma_de_tai')),
            ))
        topics._check_bao_cao_dat()
        topics.write({'hoi_dong_id': council.id})
        return {'type': 'ir.actions.act_window_close'}
