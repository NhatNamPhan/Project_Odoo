# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import AccessError, ValidationError, UserError
from odoo.tools import email_normalize

from .rubric import COUNCIL, criterion, score


class HoiDong(models.Model):
    _inherit = ['quanly.ui.permissions', 'quanly.auto.code']
    _name = 'quanly.hoidong'
    _table = 'hoidong'
    _description = 'Hội đồng chấm bảo vệ đồ án tốt nghiệp'
    _rec_name = 'ten_hoi_dong'

    dot_do_an_id = fields.Many2one('quanly.dotdoan', string='Đợt đồ án', required=True)
    chuyen_nganh_id = fields.Many2one(
        'quanly.chuyennganh',
        string='Chuyên ngành',
        required=True,
        default=lambda self: self.env['quanly.chuyennganh']._default_chuyen_nganh_id(),
    )
    _datn_auto_code_field = 'ma_hoi_dong'
    _datn_code_sequence_xmlid = 'quanly_datn.seq_hoidong'
    _datn_fixed_code_fields = ('ma_hoi_dong',)

    ma_hoi_dong = fields.Char(string='Mã hội đồng', required=True, readonly=True, copy=False, default=lambda self: _('Tự động khi lưu'))
    ten_hoi_dong = fields.Char(string='Tên hội đồng', required=True)

    thoi_gian_bao_ve = fields.Datetime(string='Thời gian bắt đầu bảo vệ', required=True)
    ket_thuc = fields.Datetime('Giờ kết thúc', required=True)
    chair_ready = fields.Boolean('Chủ tịch đã chốt', copy=False)
    is_chair = fields.Boolean(compute='_chair')

    @api.depends_context('uid')
    def _chair(self):
        for council in self:
            council.is_chair = bool(council.thanh_vien_ids.filtered(
                lambda m: m.vai_tro == 'chu_tich' and m.giang_vien_id.user_id == self.env.user))

    def action_chair_complete(self):
        self.ensure_one()
        self.check_access('read')
        if not self.is_chair or self.trang_thai != 'dang_cham':
            raise AccessError(_('Chỉ Chủ tịch được xác nhận khi đang chấm.'))
        topics = self.sudo().de_tai_ids.filtered(lambda t: t.trang_thai != 'vang')
        topics._check_du_diem()
        if any(not t.da_khoa_diem for t in topics):
            raise UserError(_('Cần chấm xong và khóa điểm tất cả sinh viên tham dự.'))
        super(HoiDong, self.sudo()).write({'chair_ready':True})

    dia_diem = fields.Char(string='Phòng / Địa điểm bảo vệ (vd: Phòng A203 / Online Zoom)', required=True)

    trang_thai = fields.Selection([
        ('du_thao', 'Dự thảo lập hội đồng'),
        ('da_chot_lich', 'Đã chốt lịch bảo vệ'),
        ('dang_cham', 'Đang tiến hành chấm thi'),
        ('hoan_thanh', 'Đã hoàn thành')
    ], string='Trạng thái', default='du_thao')

    thanh_vien_ids = fields.One2many('quanly.hoidonggiangvien', 'hoi_dong_id', string='Thành viên hội đồng')
    de_tai_ids = fields.One2many('quanly.detai', 'hoi_dong_id', string='Danh sách đề tài bảo vệ')

    _sql_constraints = [
        ('ma_hoi_dong_uniq', 'unique(ma_hoi_dong)', 'Mã hội đồng đã tồn tại!')
    ]

    def _check_manager(self):
        if not self.env.user.has_group('quanly_datn.group_datn_truong_bo_mon'):
            raise AccessError(_('Chỉ Trưởng bộ môn được điều hành hội đồng.'))

    def _check_faculty(self):
        if not self.env.user.has_group('quanly_datn.group_datn_lanh_dao_khoa'):
            raise AccessError(_('Chỉ Lãnh đạo khoa được duyệt lịch và công bố kết quả.'))

    def _eligible_topic_domain(self):
        self.ensure_one()
        self._check_council_composition()
        return [
            ('dot_do_an_id', '=', self.dot_do_an_id.id),
            ('giang_vien_huong_dan_id.chuyen_nganh_id', '=', self.chuyen_nganh_id.id),
            ('giang_vien_huong_dan_id','not in',self.thanh_vien_ids.giang_vien_id.ids),
            ('trang_thai', '=', 'cho_bao_ve'), ('gvhd_da_duyet', '=', True),
            ('hoi_dong_id', '=', False), ('da_khoa_diem', '=', False),
        ]

    def action_chon_de_tai(self):
        self.ensure_one()
        self.check_access('write')
        self._check_manager()
        self.dot_do_an_id._check_open()
        if self.trang_thai != 'du_thao':
            raise UserError(_('Chỉ chọn đề tài khi hội đồng còn dự thảo.'))
        return {
            'type': 'ir.actions.client', 'tag': 'quanly_datn.pick_records',
            'name': _('Chọn đề tài bảo vệ'),
            'params': {'parent_model': self._name, 'parent_id': self.id,
                       'res_model': 'quanly.detai', 'method': 'add_topics',
                       'title': _('Chọn đề tài đã đủ điều kiện bảo vệ'),
                       'domain': self._eligible_topic_domain()},
        }

    def add_topics(self, topic_ids):
        """Assign existing topics directly through the ERD's detai.hoi_dong_id."""
        self.ensure_one()
        self.check_access('write')
        self._check_manager()
        ids = self.env['quanly.dotdoan']._selection_ids(topic_ids)
        self.env.cr.execute('UPDATE hoidong SET write_date=write_date WHERE id=%s', [self.id])
        self.invalidate_recordset(['trang_thai', 'dot_do_an_id', 'chuyen_nganh_id'])
        self.dot_do_an_id._check_open()
        if self.trang_thai != 'du_thao':
            raise UserError(_('Hội đồng đã chốt lịch, không thể thêm đề tài.'))
        topics = self.env['quanly.detai'].browse(ids).exists()
        if len(topics) != len(ids):
            raise UserError(_('Có đề tài đã bị xóa. Hãy mở lại danh sách để chọn.'))
        topics.check_access('write')
        self.env.cr.execute('UPDATE detai SET write_date=write_date WHERE id IN %s', [tuple(ids)])
        topics.invalidate_recordset(['hoi_dong_id', 'trang_thai', 'gvhd_da_duyet', 'da_khoa_diem', 'dot_do_an_id', 'sinh_vien_id'])
        valid = self.env['quanly.detai'].search(self._eligible_topic_domain() + [('id', 'in', ids)])
        invalid = topics - valid
        if invalid:
            raise UserError(_('Đề tài phải cùng đợt/chuyên ngành, đã được GVHD xác nhận và chưa có hội đồng. Hãy mở lại danh sách để chọn.'))
        topics._check_bao_cao_dat()
        topics.write({'hoi_dong_id': self.id})
        return {'added': len(topics), 'message': _('Đã thêm %s đề tài vào hội đồng.', len(topics))}

    def write(self, vals):
        if vals.get('trang_thai') in ('da_chot_lich', 'hoan_thanh'):
            self._check_faculty()
        else:
            self._check_manager()
        self.mapped('dot_do_an_id')._check_open()
        if 'chair_ready' in vals or ('trang_thai' in vals and len(vals) != 1):
            raise UserError(_('Dùng nút chuyển trạng thái của hội đồng.'))
        if vals.get('dot_do_an_id'):
            self.env['quanly.dotdoan'].browse(vals['dot_do_an_id'])._check_open()
        if any(rec.trang_thai != 'du_thao' for rec in self) and set(vals) & {'ket_thuc','thoi_gian_bao_ve', 'dia_diem', 'thanh_vien_ids', 'de_tai_ids'}:
            raise UserError(_('Hội đồng đã chốt lịch, không được thay đổi lịch hoặc phân công.'))
        if 'trang_thai' in vals:
            allowed = {'du_thao': 'da_chot_lich', 'da_chot_lich': 'dang_cham', 'dang_cham': 'hoan_thanh'}
            if any(vals['trang_thai'] != rec.trang_thai and allowed.get(rec.trang_thai) != vals['trang_thai'] for rec in self):
                raise UserError(_('Không được bỏ qua hoặc quay ngược giai đoạn hội đồng.'))
            # All entry points must validate the same preconditions as the buttons.
            if vals['trang_thai'] in ('da_chot_lich', 'dang_cham'):
                self._check_ready()
            if vals['trang_thai'] == 'dang_cham' and any(rec.dot_do_an_id.trang_thai != 'dang_bao_ve' for rec in self):
                raise UserError(_('Cần chuyển đợt đồ án sang giai đoạn bảo vệ trước khi chấm.'))
            if vals['trang_thai'] == 'hoan_thanh':
                if any(not rec.chair_ready or not rec.de_tai_ids or not rec.thanh_vien_ids for rec in self):
                    raise UserError(_('Hội đồng chưa có đủ đề tài và thành viên.'))
                if any(dt.trang_thai != 'vang' and (dt.trang_thai not in ('da_bao_ve', 'da_luu_chieu') or not dt.da_khoa_diem) for dt in self.mapped('de_tai_ids')):
                    raise UserError(_('Cần hoàn thành và khóa điểm bằng nút nghiệp vụ.'))
        if set(vals) & {'dot_do_an_id', 'chuyen_nganh_id'} and any(rec.de_tai_ids for rec in self):
            raise UserError(_('Hội đồng đã có đề tài; không được đổi đợt hoặc chuyên ngành.'))
        result = super().write(vals)
        if vals.get('trang_thai') == 'dang_cham':
            for rec in self:
                for dt in rec.de_tai_ids:
                    for member in rec.thanh_vien_ids:
                        if not dt.phieu_cham_diem_ids.filtered(lambda p: p.hoi_dong_giang_vien_id == member):
                            self.env['quanly.phieuchamdiem'].create({'de_tai_id': dt.id, 'hoi_dong_giang_vien_id': member.id})
            self.mapped('de_tai_ids')._try_finish_defense()
        return result

    def _check_council_composition(self):
        for rec in self:
            members = rec.thanh_vien_ids
            count = len(members)
            if count not in (3, 5):
                raise UserError(_(
                    'Hội đồng bảo vệ phải có số lượng thành viên là số lẻ từ 3 đến 5 người (3 hoặc 5 thành viên). Hiện có %s thành viên.',
                    count,
                ))
            if len(members.filtered('doanh_nghiep_id')) > 1 or any(not m.user_id.active for m in members):
                raise UserError(_('Kiểm tra tài khoản thành viên. Chỉ mời tối đa một đại diện doanh nghiệp.'))
            chairs = members.filtered(lambda m: m.vai_tro == 'chu_tich')
            secretaries = members.filtered(lambda m: m.vai_tro == 'thu_ky')
            if len(chairs) != 1 or len(secretaries) != 1:
                raise UserError(_('Hội đồng cần đúng một Chủ tịch và một Thư ký.'))

    def _check_schedule(self):
        self.ensure_one()
        # Use a small, shared write barrier for scheduling. Concurrent finalizations
        # of two drafts must retry rather than both relying on a stale snapshot.
        self.env.cr.execute("UPDATE ir_sequence SET write_date=write_date WHERE id=%s",
                            [self.env.ref('quanly_datn.seq_hoidong').id])
        start, end = self.thoi_gian_bao_ve, self.ket_thuc
        batch = self.dot_do_an_id
        local = self.with_context(tz='Asia/Ho_Chi_Minh')
        if (not end or start >= end or not self.dia_diem.strip()
                or (batch.ngay_bat_dau_bao_ve and fields.Datetime.context_timestamp(local,start).date() < batch.ngay_bat_dau_bao_ve)
                or (batch.ngay_ket_thuc_bao_ve and fields.Datetime.context_timestamp(local,end).date() > batch.ngay_ket_thuc_bao_ve)):
            raise UserError(_('Kiểm tra phòng, giờ kết thúc và khoảng ngày bảo vệ của đợt.'))
        teachers = self.thanh_vien_ids.giang_vien_id
        if teachers & self.de_tai_ids.giang_vien_huong_dan_id:
            raise UserError(_('GVHD không tham gia hội đồng chấm sinh viên mình hướng dẫn.'))
        for other in self.sudo().search([('id','!=',self.id),('trang_thai','!=','du_thao'),
                ('thoi_gian_bao_ve','<',end),('ket_thuc','>',start)]):
            if other.dia_diem.strip().casefold() == self.dia_diem.strip().casefold() or self.thanh_vien_ids.user_id & other.thanh_vien_ids.user_id:
                raise UserError(_('Trùng phòng hoặc trùng lịch giảng viên với %s.', other.ten_hoi_dong))
        times = [t.defense_slot for t in self.de_tai_ids if t.defense_slot]
        if len(set(times)) != len(times) or any(not start <= at < end for at in times):
            raise UserError(_('Giờ của từng sinh viên phải khác nhau và nằm trong lịch hội đồng.'))

    def _check_ready(self):
        self._check_council_composition()
        self._validate_review(final=True)
        for rec in self:
            if not rec.de_tai_ids:
                raise UserError(_('Hội đồng phải có ít nhất một đề tài bảo vệ.'))
            if any(not dt.gvhd_da_duyet or dt.trang_thai != 'cho_bao_ve' for dt in rec.de_tai_ids):
                raise UserError(_('Các đề tài phải được GVHD xác nhận đủ điều kiện bảo vệ.'))
            rec._check_schedule()
            rec.de_tai_ids._check_bao_cao_dat()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self.env['quanly.dotdoan'].browse(vals.get('dot_do_an_id'))._check_open()
            vals['chair_ready'] = False
            if vals.get('trang_thai', 'du_thao') != 'du_thao':
                raise UserError(_('Hội đồng mới phải bắt đầu ở dự thảo.'))
        return super().create(vals_list)

    def unlink(self):
        self.mapped('dot_do_an_id')._check_open()
        if any(rec.trang_thai != 'du_thao' or rec.de_tai_ids for rec in self):
            raise UserError(_('Không thể xóa hội đồng đã chốt hoặc đã phân đề tài.'))
        return super().unlink()

    def action_chot_lich(self):
        self._check_faculty()
        for rec in self:
            if rec.trang_thai != 'du_thao':
                raise UserError(_('Hội đồng phải ở trạng thái dự thảo trước khi chốt lịch.'))
        self._check_ready()
        self.write({'trang_thai': 'da_chot_lich'})
        for c in self:
            for t in c.de_tai_ids:
                users = t.sinh_vien_id.user_id | t.giang_vien_huong_dan_id.user_id | c.thanh_vien_ids.user_id
                time = fields.Datetime.context_timestamp(c.with_context(tz='Asia/Ho_Chi_Minh'), t.defense_slot or c.thoi_gian_bao_ve)
                self.env['quanly.thongbao']._notify_users(users, c.ten_hoi_dong,
                    '%s · %s · %s' % (t.ten_de_tai,c.dia_diem,time.strftime('%d/%m/%Y %H:%M')))

    def action_bat_dau_cham(self):
        self._check_manager()
        if any(rec.trang_thai != 'da_chot_lich' for rec in self):
            raise UserError(_('Cần chốt lịch trước khi bắt đầu chấm.'))
        self._check_ready()
        self.write({'trang_thai': 'dang_cham'})

    def action_hoan_thanh(self):
        self._check_faculty()
        self._check_council_composition()
        for rec in self:
            if rec.trang_thai != 'dang_cham' or not rec.de_tai_ids:
                raise UserError(_('Hội đồng chưa ở giai đoạn chấm hoặc chưa có đề tài.'))
            if not rec.chair_ready:
                raise UserError(_('Chờ Chủ tịch xác nhận hoàn thành hội đồng.'))
            topics = rec.de_tai_ids.filtered(lambda t: t.trang_thai != 'vang')
            topics._check_du_diem()
            for dt in topics:
                graded = dt.phieu_cham_diem_ids.filtered(lambda p: p.trang_thai == 'da_cham').mapped('hoi_dong_giang_vien_id')
                if not rec.thanh_vien_ids or rec.thanh_vien_ids - graded:
                    raise UserError(_('Cần đủ phiếu đã chấm của từng thành viên cho mỗi đề tài.'))
        self.mapped('de_tai_ids')._try_finish_defense()
        self.write({'trang_thai': 'hoan_thanh'})
        for council in self:
            self.env['quanly.thongbao']._notify_users(council.de_tai_ids.sinh_vien_id.user_id,
                council.ten_hoi_dong, _('Kết quả bảo vệ đã công bố. Mở Đề tài của tôi để xem kết quả và nộp lưu chiểu nếu đạt.'))


