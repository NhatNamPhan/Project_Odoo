# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError, ValidationError
from markupsafe import Markup

class ThongBao(models.Model):
    _inherit = 'quanly.ui.permissions'
    _name = 'quanly.thongbao'
    _table = 'thongbao'
    _description = 'Thông báo đợt đồ án'
    _rec_name = 'tieu_de'
    _order = 'ngay_tao desc'

    tieu_de = fields.Char(string='Tiêu đề thông báo', required=True)
    noi_dung = fields.Html(string='Nội dung thông báo', required=True)
    nguoi_gui_id = fields.Many2one('res.users', string='Người gửi', default=lambda self: self.env.user, required=True)
    dot_do_an_id = fields.Many2one('quanly.dotdoan', string='Đợt đồ án liên quan')
    dot_bao_cao_id = fields.Many2one('quanly.dotbaocao', string='Mốc báo cáo', readonly=True, copy=False, ondelete='set null')
    bao_cao_id = fields.Many2one('quanly.baocao', string='Bài báo cáo', readonly=True, copy=False, ondelete='set null')
    loai_thong_bao = fields.Selection([('chinh_thuc', 'Thông báo của Khoa'), ('bao_cao', 'Nộp bài và phản hồi')], default='chinh_thuc', required=True, readonly=True)
    ngay_tao = fields.Datetime(string='Thời gian gửi', default=fields.Datetime.now, readonly=True)

    tep_ids = fields.One2many('quanly.tepthongbao', 'thong_bao_id', string='Tệp đính kèm thông báo')
    nguoi_nhan_ids = fields.One2many(
        'quanly.nguoinhanthongbao',
        'thong_bao_id',
        string='Danh sách người nhận'
    )

    def _is_bcn(self):
        return self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem')

    @api.model_create_multi
    def create(self, vals_list):
        if not self._is_bcn():
            raise AccessError(_('Chỉ người phụ trách đợt đồ án được đăng thông báo chính thức.'))
        for vals in vals_list:
            if vals.get('loai_thong_bao', 'chinh_thuc') != 'chinh_thuc' or vals.get('bao_cao_id'):
                raise AccessError(_('Thông báo nộp bài/phản hồi được tạo từ thao tác nghiệp vụ.'))
            vals['nguoi_gui_id'] = self.env.user.id
        records = super().create(vals_list)
        records._tao_nguoi_nhan_tu_dot_do_an()
        return records

    @api.model
    def _notify_users(self, users, title, body):
        from markupsafe import escape
        if users:
            self.with_user(self.env.ref('base.user_admin')).with_context({}).create({
                'tieu_de': title, 'noi_dung': str(escape(body)),
                'nguoi_nhan_ids': [fields.Command.create({'nguoi_nhan_id': uid}) for uid in set(users.ids)],
            })

    def _tao_nguoi_nhan_tu_dot_do_an(self):
        recipient_model = self.env['quanly.nguoinhanthongbao']
        for record in self:
            if not record.dot_do_an_id or record.loai_thong_bao != 'chinh_thuc':
                continue
            users = record.dot_do_an_id.dang_ky_ids.filtered(
                lambda dang_ky: dang_ky.trang_thai == 'da_duyet'
            ).mapped('sinh_vien_id.user_id')
            topics = self.env['quanly.detai'].search([('dot_do_an_id', '=', record.dot_do_an_id.id)])
            users |= record.dot_do_an_id.guide_ids.giang_vien_id.user_id
            users |= record.dot_do_an_id.dang_ky_ids.mapped('gvhd_id.user_id')
            users |= topics.mapped('giang_vien_huong_dan_id.user_id')
            users |= record.dot_do_an_id.hoi_dong_ids.mapped('thanh_vien_ids.giang_vien_id.user_id')
            users = users.filtered('active')
            existing_users = record.nguoi_nhan_ids.mapped('nguoi_nhan_id')
            missing_users = users - existing_users
            if missing_users:
                recipient_model.create([
                    {
                        'thong_bao_id': record.id,
                        'nguoi_nhan_id': user.id,
                    }
                    for user in missing_users
                ])

    def write(self, vals):
        if set(vals) & {'loai_thong_bao', 'bao_cao_id'} or any(r.loai_thong_bao != 'chinh_thuc' for r in self):
            raise AccessError(_('Thông báo nghiệp vụ đã gửi được giữ nguyên để theo dõi lịch sử.'))
        if set(vals) & {'nguoi_gui_id', 'ngay_tao'}:
            raise UserError(_('Không được thay đổi người gửi hoặc thời gian gửi thông báo.'))
        if 'dot_bao_cao_id' in vals:
            raise UserError(_('Không được thay đổi mốc báo cáo gắn với thông báo đã gửi.'))
        if 'dot_do_an_id' in vals and any(record.nguoi_nhan_ids for record in self):
            raise UserError(_('Không thể đổi đợt đồ án sau khi thông báo đã có người nhận.'))
        result = super().write(vals)
        if 'dot_do_an_id' in vals:
            self._tao_nguoi_nhan_tu_dot_do_an()
        return result

    @api.constrains('dot_do_an_id', 'dot_bao_cao_id')
    def _check_report_period_batch(self):
        for notice in self:
            if notice.dot_bao_cao_id and notice.dot_bao_cao_id.dot_do_an_id != notice.dot_do_an_id:
                raise ValidationError(_('Mốc báo cáo phải thuộc đúng đợt đồ án của thông báo.'))

    def action_dong_bo_nguoi_nhan(self):
        if not self._is_bcn():
            raise AccessError(_('Chỉ người phụ trách đợt đồ án được đồng bộ người nhận.'))
        if any(not record.dot_do_an_id for record in self):
            raise UserError(_('Cần chọn đợt đồ án trước khi đồng bộ người nhận.'))
        if any(record.loai_thong_bao != 'chinh_thuc' for record in self):
            raise UserError(_('Thông báo cá nhân chỉ gửi đến người liên quan, không đồng bộ ra cả đợt.'))
        self._tao_nguoi_nhan_tu_dot_do_an()

    def _create_report_event(self, report, event):
        """Private workflow helper: preserve the real actor and target only the recipient."""
        report.ensure_one()
        student = report.de_tai_id.sinh_vien_id.user_id
        guide = report.de_tai_id.giang_vien_huong_dan_id.user_id
        actor = self.env.user
        if event in ('submitted', 'withdrawn'):
            if actor != student:
                raise AccessError(_('Chỉ sinh viên sở hữu được gửi thao tác nộp/thu hồi.'))
            recipient = (self.env.ref('quanly_datn.group_datn_ban_chu_nhiem').sudo().users.filtered('active')
                         if report.dot_bao_cao_id.nguoi_duyet == 'admin' else guide)
        else:
            if actor != guide and not actor.has_group('quanly_datn.group_datn_ban_chu_nhiem'):
                raise AccessError(_('Chỉ GVHD/BCN được gửi phản hồi báo cáo.'))
            recipient = student
        labels = {'submitted': _('Sinh viên đã nộp báo cáo'), 'withdrawn': _('Sinh viên đã thu hồi bài'),
                  'pb_bo_sung': _('Giảng viên phản biện yêu cầu bổ sung bản cuối'),
                  'dat': _('Báo cáo đã đạt yêu cầu'), 'can_sua': _('GVHD yêu cầu sửa báo cáo'), 'khong_dat': _('Báo cáo chưa đạt yêu cầu')}
        if event not in labels or not recipient:
            return self.browse()
        values = {
            'tieu_de': '%s - %s' % (labels[event], report.dot_bao_cao_id.ten_dot_bao_cao),
            'noi_dung': Markup('<p><strong>%s</strong></p><p>Sinh viên: %s. Đề tài: %s.</p><p>Mốc: %s. Phiên bản nộp: %s.</p><p>%s</p>') % (
                labels[event], report.de_tai_id.sinh_vien_id.ho_ten, report.de_tai_id.ten_de_tai,
                report.dot_bao_cao_id.ten_dot_bao_cao, report.phien_ban,
                (report.phan_hoi_gvhd or _('GVHD đã cập nhật kết quả báo cáo.')) if event not in ('submitted', 'withdrawn') else _('Mở công việc liên quan để xem trạng thái mới nhất.'),
            ),
            'nguoi_gui_id': actor.id, 'dot_do_an_id': report.dot_do_an_id.id,
            'dot_bao_cao_id': report.dot_bao_cao_id.id, 'loai_thong_bao': 'bao_cao',
            'bao_cao_id': False if event == 'withdrawn' else report.id,
        }
        notice = super(ThongBao, self.sudo()).create(values)
        self.env['quanly.nguoinhanthongbao'].sudo().create([{'thong_bao_id': notice.id, 'nguoi_nhan_id': uid} for uid in recipient.ids])
        return notice

    def action_mo_lien_quan(self):
        self.ensure_one()
        self.check_access('read')
        self.action_danh_dau_da_doc()
        report = self.bao_cao_id
        if report and (report.sudo().trang_thai != 'nhap' or report.sudo().de_tai_id.sinh_vien_id.user_id == self.env.user):
            report.check_access('read')
            return report._open_form()
        if self.dot_bao_cao_id:
            self.dot_bao_cao_id.check_access('read')
            return {'type': 'ir.actions.act_window', 'name': _('Mốc báo cáo'), 'res_model': 'quanly.dotbaocao',
                    'res_id': self.dot_bao_cao_id.id, 'views': [(False, 'form')], 'target': 'current'}
        return {'type': 'ir.actions.act_window', 'name': _('Thông báo'), 'res_model': self._name,
                'res_id': self.id, 'views': [(False, 'form')], 'target': 'current'}

    def action_danh_dau_da_doc(self):
        recipients = self.env['quanly.nguoinhanthongbao'].search([
            ('thong_bao_id', 'in', self.ids),
            ('nguoi_nhan_id', '=', self.env.user.id),
            ('da_doc', '=', False),
        ])
        recipients.action_danh_dau_da_doc()


