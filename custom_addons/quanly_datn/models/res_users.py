from odoo import SUPERUSER_ID, _, api, fields, models
from odoo.exceptions import AccessError, ValidationError


class ResUsers(models.Model):
    _inherit = 'res.users'

    datn_role = fields.Selection([
        ('bcn', 'Admin'),
        ('tbm', 'Trưởng bộ môn'),
        ('ldk', 'Lãnh đạo khoa'),
        ('giang_vien', 'Giảng viên'),
        ('sinh_vien', 'Sinh viên'),
        ('doanh_nghiep', 'Đại diện doanh nghiệp'),
    ], compute='_compute_datn_identity', store=True, string='Vai trò ĐATN')
    datn_email_key = fields.Char(compute='_compute_datn_identity', store=True, copy=False)

    _sql_constraints = [
        ('datn_email_unique', 'unique(datn_email_key)', 'Email đã được sử dụng bởi một tài khoản ĐATN khác.'),
    ]

    @api.depends('email', 'groups_id')
    def _compute_datn_identity(self):
        roles = [(role, self.env.ref('quanly_datn.group_datn_' + group, raise_if_not_found=False))
                 for role, group in (('bcn', 'ban_chu_nhiem'), ('tbm', 'truong_bo_mon'),
                                    ('ldk', 'lanh_dao_khoa'), ('giang_vien', 'giang_vien'), ('sinh_vien', 'sinh_vien'), ('doanh_nghiep', 'doanh_nghiep'))]
        for user in self:
            role = next((role for role, group in roles if group and group in user.groups_id), False)
            # Odoo's system account is technical, not a person in the ERD.
            user.datn_role = role if user.id != SUPERUSER_ID else False
            user.datn_email_key = ((user.email or '').strip().casefold() or False) if user.datn_role else False

    @api.constrains('email', 'groups_id')
    def _check_datn_identity(self):
        student_group = self.env.ref('quanly_datn.group_datn_sinh_vien', raise_if_not_found=False)
        lecturer_group = self.env.ref('quanly_datn.group_datn_giang_vien', raise_if_not_found=False)
        guest_group = self.env.ref('quanly_datn.group_datn_doanh_nghiep', raise_if_not_found=False)
        manager_group = self.env.ref('quanly_datn.group_datn_ban_chu_nhiem', raise_if_not_found=False)
        for user in self.filtered(lambda u: u.id != SUPERUSER_ID):
            student = bool(student_group and student_group in user.groups_id)
            staff = bool((lecturer_group and lecturer_group in user.groups_id) or (manager_group and manager_group in user.groups_id))
            guest = guest_group and guest_group in user.groups_id
            if guest and (student or staff):
                raise ValidationError(_('Khách mời doanh nghiệp phải dùng tài khoản riêng.'))
            if student and staff:
                raise ValidationError(_('Tài khoản sinh viên không được đồng thời mang vai trò giảng viên hoặc Ban Chủ nhiệm Khoa.'))
            if (student or staff or guest) and not self.env.is_protected(user._fields['email'], user) and not (user.email or '').strip():
                raise ValidationError(_('Tài khoản ĐATN phải có email liên hệ.'))
        self._datn_check_profile_links()

    @api.model_create_multi
    def create(self, vals_list):
        if any(set(vals) & {'datn_role', 'datn_email_key'} for vals in vals_list):
            raise AccessError(_('Vai trò và khóa email ĐATN do hệ thống quản lý.'))
        users = super().create(vals_list)
        # During create, Odoo installs groups before completing related-field inverses.
        # Validate email again once all inverses have finished; no caller-controlled bypass.
        users._check_datn_identity()
        return users

    def _datn_check_profile_links(self):
        student_group = self.env.ref('quanly_datn.group_datn_sinh_vien', raise_if_not_found=False)
        lecturer_group = self.env.ref('quanly_datn.group_datn_giang_vien', raise_if_not_found=False)
        for user in self:
            student = self.env['quanly.sinhvien'].sudo().search_count([('user_id', '=', user.id)])
            lecturer = self.env['quanly.giangvien'].sudo().search_count([('user_id', '=', user.id)])
            if student and lecturer:
                raise ValidationError(_('Một tài khoản chỉ được liên kết với hồ sơ sinh viên hoặc hồ sơ giảng viên.'))
            if student and student_group not in user.groups_id:
                raise ValidationError(_('Hồ sơ sinh viên phải liên kết với tài khoản có vai trò Sinh viên.'))
            if lecturer and lecturer_group not in user.groups_id:
                raise ValidationError(_('Hồ sơ giảng viên phải liên kết với tài khoản có vai trò Giảng viên.'))

    @api.constrains('login')
    def _check_datn_profile_login(self):
        privileged = self.env['res.groups']
        for xmlid in ('base.group_system', 'quanly_datn.group_datn_ban_chu_nhiem'):
            group = self.env.ref(xmlid, raise_if_not_found=False)
            if group:
                privileged |= group
        for user in self:
            if user.id == SUPERUSER_ID or privileged & user.groups_id:
                continue
            for model, code_field in (('quanly.sinhvien', 'ma_sv'), ('quanly.giangvien', 'ma_gv')):
                profile = self.env[model].sudo().search([('user_id', '=', user.id)], limit=1)
                if profile and user.login != profile[code_field]:
                    raise ValidationError(_('Tên đăng nhập phải giữ đúng mã sinh viên hoặc mã giảng viên do trường cấp.'))

    def write(self, vals):
        if set(vals) & {'datn_role', 'datn_email_key'}:
            raise AccessError(_('Vai trò và khóa email ĐATN do hệ thống quản lý.'))
        result = super().write(vals)
        if set(vals) & {'email', 'groups_id'}:
            self._check_datn_identity()
        if set(vals) & {'name', 'email', 'phone'}:
            self._datn_sync_profile_contacts()
        return result

    def _datn_sync_profile_contacts(self):
        for model in ('quanly.sinhvien', 'quanly.giangvien'):
            self.env[model].sudo().search([('user_id', 'in', self.ids)])._datn_sync_contact_from_user()

    @api.model
    def _datn_login_from_code(self, code):
        login = (code or '').strip()
        if not login or any(char.isspace() for char in login):
            raise ValidationError(_('Mã dùng để đăng nhập phải có giá trị và không chứa khoảng trắng.'))
        return login

    @api.model
    def _datn_check_login_available(self, login, owner_id=False):
        if self.sudo().with_context(active_test=False).search_count([
            ('login', '=', login), ('id', '!=', owner_id),
        ]):
            raise ValidationError(_('Mã "%s" đã được dùng làm tên đăng nhập của tài khoản khác.', login))

    def _datn_sync_profile_login(self, code, other_profile_model):
        if not self:
            return
        user = self.sudo()
        user.ensure_one()
        if (user.id == SUPERUSER_ID or user.has_group('base.group_system')
                or user.has_group('quanly_datn.group_datn_ban_chu_nhiem')):
            return
        if self.env[other_profile_model].sudo().search_count([('user_id', '=', user.id)]):
            raise ValidationError(_('Một tài khoản không thể liên kết đồng thời với hồ sơ sinh viên và giảng viên.'))
        login = user._datn_login_from_code(code)
        if user.login != login:
            user._datn_check_login_available(login, user.id)
            user.write({'login': login})

    def _on_webclient_bootstrap(self):
        super()._on_webclient_bootstrap()
        self.ensure_one()
        groups = (
            'quanly_datn.group_datn_ban_chu_nhiem',
            'quanly_datn.group_datn_giang_vien',
            'quanly_datn.group_datn_sinh_vien',
            'quanly_datn.group_datn_doanh_nghiep',
        )
        if any(self.has_group(group) for group in groups):
            action = self.env.ref('quanly_datn.action_workspace')
            if self.action_id.id != action.id:
                # Home Action is an existing Odoo user preference, not an
                # authentication redirect or a bypass of access controls.
                self.sudo().write({'action_id': action.id})


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def write(self, vals):
        result = super().write(vals)
        if set(vals) & {'name', 'email', 'phone'}:
            users = self.env['res.users'].sudo().with_context(active_test=False).search([('partner_id', 'in', self.ids)])
            users._check_datn_identity()
            # A res.users inverse will finish validation and synchronization itself.
            users.filtered(lambda u: not any(
                self.env.is_protected(u._fields[name], u) for name in ('name', 'email', 'phone')
            ))._datn_sync_profile_contacts()
        return result