class HoiDongGiangVien(models.Model):
    _name = 'quanly.hoidonggiangvien'
    _table = 'hoidonggiangvien'
    _description = 'Giảng viên trong Hội đồng'
    _rec_name = 'display_name'

    hoi_dong_id = fields.Many2one('quanly.hoidong', string='Hội đồng', required=True, ondelete='cascade')
    giang_vien_id = fields.Many2one('quanly.giangvien', string='Giảng viên', ondelete='restrict')
    doanh_nghiep_id = fields.Many2one('quanly.doanhnghiep', string='Đại diện doanh nghiệp', ondelete='restrict')
    # Only carried by a new, unsaved membership. Never persist invitation credentials.
    guest_invitation = fields.Json('Khách mời mới', store=False, copy=False,
                                   groups='quanly_datn.group_datn_truong_bo_mon')
    user_id = fields.Many2one('res.users', compute='_compute_member_user', string='Tài khoản thành viên')

    @api.depends('giang_vien_id.user_id', 'doanh_nghiep_id.user_id')
    def _compute_member_user(self):
        for m in self:
            m.user_id = m.giang_vien_id.user_id or m.doanh_nghiep_id.user_id

    vai_tro = fields.Selection([
        ('chu_tich', 'Chủ tịch Hội đồng'),
        ('thu_ky', 'Thư ký Hội đồng'),
        ('uy_vien', 'Ủy viên'),

    ], string='Vai trò trong Hội đồng', default='uy_vien', required=True)

    display_name = fields.Char(string='Tên hiển thị', compute='_compute_display_name', store=True)

    _sql_constraints = [
        ('hd_gv_uniq', 'unique(hoi_dong_id, giang_vien_id)', 'Giảng viên đã có tên trong hội đồng này rồi!')
    ]

    @api.constrains('hoi_dong_id', 'vai_tro', 'giang_vien_id', 'doanh_nghiep_id')
    def _check_thanh_vien_hoi_dong(self):
        for m in self:
            if bool(m.giang_vien_id) == bool(m.doanh_nghiep_id):
                raise ValidationError(_('Chọn một giảng viên hoặc một đại diện doanh nghiệp cho mỗi dòng.'))
            if m.doanh_nghiep_id and (m.vai_tro != 'uy_vien' or not m.doanh_nghiep_id.active):
                raise ValidationError(_('Khách mời doanh nghiệp chỉ được làm Ủy viên và phải có tài khoản hoạt động.'))
        for council in self.mapped('hoi_dong_id'):
            members = council.thanh_vien_ids
            if len(members.filtered('doanh_nghiep_id')) > 1:
                raise ValidationError(_('Tối đa một đại diện doanh nghiệp trong hội đồng.'))
            council._validate_review()
            if len(members) > 5:
                raise ValidationError(_('Mỗi hội đồng tối đa 5 thành viên theo quy định (số lẻ 3 hoặc 5 người).'))
            if len(members.filtered(lambda m: m.vai_tro == 'chu_tich')) > 1:
                raise ValidationError(_('Mỗi hội đồng chỉ được có 1 Chủ tịch Hội đồng.'))
            if len(members.filtered(lambda m: m.vai_tro == 'thu_ky')) > 1:
                raise ValidationError(_('Mỗi hội đồng chỉ được có 1 Thư ký Hội đồng.'))

    @api.depends('giang_vien_id.ho_ten', 'doanh_nghiep_id.display_name', 'vai_tro')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.giang_vien_id.ho_ten or rec.doanh_nghiep_id.display_name or ''} ({dict(self._fields['vai_tro'].selection).get(rec.vai_tro, '')})"

    def _check_draft(self):
        self.mapped('hoi_dong_id.dot_do_an_id')._check_open()
        if any(rec.hoi_dong_id.trang_thai != 'du_thao' for rec in self):
            raise UserError(_('Chỉ được sửa thành viên khi hội đồng còn dự thảo.'))

    @api.model
    def _invite_enterprise(self, council, vals, invitation):
        council.ensure_one()
        council._check_manager()
        council.check_access('write')
        keys = {'ma_dn', 'ho_ten', 'don_vi', 'email', 'mat_khau'}
        if (not isinstance(invitation, dict) or set(invitation) != keys
                or any(not isinstance(v, str) or not v.strip() for v in invitation.values())):
            raise ValidationError(_('Nhập đủ thông tin tài khoản đại diện doanh nghiệp.'))
        if vals.get('giang_vien_id') or vals.get('doanh_nghiep_id') or vals.get('vai_tro', 'uy_vien') != 'uy_vien':
            raise ValidationError(_('Đại diện doanh nghiệp chỉ được tham gia với vai trò Ủy viên.'))
        if council.thanh_vien_ids.filtered('doanh_nghiep_id') or len(council.thanh_vien_ids) >= 5:
            raise ValidationError(_('Hội đồng đã có đại diện doanh nghiệp hoặc đã đủ 5 thành viên.'))
        # Limit the elevation to creating the dedicated guest account. No profile
        # management rights are granted to department heads.
        guests = self.env['quanly.doanhnghiep'].sudo().with_context({})
        mail = email_normalize(invitation['email'])
        if not mail:
            raise ValidationError(_('Kiểm tra email của đại diện doanh nghiệp.'))
        if guests.with_context(active_test=False).search_count([('user_id.datn_email_key', '=', mail.casefold())]):
            raise ValidationError(_('Email này đã có tài khoản doanh nghiệp. Chọn người đã có hoặc liên hệ Admin.'))
        values = {k: v.strip() if k != 'mat_khau' else v for k, v in invitation.items()}
        return guests.create(values)

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access('create')
        for vals in vals_list:
            council = self.env['quanly.hoidong'].browse(vals.get('hoi_dong_id'))
            council._lock_review()
            council.dot_do_an_id._check_open()
            if council.trang_thai != 'du_thao':
                raise UserError(_('Chỉ được thêm thành viên vào hội đồng dự thảo.'))
            invitation = vals.pop('guest_invitation', False)
            if invitation:
                guest = self._invite_enterprise(council, vals, invitation)
                vals.update(doanh_nghiep_id=guest.id, vai_tro='uy_vien')
        return super().create(vals_list)

    def write(self, vals):
        if 'guest_invitation' in vals:
            raise UserError(_('Chỉ tạo khách mời khi thêm thành viên mới.'))
        self.hoi_dong_id._lock_review()
        self._check_draft()
        if 'hoi_dong_id' in vals and any(vals['hoi_dong_id']!=m.hoi_dong_id.id for m in self):
            raise UserError(_('Không chuyển thành viên trực tiếp sang hội đồng khác.'))
        if vals.get('hoi_dong_id'):
            target = self.env['quanly.hoidong'].browse(vals['hoi_dong_id'])
            target.dot_do_an_id._check_open()
            if target.trang_thai != 'du_thao':
                raise UserError(_('Không thể chuyển thành viên sang hội đồng đã chốt.'))
        if set(vals) & {'hoi_dong_id', 'giang_vien_id', 'vai_tro'} and self.env['quanly.phieuchamdiem'].search_count([('hoi_dong_giang_vien_id', 'in', self.ids)]):
            raise UserError(_('Thành viên đã có phiếu chấm, không được đổi phân công.'))
        return super().write(vals)

    def unlink(self):
        self.hoi_dong_id._lock_review()
        self._check_draft()
        if any(m.giang_vien_id and m.giang_vien_id in m.hoi_dong_id.de_tai_ids.gvpb_id for m in self):
            raise UserError(_('Cần chuyển các đề tài phản biện sang người khác trước khi bỏ thành viên.'))
        if self.env['quanly.phieuchamdiem'].search_count([('hoi_dong_giang_vien_id', 'in', self.ids)]):
            raise UserError(_('Không thể xóa thành viên đã có phiếu chấm.'))
        return super().unlink()