class TepThongBao(models.Model):
    _name = 'quanly.tepthongbao'
    _table = 'tepthongbao'
    _description = 'Tệp đính kèm thông báo'
    _rec_name = 'ten_tep'

    thong_bao_id = fields.Many2one('quanly.thongbao', string='Thông báo', required=True, ondelete='cascade')
    ten_tep = fields.Char(string='Tên tệp', required=True)
    file_dinh_kem = fields.Binary(string='File đính kèm')
    url_tep = fields.Char(string='URL tệp')

    def _file_content_url(self):
        self.ensure_one()
        return f'/web/content?model=quanly.tepthongbao&id={self.id}&field=file_dinh_kem&filename_field=ten_tep&download=true'

    @api.constrains('file_dinh_kem', 'url_tep')
    def _check_file_source(self):
        for rec in self.with_context(bin_size=True):
            if not rec.file_dinh_kem and (not rec.url_tep or rec.url_tep == rec._file_content_url()):
                raise ValidationError(_('Cần tải lên tệp thông báo hoặc nhập URL tệp.'))

    def _sync_file_url(self):
        for rec in self.with_context(bin_size=True):
            if rec.file_dinh_kem and (not rec.url_tep or rec.url_tep.startswith('/web/content?model=quanly.tepthongbao&')) and rec.url_tep != rec._file_content_url():
                super(TepThongBao, rec).write({'url_tep': rec._file_content_url()})

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('file_dinh_kem') and not vals.get('url_tep'):
                raise ValidationError(_('Cần tải lên tệp thông báo hoặc nhập URL tệp.'))
        records = super().create(vals_list)
        records._sync_file_url()
        return records

    def write(self, vals):
        result = super().write(vals)
        self._sync_file_url()
        return result


