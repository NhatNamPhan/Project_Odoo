from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import email_normalize

from .rubric import COUNCIL


class Enterprise(models.Model):
    _name = 'quanly.doanhnghiep'
    _table = 'doanhnghiep'
    _description = 'Đại diện doanh nghiệp'
    _rec_name = 'ho_ten'

    ma_dn = fields.Char('Mã khách mời', required=True, copy=False)
    ho_ten = fields.Char('Họ tên', required=True)
    don_vi = fields.Char('Doanh nghiệp', required=True)
    email = fields.Char('Email', required=True, groups='quanly_datn.group_datn_ban_chu_nhiem')
    mat_khau = fields.Char('Mật khẩu ban đầu', copy=False, groups='quanly_datn.group_datn_ban_chu_nhiem')
    user_id = fields.Many2one('res.users', required=True, readonly=True, copy=False, ondelete='restrict')
    active = fields.Boolean('Được đăng nhập', default=True)
    _sql_constraints = [
        ('ma_unique', 'unique(ma_dn)', 'Mã khách mời đã tồn tại.'),
        ('user_unique', 'unique(user_id)', 'Tài khoản này đã có hồ sơ.'),
    ]

    @api.depends('ho_ten', 'don_vi')
    def _compute_display_name(self):
        for guest in self:
            guest.display_name = f'{guest.ho_ten} · {guest.don_vi}'

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access('create')
        users = self.env['res.users'].sudo().with_context({}, no_reset_password=True)
        for vals in vals_list:
            if vals.get('user_id') or self.env.context.get('default_user_id'):
                raise AccessError(_('Tạo tài khoản khách mời riêng.'))
            login = users._datn_login_from_code(vals.get('ma_dn'))
            users._datn_check_login_available(login)
            password = vals.pop('mat_khau', '') or ''
            mail = email_normalize(vals.get('email') or '')
            if not mail or not password.strip() or not (vals.get('ho_ten') or '').strip() or not (vals.get('don_vi') or '').strip():
                raise UserError(_('Nhập họ tên, doanh nghiệp, email và mật khẩu ban đầu.'))
            user = users.create({
                'login': login, 'name': vals['ho_ten'], 'email': mail, 'password': password,
                'tz': 'Asia/Ho_Chi_Minh', 'active': vals.get('active', True),
                'groups_id': [fields.Command.set([self.env.ref('base.group_user').id,
                    self.env.ref('quanly_datn.group_datn_doanh_nghiep').id])],
            })
            vals.update(user_id=user.id, ma_dn=login, email=mail, mat_khau=False)
        return super().create(vals_list)

    def write(self, vals):
        self.check_access('write')
        if set(vals) - {'ho_ten','don_vi','email','active','mat_khau'}:
            raise AccessError(_('Không được đổi mã hay liên kết tài khoản của khách mời.'))
        values = dict(vals)
        password = values.pop('mat_khau', None)
        if 'email' in values:
            values['email'] = email_normalize(values['email'] or '')
            if not values['email']:
                raise UserError(_('Kiểm tra email của đại diện doanh nghiệp.'))
        result = super().write(values)
        for guest in self:
            changes = {key: values[key] for key in ('email','active') if key in values}
            if 'ho_ten' in values:
                changes['name'] = guest.ho_ten
            if password:
                changes['password'] = password
            if changes:
                guest.user_id.sudo().write(changes)
        return result


class GuestWorkspace(models.AbstractModel):
    _inherit = 'quanly.workspace'

    @api.model
    def _guest_members(self):
        if self.env.user.datn_role != 'doanh_nghiep' or not self.env.user.active:
            raise AccessError(_('Tài khoản không phải khách mời.'))
        return self.env['quanly.hoidonggiangvien'].sudo().search([
            ('doanh_nghiep_id.user_id', '=', self.env.uid), ('doanh_nghiep_id.active', '=', True),
            ('hoi_dong_id.trang_thai', 'in', ['da_chot_lich','dang_cham','hoan_thanh'])])

    @api.model
    def _guest_reports(self, topics):
        return self.env['quanly.baocao'].sudo().search([
            ('de_tai_id', 'in', topics.ids), ('trang_thai', '=', 'dat'),
            ('dot_bao_cao_id.la_ban_cuoi', '=', True)])

    @api.model
    def _guest_overview(self):
        # Only return data for confirmed invitations. Guests have no general ACL
        # on faculty, roster, grade, report or attachment models.
        invitations = []
        members = self._guest_members()
        reports = self._guest_reports(members.hoi_dong_id.de_tai_ids).grouped('de_tai_id')
        for member in members.sorted(lambda m: m.hoi_dong_id.thoi_gian_bao_ve, reverse=True):
            c = member.hoi_dong_id
            rows = []
            for t in c.de_tai_ids.sorted(lambda t: t.defense_slot or c.thoi_gian_bao_ve):
                sheet = t.phieu_cham_diem_ids.filtered(lambda p: p.hoi_dong_giang_vien_id == member)
                files = []
                for report in reports.get(t, []):
                    path = f'/datn/guest/report/{report.id}/'
                    if report.with_context(bin_size=True).file_bao_cao:
                        files.append({'name': report.ten_tep or 'Quyển cuối', 'url': path+'0'})
                    files.extend({'name': a.name, 'url': path+str(a.id)} for a in report.tep_ids)
                rows.append({'id':t.id,'name':t.ten_de_tai,'student':t.sinh_vien_id.ho_ten,
                             'time':self._date_label(t.defense_slot or c.thoi_gian_bao_ve),
                             'files':files, 'paper':sheet.id if sheet and sheet.trang_thai=='chua_cham'
                             and t.trang_thai=='cho_bao_ve' and c.trang_thai=='dang_cham' else False,
                             'result': ('Vắng' if t.trang_thai=='vang' else
                                        f'Đã chấm · {sheet.diem_cham:.1f}' if sheet and sheet.trang_thai=='da_cham' else 'Chưa mở chấm')})
            invitations.append({'id':c.id,'name':c.ten_hoi_dong,'room':c.dia_diem,
                                'start':self._date_label(c.thoi_gian_bao_ve),'topics':rows})
        criteria = self.env['quanly.phieuchamdiem'].sudo().fields_get(list(COUNCIL), ['string','selection'])
        return {'name':self.env.user.name,'role_label':_('Đại diện doanh nghiệp'),'invitations':invitations,
                'rubric':[dict(criteria[k],key=k) for k in COUNCIL]}

    @api.model
    def grade_guest(self, paper_id, marks, note=''):
        members = self._guest_members()
        if type(paper_id) is not int or not isinstance(marks,dict) or set(marks)!=set(COUNCIL) or not isinstance(note,str):
            raise UserError(_('Chọn đủ 7 tiêu chí và kiểm tra nhận xét.'))
        paper = self.env['quanly.phieuchamdiem'].sudo().search([
            ('id','=',paper_id),('hoi_dong_giang_vien_id','in',members.ids),
            ('hoi_dong_giang_vien_id.doanh_nghiep_id.user_id','=',self.env.uid)])
        if not paper:
            raise AccessError(_('Bạn chỉ có thể chấm phiếu được phân công.'))
        if any(not isinstance(v,str) or v not in dict(paper._fields[k].selection) for k,v in marks.items()):
            raise UserError(_('Điểm tiêu chí không hợp lệ.'))
        paper.write(dict(marks, nhan_xet=note))
        paper.action_xac_nhan_diem()
        return True