class PhieuChamDiem(models.Model):
    _inherit = 'quanly.ui.permissions'
    _name = 'quanly.phieuchamdiem'
    _table = 'phieuchamdiem'
    _description = 'Phiếu chấm điểm của thành viên Hội đồng'
    _rec_name = 'display_name'

    de_tai_id = fields.Many2one('quanly.detai', string='Đề tài chấm điểm', required=True, ondelete='cascade')
    hoi_dong_id = fields.Many2one(related='de_tai_id.hoi_dong_id', string='Hội đồng')
    da_khoa_diem = fields.Boolean(related='de_tai_id.da_khoa_diem')
    hoi_dong_giang_vien_id = fields.Many2one(
        'quanly.hoidonggiangvien', 
        string='Cán bộ chấm thi', 
        required=True, 
        ondelete='cascade'
    )
    giang_vien_id = fields.Many2one(
        'quanly.giangvien', 
        string='Giảng viên chấm', 
        related='hoi_dong_giang_vien_id.giang_vien_id', 
        store=True, 
        readonly=True
    )
    vai_tro = fields.Selection(
        string='Vai trò', 
        related='hoi_dong_giang_vien_id.vai_tro', 
        store=True, 
        readonly=True
    )

    hd_moi = criterion('Tính mới', 1)
    hd_ky_nang = criterion('Giải quyết vấn đề', 2)
    hd_san_pham = criterion('Chất lượng sản phẩm', 2)
    hd_cong_cu = criterion('Công cụ và tài liệu', 1)
    hd_noi_dung = criterion('Nội dung thuyết trình', 1)
    hd_trinh_bay = criterion('Kỹ năng thuyết trình', 1)
    hd_tra_loi = criterion('Trả lời câu hỏi', 2)
    diem_cham = fields.Float(readonly=True, string='Điểm chấm (thang 10)', digits=(4, 2))
    chenh_lech_diem_hd = fields.Float(related='de_tai_id.chenh_lech_diem_hd', string='Chênh lệch điểm HĐ')
    canh_bao_chenh_lech_diem = fields.Boolean(related='de_tai_id.canh_bao_chenh_lech_diem', string='Chênh lệch > 2,0 điểm')
    nhan_xet = fields.Text(string='Nhận xét chi tiết')
    trang_thai = fields.Selection([
        ('chua_cham', 'Chưa chấm'),
        ('da_cham', 'Đã chấm điểm')
    ], string='Trạng thái', default='chua_cham')
    ngay_cham = fields.Datetime(string='Thời điểm chấm', readonly=True)

    display_name = fields.Char(string='Tên hiển thị', compute='_compute_display_name', store=True)

    _sql_constraints = [
        ('detai_cbcham_uniq', 'unique(de_tai_id, hoi_dong_giang_vien_id)', 'Cán bộ này đã có phiếu chấm cho đề tài rồi!')
    ]

    @api.depends('de_tai_id.ten_de_tai', 'hoi_dong_giang_vien_id.display_name')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"Phiếu chấm: {rec.de_tai_id.ten_de_tai or ''} - {rec.hoi_dong_giang_vien_id.display_name or ''}"

    @api.constrains('de_tai_id', 'hoi_dong_giang_vien_id')
    def _check_hoi_dong(self):
        for rec in self:
            if not rec.de_tai_id.hoi_dong_id or rec.de_tai_id.hoi_dong_id != rec.hoi_dong_giang_vien_id.hoi_dong_id:
                raise ValidationError(_('Giảng viên chấm phải thuộc hội đồng được phân cho đề tài.'))

    @api.constrains('diem_cham')
    def _check_diem(self):
        for rec in self:
            if not 0 <= rec.diem_cham <= 10:
                raise ValidationError(_('Điểm chấm phải nằm trong khoảng 0 đến 10.'))

    def _reopen_for_consensus(self):
        """Private consensus workflow: reopen confirmed sheets when council spread > 2.0."""
        confirmed = self.filtered(lambda p: p.trang_thai == 'da_cham')
        if confirmed:
            super(PhieuChamDiem, confirmed).write({'trang_thai': 'chua_cham', 'ngay_cham': False})

    def _check_nguoi_cham(self, vals_list):
        if self.env.user.has_group('quanly_datn.group_datn_truong_bo_mon'):
            return
        for vals in vals_list:
            member = self.env['quanly.hoidonggiangvien'].browse(vals.get('hoi_dong_giang_vien_id'))
            if not member.exists() or member.giang_vien_id.user_id != self.env.user:
                raise AccessError(_('Bạn chỉ được chấm phiếu của chính mình.'))

    def action_xac_nhan_diem(self):
        if any(rec.trang_thai != 'chua_cham' for rec in self):
            raise UserError(_('Phiếu đã được xác nhận.'))
        self.write({'trang_thai': 'da_cham'})

    @api.model_create_multi
    def create(self, vals_list):
        self._check_nguoi_cham(vals_list)
        for vals in vals_list:
            de_tai = self.env['quanly.detai'].browse(vals.get('de_tai_id'))
            de_tai.dot_do_an_id._check_open()
            if not self.env.su and (de_tai.hoi_dong_id.trang_thai != 'dang_cham' or de_tai.trang_thai != 'cho_bao_ve'):
                raise UserError(_('Chỉ được tạo phiếu khi hội đồng đang chấm đề tài đủ điều kiện.'))
            if de_tai.exists() and de_tai.da_khoa_diem:
                raise AccessError(_('Điểm đã khóa, không thể tạo phiếu chấm mới.'))
            if set(vals) - {'de_tai_id', 'hoi_dong_giang_vien_id'}:
                raise UserError(_('Hội đồng tạo phiếu trống trước khi chấm.'))
            vals.update(trang_thai='chua_cham', diem_cham=0, **dict.fromkeys(COUNCIL, False))
        records = super(PhieuChamDiem, self.with_context({})).create(vals_list).with_env(self.env)
        records.mapped('de_tai_id')._try_finish_defense()
        return records

    def write(self, vals):
        self.check_access('write')
        self.mapped('de_tai_id.dot_do_an_id')._check_open()
        if set(vals) & {'de_tai_id', 'hoi_dong_giang_vien_id'}:
            raise UserError(_('Phiếu đã tạo không được đổi đề tài hoặc người chấm.'))
        if any(rec.hoi_dong_id.trang_thai != 'dang_cham' and not rec.de_tai_id.da_khoa_diem for rec in self):
            raise UserError(_('Chỉ được sửa phiếu khi hội đồng đang tiến hành chấm.'))
        if any(rec.de_tai_id.trang_thai != 'cho_bao_ve' or rec.hoi_dong_giang_vien_id.user_id != self.env.user for rec in self):
            raise AccessError(_('Bạn chỉ được sửa phiếu chấm của chính mình.'))
        if set(vals) - set(COUNCIL) - {'nhan_xet', 'trang_thai'}:
            raise AccessError(_('Điểm hội đồng được tổng hợp từ các tiêu chí PL09.'))
        if any(rec.de_tai_id.da_khoa_diem for rec in self):
            raise AccessError(_('Điểm đã khóa, không thể chỉnh sửa phiếu chấm.'))
        if any(rec.trang_thai == 'da_cham' for rec in self):
            raise UserError(_('Phiếu đã xác nhận, không thể sửa hoặc hủy xác nhận điểm.'))
        result = True
        for paper in self:
            values = dict(vals)
            if vals.get('trang_thai') == 'da_cham':
                if set(vals) != {'trang_thai'}:
                    raise UserError(_('Lưu điểm từng tiêu chí trước khi xác nhận.'))
                values.update(ngay_cham=fields.Datetime.now(), diem_cham=score(paper, COUNCIL))
            elif set(vals) & set(COUNCIL):
                marks = [vals.get(key, paper[key]) for key in COUNCIL]
                values['diem_cham'] = sum(int(v) for v in marks) / 10 if all(marks) else 0
            result = super(PhieuChamDiem, paper).write(values)
        if vals.get('trang_thai') == 'da_cham':
            self.mapped('de_tai_id')._try_finish_defense()
        return result

    def unlink(self):
        self.mapped('de_tai_id.dot_do_an_id')._check_open()
        if any(rec.de_tai_id.da_khoa_diem for rec in self):
            raise AccessError(_('Điểm đã khóa, không thể xóa phiếu chấm.'))
        if any(rec.trang_thai == 'da_cham' for rec in self):
            raise UserError(_('Không thể xóa phiếu đã xác nhận điểm.'))
        return super().unlink()

