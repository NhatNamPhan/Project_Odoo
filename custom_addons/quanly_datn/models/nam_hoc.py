from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class NamHoc(models.Model):
    _name = 'quanly.namhoc'
    _description = 'Năm học'
    _table = 'namhoc'
    _rec_name = 'ten_nam_hoc'
    _order = 'nam_bat_dau desc'

    nam_bat_dau = fields.Integer('Năm bắt đầu', required=True)
    nam_ket_thuc = fields.Integer('Năm kết thúc', required=True)
    ten_nam_hoc = fields.Char('Năm học', compute='_compute_name', store=True, precompute=True)
    _sql_constraints = [
        ('year_unique', 'unique(nam_bat_dau)', 'Năm học này đã có trong danh mục.'),
        ('year_range', 'CHECK(nam_bat_dau BETWEEN 1000 AND 9998 AND nam_ket_thuc = nam_bat_dau + 1)',
         'Năm học phải gồm hai năm liên tiếp, ví dụ 2026 - 2027.'),
    ]

    @api.depends('nam_bat_dau', 'nam_ket_thuc')
    def _compute_name(self):
        for year in self:
            year.ten_nam_hoc = f'{year.nam_bat_dau} - {year.nam_ket_thuc}'

    @api.onchange('nam_bat_dau')
    def _onchange_start(self):
        self.nam_ket_thuc = self.nam_bat_dau + 1 if self.nam_bat_dau else False

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [dict(vals) for vals in vals_list]
        for vals in vals_list:
            vals.pop('ten_nam_hoc', None)
            try:
                start = int(vals.get('nam_bat_dau') or 0)
                end = int(vals.setdefault('nam_ket_thuc', start + 1))
            except (TypeError, ValueError):
                raise ValidationError(_('Hãy nhập năm học bằng bốn chữ số.'))
            if not 1000 <= start <= 9998 or end != start + 1:
                raise ValidationError(_('Năm kết thúc phải liền sau năm bắt đầu.'))
        return super().create(vals_list)

    def write(self, vals):
        if 'ten_nam_hoc' in vals:
            raise ValidationError(_('Tên năm học được tạo tự động.'))
        if set(vals) & {'nam_bat_dau', 'nam_ket_thuc'}:
            if self.env['quanly.dotdoan'].sudo().search_count([('nam_hoc_id', 'in', self.ids)]):
                raise UserError(_('Năm học đã có đợt đồ án. Hãy tạo năm học mới.'))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _check_in_use(self):
        if self.env['quanly.dotdoan'].sudo().search_count([('nam_hoc_id', 'in', self.ids)]):
            raise UserError(_('Không thể xóa năm học đã có đợt đồ án.'))
