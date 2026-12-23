# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import AccessError, ValidationError
import secrets

class SinhVien(models.Model):
    _inherit = ['quanly.ui.permissions', 'quanly.fixed.codes']
    _name = 'quanly.sinhvien'
    _table = 'sinhvien'
    _description = 'Thông tin sinh viên'
    _rec_name = 'ho_ten'
    _datn_fixed_code_fields = ('ma_sv',)

    user_id = fields.Many2one('res.users', string='Tài khoản liên kết', required=True, ondelete='restrict')
    ma_sv = fields.Char(string='Mã số sinh viên', required=True, copy=False)
    ho_ten = fields.Char(string='Họ và tên', required=True)
    email = fields.Char(string='Email', required=True)
    sdt = fields.Char(string='Số điện thoại')
    ngay_sinh = fields.Date(string='Ngày sinh')
    lop_sinh_hoat_id = fields.Many2one('quanly.lopsinhhoat', string='Lớp sinh hoạt',
        help='Thông tin tùy chọn, có thể bổ sung sau khi tiếp nhận danh sách học phần.')
    chuyen_nganh_id = fields.Many2one(
        'quanly.chuyennganh', 
        string='Chuyên ngành', 
        related='lop_sinh_hoat_id.chuyen_nganh_id', 
        store=True, 
        readonly=True
    )
    trang_thai = fields.Selection([
        ('dang_hoc', 'Đang học'),
        ('da_tot_nghiep', 'Đã tốt nghiệp'),
        ('tam_dung', 'Tạm dừng')
    ], string='Trạng thái', default='dang_hoc')

    _sql_constraints = [
        ('ma_sv_uniq', 'unique(ma_sv)', 'Mã số sinh viên đã tồn tại!'),
        ('user_id_uniq', 'unique(user_id)', 'Tài khoản người dùng này đã gắn với một sinh viên!')
    ]

    @api.constrains('user_id')
    def _check_profile_account(self):
        self.mapped('user_id')._datn_check_profile_links()

    def _datn_sync_contact_from_user(self):
        for rec in self:
            super(SinhVien, rec).write({
                'ho_ten': rec.user_id.name, 'email': rec.user_id.email, 'sdt': rec.user_id.phone,
            })

    @api.constrains('ma_sv')
    def _check_ma_sv_uniq(self):
        for rec in self:
            duplicate = self.search([('ma_sv', '=', rec.ma_sv), ('id', '!=', rec.id)], limit=1)
            if duplicate:
                raise ValidationError(
                    _(f"Mã số sinh viên '{rec.ma_sv}' đã được cấp cho sinh viên '{duplicate.ho_ten}'. "
                      f"Vui lòng kiểm tra lại MSSV.")
                )

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access('create')
        group_sv = self.env.ref('quanly_datn.group_datn_sinh_vien', raise_if_not_found=False)
        group_internal = self.env.ref('base.group_user')
        groups = [group_internal.id]
        if group_sv:
            groups.append(group_sv.id)
        initial_password = self.env['ir.config_parameter'].sudo().get_param('quanly_datn.student_initial_password')
        import_password = self.env.context.get('datn_import_initial_password')
        if import_password:
            if not self.env.su and not self.env.user.has_group('quanly_datn.group_datn_truong_bo_mon'):
                raise AccessError(_('Chỉ Trưởng bộ môn được đặt mật khẩu ban đầu khi import.'))
            initial_password = import_password
        users = self.env['res.users'].sudo().with_context(active_test=False)

        for vals in vals_list:
            login = users._datn_login_from_code(vals.get('ma_sv') or self.env.context.get('default_ma_sv'))
            vals['ma_sv'] = login
            email = vals.get('email')
            if not email:
                email = f"{login.lower()}@sv.ute.udn.vn"
                vals['email'] = email

            if not vals.get('user_id') and not self.env.context.get('default_user_id'):
                users._datn_check_login_available(login)
                if users.search_count(['|', ('email', '=', email), ('login', '=', email)]):
                    raise ValidationError(_('Email đã có tài khoản. Hãy liên kết tài khoản hiện có trong hồ sơ.'))
                user = users.create({
                    'name': vals.get('ho_ten') or login,
                    'login': login,
                    'email': email,
                    'phone': vals.get('sdt'),
                    'password': initial_password or secrets.token_urlsafe(24),
                    'groups_id': [(6, 0, groups)],
                })
                vals['user_id'] = user.id
        records = super().create(vals_list)
        for rec in records:
            rec.user_id.sudo().write({'name': rec.ho_ten, 'email': rec.email, 'phone': rec.sdt})
            rec.user_id._datn_sync_profile_login(rec.ma_sv, 'quanly.giangvien')
        return records

    @api.model
    def _create_from_roster(self, vals, initial_password):
        self.check_access('create')
        if not self.env.su and not self.env.user.has_group('quanly_datn.group_datn_truong_bo_mon'):
            raise AccessError(_('Chỉ Trưởng bộ môn được tạo sinh viên từ danh sách học phần.'))
        return self.with_context(datn_import_initial_password=initial_password,
            no_reset_password=True, mail_create_nosubscribe=True).create(vals)

    def write(self, vals):
        if not self.env.su and not self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem') and not set(vals).issubset({'sdt'}):
            raise AccessError(_('Sinh viên chỉ được sửa số điện thoại trong hồ sơ.'))
        if 'user_id' in vals and not vals['user_id']:
            raise ValidationError(_('Hồ sơ sinh viên phải có tài khoản liên kết.'))
        if 'ma_sv' in vals:
            vals = dict(vals, ma_sv=self.env['res.users']._datn_login_from_code(vals['ma_sv']))
        res = super().write(vals)
        for rec in self:
            if rec.user_id:
                user_vals = {}
                if 'ho_ten' in vals:
                    user_vals['name'] = vals['ho_ten']
                if 'email' in vals:
                    user_vals['email'] = vals['email']
                if 'sdt' in vals:
                    user_vals['phone'] = vals['sdt']
                if user_vals:
                    rec.user_id.sudo().write(user_vals)
                if 'ma_sv' in vals or 'user_id' in vals:
                    rec.user_id._datn_sync_profile_login(rec.ma_sv, 'quanly.giangvien')
        return res

    def unlink(self):
        self.check_access('unlink')
        if not self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem'):
            raise AccessError(_('Chỉ Ban Chủ nhiệm Khoa được xóa hồ sơ sinh viên.'))
        with self.env.cr.savepoint():
            if self:
                self.env.cr.execute(
                    'UPDATE sinhvien SET write_date = write_date WHERE id IN %s',
                    [tuple(sorted(self.ids))],
                )
            registrations = self.env['quanly.dangky'].search([('sinh_vien_id', 'in', self.ids)])
            # Preflight the whole selection before removing any student's records.
            registrations._check_can_withdraw()
            proposals = self.env['quanly.nganhangdetai'].search([('sinh_vien_de_xuat_id', 'in', self.ids)])
            proposals.mapped('dot_do_an_id')._check_open()
            users = self.mapped('user_id').sudo()
            student_users = users.filtered(lambda user:
                user != self.env.user
                and user not in (self.env.ref('base.user_root'), self.env.ref('base.user_admin'))
                and user.has_group('quanly_datn.group_datn_sinh_vien')
                and not user.has_group('base.group_system')
                and not user.has_group('quanly_datn.group_datn_ban_chu_nhiem')
                and not user.has_group('quanly_datn.group_datn_giang_vien')
                and not self.env['quanly.giangvien'].sudo().search_count([('user_id', '=', user.id)])
            )
            registrations.unlink()
            proposals.exists().unlink()
            result = super().unlink()
            # Keep user references in message history, but revoke access for removed students.
            student_users.write({'active': False})
        return result