class NguoiNhanThongBao(models.Model):
    _name = 'quanly.nguoinhanthongbao'
    _table = 'nguoinhanthongbao'
    _description = 'Người nhận thông báo'
    _rec_name = 'nguoi_nhan_id'

    thong_bao_id = fields.Many2one(
        'quanly.thongbao',
        string='Thông báo',
        required=True,
        ondelete='cascade'
    )
    nguoi_nhan_id = fields.Many2one(
        'res.users',
        string='Người nhận',
        required=True,
        ondelete='cascade'
    )
    da_doc = fields.Boolean(string='Đã đọc', default=False)
    ngay_doc = fields.Datetime(string='Thời gian đọc', readonly=True)

    _sql_constraints = [
        ('thong_bao_nguoi_nhan_uniq', 'unique(thong_bao_id, nguoi_nhan_id)', 'Người dùng đã có trong danh sách nhận thông báo.'),
    ]

    def _is_bcn(self):
        return self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem')

    def write(self, vals):
        if not self._is_bcn():
            if any(record.nguoi_nhan_id != self.env.user for record in self):
                raise AccessError(_('Bạn chỉ được cập nhật trạng thái đọc của chính mình.'))
            if vals != {'da_doc': True}:
                raise AccessError(_('Bạn chỉ được cập nhật trạng thái đã đọc.'))
            vals = dict(vals, ngay_doc=fields.Datetime.now())
        return super().write(vals)

    def action_danh_dau_da_doc(self):
        unread_records = self.filtered(
            lambda record: record.nguoi_nhan_id == self.env.user and not record.da_doc
        )
        if unread_records:
            unread_records.write({'da_doc': True})


