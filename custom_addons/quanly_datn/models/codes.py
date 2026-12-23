from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


CODE_PLACEHOLDER = 'Tự động khi lưu'


class FixedCodes(models.AbstractModel):
    _name = 'quanly.fixed.codes'
    _description = 'Mã định danh không đổi sau khi lưu'
    _datn_fixed_code_fields = ()

    def write(self, vals):
        self.check_access('write')
        for name in set(vals).intersection(self._datn_fixed_code_fields):
            field = self._fields[name]
            value = field.convert_to_cache(vals[name], self)
            if any(rec[name] != value for rec in self):
                raise ValidationError(_('Không thể thay đổi %(label)s sau khi lưu.', label=field.string))
        return super().write(vals)


class AutoCode(models.AbstractModel):
    _name = 'quanly.auto.code'
    _inherit = 'quanly.fixed.codes'
    _description = 'Sinh mã nội bộ khi lưu bằng bộ đếm Odoo'
    _datn_auto_code_field = None
    _datn_code_sequence_xmlid = None

    @api.model
    def default_get(self, field_names):
        values = super().default_get(field_names)
        if self._datn_auto_code_field in field_names:
            values[self._datn_auto_code_field] = _(CODE_PLACEHOLDER)
        return values

    @api.model
    def _next_datn_code(self, vals):
        sequence = self.env.ref(self._datn_code_sequence_xmlid, raise_if_not_found=False)
        if not sequence:
            raise UserError(_('Chưa cấu hình bộ đếm mã. Vui lòng cập nhật module Quản Lý Đồ Án.'))
        day = fields.Date.context_today(self)
        sequence = sequence.sudo().with_context(ir_sequence_date=day)
        if not self.env['ir.sequence.date_range'].sudo().search_count([
            ('sequence_id', '=', sequence.id), ('date_from', '<=', day), ('date_to', '>=', day),
        ]):
            # Serialize only the first allocation of a year. Odoo retries a concurrent
            # transaction with a fresh snapshot; subsequent saves use PostgreSQL nextval.
            self.env.cr.execute('UPDATE ir_sequence SET write_date=write_date WHERE id=%s', [sequence.id])
            sequence._create_date_range_seq(day)
        for attempt in range(100):
            code = sequence.next_by_id(sequence_date=day)
            if code and not self.sudo().search_count([(self._datn_auto_code_field, '=', code)]):
                return code
        raise UserError(_('Bộ đếm mã đang trùng dữ liệu đã có. Cần kiểm tra cấu hình bộ đếm.'))

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access('create')
        field_name = self._datn_auto_code_field
        for vals in vals_list:
            if vals.get(field_name) not in (None, False, '', CODE_PLACEHOLDER, _(CODE_PLACEHOLDER)):
                raise ValidationError(_('%(label)s do hệ thống tự sinh khi lưu, không được nhập tay.', label=self._fields[field_name].string))
        values = [dict(vals, **{field_name: self._next_datn_code(vals)}) for vals in vals_list]
        return super().create(values)