class GiangVien(models.Model):
    _inherit = ['quanly.ui.permissions', 'quanly.fixed.codes']
    _name = 'quanly.giangvien'
    _table = 'giangvien'
    _description = 'Thông tin giảng viên'
    _rec_name = 'ho_ten'
    _datn_fixed_code_fields = ('ma_gv',)

    user_id = fields.Many2one('res.users', string='Tài khoản liên kết', required=True, ondelete='restrict')
    ma_gv = fields.Char(string='Mã giảng viên', required=True, copy=False)
    ho_ten = fields.Char(string='Họ và tên', required=True)
    email = fields.Char(string='Email', required=True)
    sdt = fields.Char(string='Số điện thoại')
    chuyen_nganh_id = fields.Many2one(
        'quanly.chuyennganh',
        string='Chuyên ngành / Bộ môn',
        required=True,
        default=lambda self: self.env['quanly.chuyennganh']._default_chuyen_nganh_id(),
    )
    hoc_ham_hoc_vi = fields.Selection([
        ('cu_nhan', 'Cử nhân / Kỹ sư'),
        ('thac_si', 'Thạc sĩ'),
        ('tien_si', 'Tiến sĩ'),
        ('pho_giao_su', 'Phó Giáo sư'),
        ('giao_su', 'Giáo sư')
    ], string='Học hàm / Học vị', default='thac_si')
    mat_khau_ban_dau = fields.Char(
        string='Mật khẩu ban đầu', store=False, copy=False,
        groups='quanly_datn.group_datn_ban_chu_nhiem',
    )
    is_department_head = fields.Boolean('Trưởng bộ môn', compute='_compute_responsibilities', groups='quanly_datn.group_datn_ban_chu_nhiem')
    is_faculty_lead = fields.Boolean('Lãnh đạo khoa', compute='_compute_responsibilities', groups='quanly_datn.group_datn_ban_chu_nhiem')

    @api.depends('user_id.groups_id')
    def _compute_responsibilities(self):
        for profile in self:
            groups = profile.sudo().user_id.groups_id
            profile.is_department_head = self.env.ref('quanly_datn.group_datn_truong_bo_mon') in groups
            profile.is_faculty_lead = self.env.ref('quanly_datn.group_datn_lanh_dao_khoa') in groups

    def _toggle_responsibility(self, xmlid):
        self.ensure_one()
        self.check_access('write')
        user = self.sudo().user_id
        if (not self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem') or not user
                or user.id == self.env.uid or user.has_group('base.group_system')
                or user.has_group('quanly_datn.group_datn_ban_chu_nhiem') or not user.has_group('quanly_datn.group_datn_giang_vien')):
            raise AccessError(_('Admin chỉ được phân công cho tài khoản giảng viên khác.'))
        group = self.env.ref(xmlid)
        command = fields.Command.unlink if group in user.groups_id else fields.Command.link
        user.write({'groups_id': [command(group.id), fields.Command.link(self.env.ref('quanly_datn.group_datn_giang_vien').id)]})
        return {'type': 'ir.actions.client', 'tag': 'reload'}

    def action_toggle_head(self):
        return self._toggle_responsibility('quanly_datn.group_datn_truong_bo_mon')

    def action_toggle_lead(self):
        return self._toggle_responsibility('quanly_datn.group_datn_lanh_dao_khoa')

    is_datn_admin = fields.Boolean('Kiêm Admin', compute='_compute_admin', groups='base.group_system')

    @api.depends('user_id.groups_id')
    def _compute_admin(self):
        admins = self.env.ref('quanly_datn.group_datn_ban_chu_nhiem')
        for profile in self:
            profile.is_datn_admin = admins in profile.user_id.groups_id

    def action_toggle_manager(self):
        self.ensure_one()
        self.check_access('write')
        if not self.env.user.has_group('base.group_system') or self.user_id == self.env.user or self.user_id.has_group('base.group_system'):
            raise AccessError(_('Chỉ quản trị hệ thống được thay đổi quyền cho giảng viên khác.'))
        group = self.env.ref('quanly_datn.group_datn_ban_chu_nhiem')
        command = fields.Command.unlink(group.id) if self.is_datn_admin else fields.Command.link(group.id)
        self.user_id.write({'groups_id':[command, fields.Command.link(self.env.ref('quanly_datn.group_datn_giang_vien').id)]})

    han_muc_huong_dan = fields.Integer(string='Hạn mức hướng dẫn tối đa', default=5)

    _sql_constraints = [
        ('ma_gv_uniq', 'unique(ma_gv)', 'Mã giảng viên đã tồn tại!'),
        ('user_id_uniq', 'unique(user_id)', 'Tài khoản người dùng này đã gắn với một giảng viên!')
    ]

    @api.constrains('user_id')
    def _check_profile_account(self):
        self.mapped('user_id')._datn_check_profile_links()

    def _datn_sync_contact_from_user(self):
        for rec in self:
            super(GiangVien, rec).write({
                'ho_ten': rec.user_id.name, 'email': rec.user_id.email, 'sdt': rec.user_id.phone,
            })

    @api.constrains('ma_gv')
    def _check_ma_gv_uniq(self):
        for rec in self:
            duplicate = self.search([('ma_gv', '=', rec.ma_gv), ('id', '!=', rec.id)], limit=1)
            if duplicate:
                raise ValidationError(
                    _(f"Mã giảng viên '{rec.ma_gv}' đã được cấp cho giảng viên '{duplicate.ho_ten}'. "
                      f"Vui lòng nhập mã mới (ví dụ: GV06, GV07...) hoặc vào menu 'Hồ sơ Giảng viên' để chuyển chuyên ngành.")
                )

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access('create')
        group_gv = self.env.ref('quanly_datn.group_datn_giang_vien', raise_if_not_found=False)
        group_internal = self.env.ref('base.group_user')
        groups = [group_internal.id]
        if group_gv:
            groups.append(group_gv.id)
        users = self.env['res.users'].sudo().with_context(active_test=False)

        for vals in vals_list:
            password = vals.pop('mat_khau_ban_dau', False)
            if password and (not isinstance(password, str) or not password.strip()):
                raise ValidationError(_('Mật khẩu của giảng viên không được chỉ chứa khoảng trắng.'))
            if password and (vals.get('user_id') or self.env.context.get('default_user_id')):
                raise ValidationError(_('Không đổi mật khẩu khi liên kết tài khoản đã có.'))
            login = users._datn_login_from_code(vals.get('ma_gv') or self.env.context.get('default_ma_gv'))
            vals['ma_gv'] = login
            email = vals.get('email')
            if not email:
                email = f"gv_{login.lower()}@ute.udn.vn"
                vals['email'] = email

            if not vals.get('user_id') and not self.env.context.get('default_user_id'):
                users._datn_check_login_available(login)
                if users.search_count(['|', ('email', '=', email), ('login', '=', email)]):
                    raise ValidationError(_('Email đã có tài khoản. Hãy liên kết tài khoản hiện có trong hồ sơ.'))
                user = users.create({
                    'name': vals.get('ho_ten') or login,
                    'login': login,
                    'email': email,
                    'password': password or secrets.token_urlsafe(24),
                    'phone': vals.get('sdt'),
                    'groups_id': [(6, 0, groups)],
                })
                vals['user_id'] = user.id
        records = super().create(vals_list)
        for rec in records:
            rec.user_id.sudo().write({'name': rec.ho_ten, 'email': rec.email, 'phone': rec.sdt})
            rec.user_id._datn_sync_profile_login(rec.ma_gv, 'quanly.sinhvien')
        return records

    def write(self, vals):
        if not self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem') and not set(vals).issubset({'sdt'}):
            raise AccessError(_('Giảng viên chỉ được sửa số điện thoại trong hồ sơ.'))
        if 'user_id' in vals and not vals['user_id']:
            raise ValidationError(_('Hồ sơ giảng viên phải có tài khoản liên kết.'))
        if 'mat_khau_ban_dau' in vals:
            raise AccessError(_('Chỉ đặt mật khẩu ban đầu khi tạo tài khoản mới.'))
        if 'ma_gv' in vals:
            vals = dict(vals, ma_gv=self.env['res.users']._datn_login_from_code(vals['ma_gv']))
        res = super().write(vals)
        for rec in self:
            if rec.user_id:
                user_vals = {}
                if 'ho_ten' in vals:
                    user_vals['name'] = vals['ho_ten']
                if 'email' in vals:
                    user_vals['email'] = vals['email']
                if 'sdt' in vals:
                    user_vals['phone'] = vals['sdt']
                if user_vals:
                    rec.user_id.sudo().write(user_vals)
                if 'ma_gv' in vals or 'user_id' in vals:
                    rec.user_id._datn_sync_profile_login(rec.ma_gv, 'quanly.sinhvien')
        return res