class TinNhan(models.Model):
    _inherit = 'quanly.ui.permissions'
    _name = 'quanly.tinnhan'
    _table = 'tinnhan'
    _description = 'Tin nhắn trao đổi tiến độ đề tài'
    _rec_name = 'noi_dung'
    _order = 'ngay_gui asc'

    de_tai_id = fields.Many2one('quanly.detai', string='Đề tài', required=True, ondelete='cascade')
    nguoi_gui_id = fields.Many2one('res.users', string='Người gửi', default=lambda self: self.env.user, required=True)
    noi_dung = fields.Text(string='Nội dung tin nhắn', required=True)
    da_doc = fields.Boolean(string='Đã đọc', default=False)
    ngay_gui = fields.Datetime(string='Thời gian gửi', default=fields.Datetime.now, readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        is_bcn = self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem')
        for vals in vals_list:
            de_tai = self.env['quanly.detai'].browse(vals.get('de_tai_id'))
            if not de_tai.exists():
                raise UserError(_('Cần chọn đề tài hợp lệ.'))
            if not is_bcn and self.env.user not in (de_tai.sinh_vien_id.user_id | de_tai.giang_vien_huong_dan_id.user_id):
                raise AccessError(_('Chỉ sinh viên thực hiện hoặc giảng viên hướng dẫn được gửi tin nhắn.'))
            vals['nguoi_gui_id'] = self.env.user.id
            vals['da_doc'] = False
        return super().create(vals_list)

    def write(self, vals):
        if set(vals) & {'de_tai_id', 'nguoi_gui_id', 'ngay_gui'}:
            raise UserError(_('Không được thay đổi đề tài, người gửi hoặc thời gian gửi tin nhắn.'))
        if not self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem'):
            if any(rec.nguoi_gui_id != self.env.user for rec in self) or not set(vals).issubset({'noi_dung'}):
                raise AccessError(_('Bạn chỉ được sửa nội dung tin nhắn do mình gửi.'))
        if 'noi_dung' in vals:
            vals = dict(vals, da_doc=False)
        return super().write(vals)

    def action_danh_dau_da_doc(self):
        for rec in self:
            recipients = rec.de_tai_id.sinh_vien_id.user_id | rec.de_tai_id.giang_vien_huong_dan_id.user_id
            if self.env.user not in recipients or rec.nguoi_gui_id == self.env.user:
                raise AccessError(_('Chỉ người nhận mới được đánh dấu tin nhắn đã đọc.'))
        unread = self.filtered(lambda rec: not rec.da_doc)
        if unread:
            super(TinNhan, unread).write({'da_doc': True})

