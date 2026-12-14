# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import AccessError, ValidationError, UserError
import pytz
from markupsafe import Markup
from datetime import datetime, time

class DotBaoCao(models.Model):
    _inherit = 'quanly.ui.permissions'
    _name = 'quanly.dotbaocao'
    _table = 'dotbaocao'
    _description = 'Đợt nộp báo cáo tiến độ'
    _rec_name = 'ten_dot_bao_cao'
    _order = 'thu_tu asc, han_nop asc'

    dot_do_an_id = fields.Many2one('quanly.dotdoan', string='Đợt đồ án', required=True, ondelete='cascade')
    ten_dot_bao_cao = fields.Char(string='Tên đợt báo cáo', required=True)
    noi_dung_yeu_cau = fields.Html(string='Nội dung yêu cầu nộp')
    thu_tu = fields.Integer(string='Thứ tự đợt', default=1, required=True)
    han_nop = fields.Date(string='Hạn nộp cuối cùng', required=True)
    ngay_mo = fields.Datetime(string='Mở nhận bài lúc', help='Để trống để nhận bài ngay. Trước giờ mở, sinh viên vẫn được lưu nháp.')
    han_nop_luc = fields.Datetime(string='Hạn nộp có giờ', help='Nếu có giờ cụ thể, ngày hạn nộp tự đồng bộ theo giờ Việt Nam. Sau hạn này bài được đánh dấu trễ.')
    ngay_dong = fields.Datetime(string='Ngừng nhận bài lúc', help='Sau thời điểm này hệ thống chặn nộp cả bài đầu và bản sửa. Để trống nếu vẫn nhận bài trễ.')
    can_mem = fields.Boolean('Yêu cầu bản mềm', default=True)
    can_cung = fields.Boolean('Yêu cầu bản cứng')
    bat_buoc = fields.Boolean('Bắt buộc để xét bảo vệ', default=True)
    nop_muon = fields.Boolean('Cho phép nộp trễ', default=True)
    nguoi_duyet = fields.Selection([('gvhd','GVHD'),('admin','Admin')], required=True, default='gvhd', string='Người đánh giá')
    mau_ids = fields.Many2many('ir.attachment','datn_period_files',string='Tài liệu hướng dẫn')

    @api.constrains('can_mem','can_cung','la_ban_cuoi','bat_buoc','dot_do_an_id')
    def _check_requirements(self):
        for r in self:
            if not r.can_mem and not r.can_cung:
                raise ValidationError(_('Chọn ít nhất một hình thức nộp.'))
            if r.la_ban_cuoi and (not r.can_mem or not r.bat_buoc):
                raise ValidationError(_('Quyển cuối phải có bản mềm và bắt buộc để xét bảo vệ.'))
            if r.la_ban_cuoi:
                r.dot_do_an_id._serialize_choices()
                if self.search_count([('dot_do_an_id','=',r.dot_do_an_id.id),('la_ban_cuoi','=',True)]) > 1:
                    raise ValidationError(_('Đợt đã có mốc quyển báo cáo cuối cùng.'))

    def action_missing(self):
        self.ensure_one()
        self.check_access('write')
        submitted = self.bao_cao_ids.filtered(lambda r:r.la_ban_moi_nhat and r.trang_thai not in ('nhap','da_thu_hoi')).de_tai_id.dang_ky_id
        return {'type':'ir.actions.act_window', 'name':_('Chưa nộp · %s',self.ten_dot_bao_cao),
                'res_model':'quanly.dangky','views':[(False,'list'),(False,'form')],
                'domain':[('dot_do_an_id','=',self.dot_do_an_id.id),('trang_thai','=','da_duyet'),('id','not in',submitted.ids)]}

    def action_remind(self):
        self.ensure_one()
        self.check_access('write')
        self.dot_do_an_id._check_open()
        done = self.bao_cao_ids.filtered(lambda r:r.la_ban_moi_nhat and r.trang_thai in ('dat','dang_cho')
            and (not self.can_cung or r.nhan_luc)).de_tai_id.sinh_vien_id
        students = self.dot_do_an_id.dang_ky_ids.filtered(lambda r:r.trang_thai=='da_duyet').sinh_vien_id - done
        self.env['quanly.thongbao']._notify_users(students.user_id, _('Nhắc nộp · %s', self.ten_dot_bao_cao),
            _('Kiểm tra tệp và bản cứng cần nộp trước %s.', self.han_nop.strftime('%d/%m/%Y')))
        return {'type':'ir.actions.client','tag':'display_notification','params':{'message':_('Đã nhắc %s sinh viên.',len(students)), 'type':'success'}}

    la_ban_cuoi = fields.Boolean(string='Là bản nộp hoàn thiện (Bản cuối)', default=False)

    bao_cao_ids = fields.One2many('quanly.baocao', 'dot_bao_cao_id', string='Danh sách bài nộp')
    de_tai_cua_toi_id = fields.Many2one('quanly.detai', compute='_compute_my_submission', string='Đề tài của tôi')
    bai_nop_moi_nhat_id = fields.Many2one('quanly.baocao', compute='_compute_my_submission', string='Bài nộp mới nhất')
    ban_nhap_cua_toi_id = fields.Many2one('quanly.baocao', compute='_compute_my_submission', string='Bản nháp của tôi')
    trang_thai_bai_nop = fields.Selection([
        ('chua_nop', 'Chưa nộp'), ('nhap', 'Đang soạn bản nháp'), ('da_thu_hoi', 'Đã thu hồi'), ('dang_cho', 'Chờ đánh giá'),
        ('dat', 'Đạt yêu cầu'), ('can_sua', 'Cần sửa và nộp lại'), ('khong_dat', 'Không đạt'),
    ], compute='_compute_my_submission', string='Bài nộp của tôi')
    duoc_nop_bao_cao = fields.Boolean(compute='_compute_my_submission')

    def _is_student_actor(self):
        return self.env.user.has_group('quanly_datn.group_datn_sinh_vien') and not (
            self.env.user.has_group('quanly_datn.group_datn_giang_vien')
            or self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem')
        )

    @api.depends_context('uid')
    @api.depends('dot_do_an_id.trang_thai', 'dot_do_an_id.dang_ky_ids.de_tai_ids.trang_thai',
                 'bao_cao_ids.trang_thai', 'bao_cao_ids.ngay_nop')
    def _compute_my_submission(self):
        topics, latest, drafts = {}, {}, {}
        if self._is_student_actor():
            own_topics = self.env['quanly.detai'].search([
                ('dot_do_an_id', 'in', self.mapped('dot_do_an_id').ids),
                ('sinh_vien_id.user_id', '=', self.env.uid),
            ])
            topics = {topic.dot_do_an_id.id: topic for topic in own_topics}
            reports = self.env['quanly.baocao'].search([
                ('de_tai_id', 'in', own_topics.ids), ('dot_bao_cao_id', 'in', self.ids),
            ], order='phien_ban desc, id desc')
            for report in reports:
                (drafts if report.trang_thai == 'nhap' else latest).setdefault(report.dot_bao_cao_id.id, report)
        for period in self:
            topic = topics.get(period.dot_do_an_id.id)
            report = latest.get(period.id)
            period.de_tai_cua_toi_id = topic or False
            period.bai_nop_moi_nhat_id = report or False
            period.ban_nhap_cua_toi_id = drafts.get(period.id) or False
            period.trang_thai_bai_nop = 'nhap' if drafts.get(period.id) else report.trang_thai if report else 'chua_nop'
            period.duoc_nop_bao_cao = bool(topic and topic.trang_thai == 'dang_thuc_hien'
                and period.dot_do_an_id.trang_thai in ('dang_thuc_hien', 'dang_bao_ve')
                and (drafts.get(period.id) or not report or report.trang_thai in ('can_sua', 'khong_dat', 'da_thu_hoi')))

    def action_nop_bao_cao(self):
        self.ensure_one()
        self.check_access('read')
        if not self._is_student_actor():
            raise AccessError(_('Chỉ sinh viên được nộp báo cáo cho đề tài của mình.'))
        if not self.duoc_nop_bao_cao:
            raise UserError(_('Chỉ nộp báo cáo sau khi được giao đề tài, đợt bắt đầu thực hiện và đề tài còn đang thực hiện.'))
        if self.ban_nhap_cua_toi_id:
            return self.ban_nhap_cua_toi_id._open_form()
        return {
            'type': 'ir.actions.act_window', 'name': _('Chuẩn bị báo cáo: %s', self.ten_dot_bao_cao),
            'res_model': 'quanly.baocao', 'views': [(self.env.ref('quanly_datn.view_baocao_form').id, 'form')],
            'target': 'current', 'context': {
                'default_de_tai_id': self.de_tai_cua_toi_id.id, 'default_dot_bao_cao_id': self.id,
            },
        }

    def _due_datetime(self):
        self.ensure_one()
        if self.han_nop_luc:
            return self.han_nop_luc
        local = pytz.timezone('Asia/Ho_Chi_Minh').localize(datetime.combine(self.han_nop, time(23, 59, 59)))
        return local.astimezone(pytz.UTC).replace(tzinfo=None)

    def _check_submission_window(self):
        self.ensure_one()
        now = fields.Datetime.now()
        if self.ngay_mo and now < self.ngay_mo:
            raise UserError(_('Mốc báo cáo chưa mở nhận bài. Bạn vẫn có thể chuẩn bị bản nháp.'))
        if (not self.nop_muon and now > self._due_datetime()) or (self.ngay_dong and now > self.ngay_dong):
            raise UserError(_('Mốc báo cáo đã ngừng nhận bài. Liên hệ Khoa nếu cần gia hạn.'))

    @api.onchange('han_nop_luc')
    def _onchange_due_time(self):
        for period in self:
            if period.han_nop_luc:
                period.han_nop = pytz.UTC.localize(period.han_nop_luc).astimezone(pytz.timezone('Asia/Ho_Chi_Minh')).date()

    @api.model
    def _timeline_values(self, vals):
        values = dict(vals)
        if values.get('han_nop_luc'):
            due = fields.Datetime.to_datetime(values['han_nop_luc'])
            values['han_nop'] = pytz.UTC.localize(due).astimezone(pytz.timezone('Asia/Ho_Chi_Minh')).date()
        return values

    @api.constrains('ngay_mo', 'han_nop', 'han_nop_luc', 'ngay_dong')
    def _check_timeline(self):
        for period in self:
            due = period._due_datetime()
            if period.han_nop_luc and period.han_nop != pytz.UTC.localize(due).astimezone(pytz.timezone('Asia/Ho_Chi_Minh')).date():
                raise ValidationError(_('Ngày hạn nộp phải trùng với hạn nộp có giờ. Hãy sửa hạn có giờ hoặc bỏ giờ cụ thể trước khi đổi ngày.'))
            if (period.ngay_mo and period.ngay_mo > due) or (period.ngay_dong and period.ngay_dong < due):
                raise ValidationError(_('Thời điểm mở phải trước hạn nộp; thời điểm đóng không được trước hạn nộp.'))

    def action_open_submissions(self):
        self.ensure_one()
        self.check_access('read')
        if not self.env.user.has_group('quanly_datn.group_datn_giang_vien'):
            raise AccessError(_('Chỉ giảng viên và Ban Chủ nhiệm Khoa được mở danh sách duyệt báo cáo.'))
        return {
            'type': 'ir.actions.act_window', 'name': _('Bài nộp: %s', self.ten_dot_bao_cao),
            'res_model': 'quanly.baocao',
            'views': [(self.env.ref('quanly_datn.view_baocao_tree').id, 'list'),
                      (self.env.ref('quanly_datn.view_baocao_form').id, 'form')],
            'target': 'current', 'domain': [('dot_bao_cao_id', '=', self.id)],
            'context': {'create': False},
        }

    def _notify_report_periods(self, updated=False):
        """Use the existing official announcement/receipt flow, attributed to staff."""
        sender = self.env.user
        if self.env.su and not sender.has_group('quanly_datn.group_datn_ban_chu_nhiem'):
            sender = self.env.ref('base.user_admin')
        announcements = self.env['quanly.thongbao'].with_user(sender)
        for period in self:
            if period.dot_do_an_id.trang_thai == 'ket_thuc':
                continue
            if not updated and announcements.search_count([('dot_bao_cao_id', '=', period.id)]):
                continue
            title = _('Cập nhật mốc báo cáo: %s', period.ten_dot_bao_cao) if updated else _('Kế hoạch nộp báo cáo: %s', period.ten_dot_bao_cao)
            announcements.create({
                'tieu_de': title, 'dot_do_an_id': period.dot_do_an_id.id, 'dot_bao_cao_id': period.id,
                'noi_dung': Markup('<p>Đợt đồ án: <strong>%s</strong>.</p><p>Mốc báo cáo: <strong>%s</strong>; hạn nộp: <strong>%s</strong>.</p><p>%s</p><p>Sinh viên vào <strong>Tổng quan → Việc cần làm</strong> hoặc <strong>Đợt đồ án của tôi → Chuẩn bị báo cáo</strong>. Tải tệp và lưu nháp; bấm <strong>Nộp báo cáo</strong> khi hoàn tất. Bài đã nộp được chuyển tới người đánh giá.</p>') % (
                    period.dot_do_an_id.ten_dot, period.ten_dot_bao_cao,
                    period._due_datetime().replace(tzinfo=pytz.UTC).astimezone(pytz.timezone('Asia/Ho_Chi_Minh')).strftime('%d/%m/%Y %H:%M'), period.noi_dung_yeu_cau or 'Nộp báo cáo theo yêu cầu của Khoa và GVHD.',
                ),
            })

    _sql_constraints = [
        ('dot_thu_tu_uniq', 'unique(dot_do_an_id, thu_tu)', 'Thứ tự đợt báo cáo đã tồn tại trong đợt đồ án!'),
    ]

    @api.constrains('thu_tu')
    def _check_thu_tu(self):
        for rec in self:
            if rec.thu_tu < 1:
                raise ValidationError(_('Thứ tự đợt báo cáo phải lớn hơn 0.'))

    @api.onchange('dot_do_an_id')
    def _next_position(self):
        for period in self:
            if not period._origin and period.dot_do_an_id and not period._is_student_actor():
                period.thu_tu = max(period.dot_do_an_id.dot_bao_cao_ids.mapped('thu_tu'),default=0)+1

    def _bind_templates(self):
        for period in self:
            for file in period.mau_ids.sudo():
                if file.res_model == period._name and file.res_id == period.id:
                    continue
                if file.create_uid != self.env.user or file.res_model not in (False,period._name) or file.res_id or file.res_field:
                    raise AccessError(_('Chỉ dùng tệp tải lên cho mốc này.'))
                file.write({'res_model':period._name,'res_id':period.id,'public':False})

    def _check_edit_periods(self, batches):
        batches._check_open()
        if self.env['quanly.detai'].sudo().search_count([
            ('dot_do_an_id', 'in', batches.ids), ('trang_thai', 'not in', ['dang_thuc_hien', 'khong_duoc_bao_ve'])
        ]):
            raise UserError(_('Không thể đổi các đợt báo cáo khi đã có đề tài gửi yêu cầu bảo vệ.'))

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [self._timeline_values(vals) for vals in vals_list]
        for vals in vals_list:
            self._check_edit_periods(self.env['quanly.dotdoan'].browse(vals.get('dot_do_an_id')))
        records = super().create(vals_list)
        records._bind_templates()
        records._notify_report_periods()
        return records

    def write(self, vals):
        vals = self._timeline_values(vals)
        self.mapped('dot_do_an_id')._check_open()
        if 'dot_do_an_id' in vals and any(period.dot_do_an_id.id != vals['dot_do_an_id'] for period in self):
            if self.mapped('bao_cao_ids') or self.env['quanly.thongbao'].search_count([('dot_bao_cao_id', 'in', self.ids)]):
                raise UserError(_('Không thể chuyển mốc báo cáo đã có bài nộp hoặc thông báo sang đợt đồ án khác.'))
        if set(vals) & {'can_mem','can_cung','nguoi_duyet','bat_buoc','la_ban_cuoi'} and self.mapped('bao_cao_ids'):
            raise UserError(_('Đã có bài nộp. Không đổi hình thức, người duyệt hoặc điều kiện xét bảo vệ.'))
        if set(vals) & {'dot_do_an_id', 'thu_tu', 'la_ban_cuoi','bat_buoc'}:
            self._check_edit_periods(self.mapped('dot_do_an_id'))
            if vals.get('dot_do_an_id'):
                self._check_edit_periods(self.env['quanly.dotdoan'].browse(vals['dot_do_an_id']))
        planning = set(vals) & {'ten_dot_bao_cao', 'noi_dung_yeu_cau', 'han_nop', 'han_nop_luc', 'ngay_mo', 'ngay_dong', 'thu_tu', 'la_ban_cuoi'}
        changed = self.filtered(lambda rec: any(rec[name] != rec._fields[name].convert_to_cache(vals[name], rec) for name in planning))
        result = super().write(vals)
        if 'mau_ids' in vals:
            self._bind_templates()
        changed._notify_report_periods(updated=True)
        return result

    def unlink(self):
        self._check_edit_periods(self.mapped('dot_do_an_id'))
        if self.mapped('bao_cao_ids'):
            raise UserError(_('Không thể xóa đợt báo cáo đã có bài nộp.'))
        return super().unlink()


class BaoCao(models.Model):
    _inherit = 'quanly.ui.permissions'
    _name = 'quanly.baocao'
    _table = 'baocao'
    _description = 'Báo cáo tiến độ đề tài'
    _rec_name = 'ten_tep'

    @api.depends('dot_bao_cao_id.ten_dot_bao_cao','phien_ban','de_tai_id.sinh_vien_id.ho_ten')
    def _compute_display_name(self):
        for report in self:
            version = _('Lần %s',report.phien_ban) if report.phien_ban else _('Bản nháp')
            report.display_name = ' · '.join(filter(None, [report.dot_bao_cao_id.ten_dot_bao_cao,
                                            report.de_tai_id.sinh_vien_id.ho_ten,version]))
    _order = 'create_date desc, id desc'

    de_tai_id = fields.Many2one('quanly.detai', string='Đề tài', required=True, ondelete='cascade')
    dot_do_an_id = fields.Many2one(related='de_tai_id.dot_do_an_id', string='Đợt đồ án')
    dot_bao_cao_id = fields.Many2one('quanly.dotbaocao', string='Mốc báo cáo', required=True, ondelete='restrict')
    phien_ban = fields.Integer(string='Phiên bản nộp', default=0, readonly=True, copy=False)
    ten_tep = fields.Char(string='Tên tệp báo cáo', default='Bản nháp báo cáo')
    can_cung = fields.Boolean(related='dot_bao_cao_id.can_cung', string='Cần bản cứng')
    can_mem = fields.Boolean(related='dot_bao_cao_id.can_mem')
    huong_dan = fields.Html(related='dot_bao_cao_id.noi_dung_yeu_cau', string='Yêu cầu')
    tai_lieu_ids = fields.Many2many(related='dot_bao_cao_id.mau_ids', string='Tài liệu')
    tep_ids = fields.Many2many('ir.attachment','datn_report_files',string='Tệp nộp')
    nhan_luc = fields.Datetime('Đã nhận bản cứng lúc', readonly=True, copy=False)
    nguoi_nhan_id = fields.Many2one('res.users',string='Người nhận',readonly=True, copy=False)
    ghi_chu_nhan = fields.Char('Ghi chú nhận bản cứng', copy=False)
    file_bao_cao = fields.Binary(string='Tệp chính')

    def action_receive(self):
        self.check_access('write')
        if not self._is_bcn():
            raise AccessError(_('Chỉ Admin được xác nhận bản cứng.'))
        self._lock_topics()
        self.mapped('dot_do_an_id')._check_open()
        for r in self:
            if not r.can_cung or r.nhan_luc or r.trang_thai != 'dang_cho' or r._latest_submission() != r:
                raise UserError(_('Chỉ chọn bài mới nhất đang chờ nhận bản cứng.'))
        super().write({'nhan_luc':fields.Datetime.now(), 'nguoi_nhan_id':self.env.uid})

    url_tep = fields.Char(string='Đường dẫn tệp báo cáo', compute='_compute_url_tep', store=True)
    ngay_nop = fields.Datetime(string='Ngày nộp', readonly=True, copy=False)
    nop_tre = fields.Boolean(string='Nộp trễ hạn', compute='_compute_nop_tre', store=True)
    phan_hoi_gvhd = fields.Text(string='Nhận xét')
    bat_dau_duyet_luc = fields.Datetime(string='GVHD bắt đầu xử lý', readonly=True, copy=False)
    thu_hoi_luc = fields.Datetime(string='Thời gian thu hồi', readonly=True, copy=False)
    ban_truoc_id = fields.Many2one('quanly.baocao', string='Bản nộp trước', readonly=True, copy=False, ondelete='set null')
    bai_nop_moi_nhat_id = fields.Many2one('quanly.baocao', compute='_compute_workflow_actions', string='Bài nộp mới nhất')
    la_ban_moi_nhat = fields.Boolean(compute='_compute_workflow_actions', string='Bản mới nhất')
    duoc_nop_lai = fields.Boolean(compute='_compute_workflow_actions')
    duoc_sua_nhap = fields.Boolean(compute='_compute_workflow_actions')
    duoc_thu_hoi = fields.Boolean(compute='_compute_workflow_actions')
    trang_thai = fields.Selection([
        ('nhap', 'Bản nháp'), ('dang_cho', 'Đã nộp - Chờ đánh giá'),
        ('dat', 'Đạt yêu cầu'), ('can_sua', 'Cần sửa và nộp lại'),
        ('khong_dat', 'Không đạt'), ('da_thu_hoi', 'Đã thu hồi'),
    ], string='Trạng thái', default='nhap', required=True, copy=False)

    _sql_constraints = [
        ('de_tai_dot_phien_ban_uniq', 'unique(de_tai_id, dot_bao_cao_id, phien_ban)',
         'Mỗi đề tài/mốc chỉ có một bản nháp và mỗi phiên bản nộp chỉ xuất hiện một lần.'),
        ('submission_version_state', "CHECK ((trang_thai = 'nhap' AND phien_ban = 0 AND ngay_nop IS NULL) OR (trang_thai != 'nhap' AND phien_ban > 0 AND ngay_nop IS NOT NULL))",
         'Bản nháp chưa có số lần/ngày nộp; bài đã nộp phải có phiên bản và ngày nộp.'),
    ]

    def _is_bcn(self):
        return self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem')

    def _lock_topics(self):
        ids = sorted(self.mapped('de_tai_id').ids)
        if ids:
            self.env.cr.execute('SELECT id FROM detai WHERE id IN %s ORDER BY id FOR UPDATE', [tuple(ids)])

    def _check_owner(self):
        self.check_access('read')
        if not self.env['quanly.dotbaocao']._is_student_actor() or any(
            report.de_tai_id.sinh_vien_id.user_id != self.env.user for report in self
        ):
            raise AccessError(_('Chỉ sinh viên thực hiện đề tài được thao tác bản nháp và bài nộp của mình.'))

    def _check_execution(self):
        self.mapped('dot_do_an_id')._check_open()
        if any(r.de_tai_id.trang_thai != 'dang_thuc_hien' or r.dot_do_an_id.trang_thai not in ('dang_thuc_hien', 'dang_bao_ve') for r in self):
            raise UserError(_('Chỉ chuẩn bị/nộp báo cáo khi đợt và đề tài đang thực hiện.'))

    def _latest_submission(self):
        self.ensure_one()
        return self.search([
            ('de_tai_id', '=', self.de_tai_id.id), ('dot_bao_cao_id', '=', self.dot_bao_cao_id.id),
            ('trang_thai', '!=', 'nhap'),
        ], order='phien_ban desc, id desc', limit=1)

    def _within_withdrawal_deadline(self):
        self.ensure_one()
        now = fields.Datetime.now()
        period = self.dot_bao_cao_id
        if period.han_nop_luc:
            return now <= period.han_nop_luc and (not period.ngay_dong or now <= period.ngay_dong)
        local_day = pytz.UTC.localize(now).astimezone(pytz.timezone('Asia/Ho_Chi_Minh')).date()
        return local_day <= period.han_nop and (not period.ngay_dong or now <= period.ngay_dong)

    @api.depends_context('uid')
    @api.depends('trang_thai', 'bat_dau_duyet_luc', 'phan_hoi_gvhd', 'de_tai_id.trang_thai',
                 'de_tai_id.sinh_vien_id.user_id', 'de_tai_id.dot_do_an_id.trang_thai',
                 'de_tai_id.bao_cao_ids.trang_thai', 'de_tai_id.bao_cao_ids.phien_ban',
                 'de_tai_id.bao_cao_ids.dot_bao_cao_id', 'dot_bao_cao_id.han_nop',
                 'dot_bao_cao_id.han_nop_luc', 'dot_bao_cao_id.ngay_dong')
    def _compute_workflow_actions(self):
        latest = {}
        topic_ids = self.mapped('de_tai_id')._origin.ids
        period_ids = self.mapped('dot_bao_cao_id')._origin.ids
        if topic_ids and period_ids:
            for report in self.search([
                ('de_tai_id', 'in', topic_ids),
                ('dot_bao_cao_id', 'in', period_ids), ('trang_thai', '!=', 'nhap'),
            ], order='phien_ban desc, id desc'):
                latest.setdefault((report.de_tai_id.id, report.dot_bao_cao_id.id), report)
        student = self.env['quanly.dotbaocao']._is_student_actor()
        for report in self:
            newest = latest.get((report.de_tai_id._origin.id, report.dot_bao_cao_id._origin.id))
            report.bai_nop_moi_nhat_id = newest or False
            # onchange wraps saved rows in NewId. Compare their persisted origin,
            # so typing feedback never turns the current report into "history".
            report.la_ban_moi_nhat = bool(newest and newest == report._origin)
            active = bool(student and report.de_tai_id.sinh_vien_id.user_id == self.env.user
                and report.de_tai_id.trang_thai == 'dang_thuc_hien'
                and report.dot_do_an_id.trang_thai in ('dang_thuc_hien', 'dang_bao_ve'))
            report.duoc_sua_nhap = active and report.trang_thai == 'nhap'
            report.duoc_nop_lai = active and report.la_ban_moi_nhat and report.trang_thai in ('can_sua', 'khong_dat', 'da_thu_hoi')
            report.duoc_thu_hoi = bool(active and report.la_ban_moi_nhat and report.trang_thai == 'dang_cho'
                and not report.nhan_luc and not report.bat_dau_duyet_luc and not report.phan_hoi_gvhd and report._within_withdrawal_deadline())

    @api.depends('file_bao_cao', 'ten_tep','tep_ids')
    def _compute_url_tep(self):
        for report in self:
            report.url_tep = f'/web/content?model=quanly.baocao&id={report.id}&field=file_bao_cao&filename_field=ten_tep&download=true' if report.id and report.file_bao_cao else (f"/web/content/{report.tep_ids[0].id}?download=true" if report.tep_ids else False)

    @api.constrains('de_tai_id', 'dot_bao_cao_id', 'ban_truoc_id')
    def _check_report_links(self):
        for report in self:
            if report.dot_bao_cao_id.dot_do_an_id != report.de_tai_id.dot_do_an_id:
                raise ValidationError(_('Mốc báo cáo phải thuộc cùng đợt đồ án với đề tài.'))
            if report.ban_truoc_id and (report.ban_truoc_id.de_tai_id != report.de_tai_id or report.ban_truoc_id.dot_bao_cao_id != report.dot_bao_cao_id or report.ban_truoc_id == report):
                raise ValidationError(_('Bản nộp trước phải thuộc đúng đề tài và mốc báo cáo.'))

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access('create')
        if not self.env.su and not self.env['quanly.dotbaocao']._is_student_actor():
            raise AccessError(_('Chỉ sinh viên tạo bản nháp cho đề tài của mình.'))
        for vals in vals_list:
            vals.setdefault('de_tai_id', self.env.context.get('default_de_tai_id'))
            vals.setdefault('dot_bao_cao_id', self.env.context.get('default_dot_bao_cao_id'))
            topic = self.env['quanly.detai'].browse(vals['de_tai_id']).exists()
            period = self.env['quanly.dotbaocao'].browse(vals['dot_bao_cao_id']).exists()
            if not topic or not period:
                raise ValidationError(_('Cần chọn đề tài và mốc báo cáo.'))
            topic.check_access('read')
            period.check_access('read')
            if not self.env.su and topic.sinh_vien_id.user_id != self.env.user:
                raise AccessError(_('Bạn chỉ được tạo bản nháp cho đề tài của mình.'))
            if topic.dot_do_an_id != period.dot_do_an_id:
                raise ValidationError(_('Mốc báo cáo phải thuộc cùng đợt đồ án với đề tài.'))
            if topic.trang_thai != 'dang_thuc_hien' or topic.dot_do_an_id.trang_thai not in ('dang_thuc_hien', 'dang_bao_ve'):
                raise UserError(_('Chỉ tạo bản nháp khi đề tài và đợt đang thực hiện.'))
            if vals.get('trang_thai', 'nhap') != 'nhap' or vals.get('phien_ban', 0) != 0 or vals.get('ngay_nop') or vals.get('phan_hoi_gvhd') or vals.get('bat_dau_duyet_luc') or vals.get('thu_hoi_luc'):
                raise AccessError(_('Ngày nộp, phiên bản và kết quả do hệ thống xác nhận bằng nút nghiệp vụ.'))
            self.env.cr.execute('SELECT id FROM detai WHERE id=%s FOR UPDATE', [topic.id])
            if self.search_count([('de_tai_id', '=', topic.id), ('dot_bao_cao_id', '=', period.id), ('trang_thai', '=', 'nhap')]):
                raise UserError(_('Bạn đã có bản nháp ở mốc này. Hãy mở bản nháp hiện có để tiếp tục.'))
            latest = self.search([('de_tai_id', '=', topic.id), ('dot_bao_cao_id', '=', period.id),
                                  ('trang_thai', '!=', 'nhap')], order='phien_ban desc, id desc', limit=1)
            if latest and latest.trang_thai not in ('can_sua', 'khong_dat', 'da_thu_hoi'):
                raise UserError(_('Bài mới nhất đang chờ duyệt hoặc đã đạt. Chỉ chuẩn bị bản sửa khi bài được thu hồi hoặc GVHD yêu cầu.'))
            source = vals.get('ban_truoc_id') or self.env.context.get('datn_revision_from_id') or self.env.context.get('default_ban_truoc_id')
            vals.update(nhan_luc=False, nguoi_nhan_id=False, ghi_chu_nhan=False)
            vals.update({'trang_thai': 'nhap', 'phien_ban': 0, 'ngay_nop': False, 'phan_hoi_gvhd': False,
                         'bat_dau_duyet_luc': False, 'thu_hoi_luc': False, 'ban_truoc_id': source or False})
            vals.pop('url_tep', None)
        reports = super().create(vals_list)
        reports._attach_files()
        return reports

    def _attach_files(self):
        for report in self:
            for attachment in report.tep_ids.sudo():
                if attachment.create_uid != self.env.user or attachment.res_model not in (False, report._name) or attachment.res_field:
                    raise AccessError(_('Chỉ dùng tệp bạn tải lên cho báo cáo này.'))
                if attachment.res_id and attachment.res_id != report.id:
                    raise AccessError(_('Tệp đã thuộc báo cáo khác.'))
                else:
                    attachment.write({'res_id':report.id,'res_model':report._name,'public':False})

    def action_luu_nhap(self):
        self._check_owner()
        self._check_execution()
        if any(r.trang_thai != 'nhap' for r in self):
            raise UserError(_('Chỉ sửa tệp và lưu khi bài còn là bản nháp.'))
        return {'type': 'ir.actions.client', 'tag': 'display_notification', 'params': {
            'title': _('Đã lưu bản nháp'), 'message': _('Bấm Nộp báo cáo khi bạn đã hoàn tất.'), 'type': 'success',
        }}

    def action_nop_bao_cao(self):
        self.ensure_one()
        self._check_owner()
        self._lock_topics()
        self._check_execution()
        if self.trang_thai != 'nhap':
            raise UserError(_('Bài đã được nộp. Hãy xem trạng thái hiện tại.'))
        if self.can_mem and not self.tep_ids and not (self.file_bao_cao and (self.ten_tep or '').strip()):
            raise ValidationError(_('Cần tải lên tệp báo cáo và có tên tệp trước khi nộp.'))
        self.dot_bao_cao_id._check_submission_window()
        latest = self._latest_submission()
        if latest and latest.trang_thai not in ('can_sua', 'khong_dat', 'da_thu_hoi'):
            raise UserError(_('Bài mới nhất đang chờ duyệt hoặc đã đạt. Thu hồi bài chưa được xử lý hoặc chờ GVHD yêu cầu sửa.'))
        if self.ban_truoc_id and self.ban_truoc_id != latest:
            raise UserError(_('Đã có phiên bản mới hơn. Hãy xem bản mới nhất trước khi nộp.'))
        label = self.ten_tep if self.file_bao_cao else (', '.join(self.tep_ids.mapped('name')) or _('Bản cứng'))
        super().write({'ten_tep':label,'trang_thai': 'dang_cho', 'phien_ban': (latest.phien_ban or 0) + 1,
                       'ngay_nop': fields.Datetime.now(), 'bat_dau_duyet_luc': False})
        self.env['quanly.thongbao']._create_report_event(self, 'submitted')
        return self._open_form()

    def action_thu_hoi(self):
        self.ensure_one()
        self._check_owner()
        self._lock_topics()
        self._check_execution()
        if self.trang_thai != 'dang_cho' or self._latest_submission() != self or self.nhan_luc or self.bat_dau_duyet_luc or self.phan_hoi_gvhd:
            raise UserError(_('Chỉ thu hồi bài mới nhất đang chờ duyệt và GVHD chưa bắt đầu xử lý.'))
        if not self._within_withdrawal_deadline():
            raise UserError(_('Đã quá hạn thu hồi. Bạn có thể nộp bản sửa khi GVHD yêu cầu.'))
        if self.search_count([('de_tai_id', '=', self.de_tai_id.id), ('dot_bao_cao_id', '=', self.dot_bao_cao_id.id), ('trang_thai', '=', 'nhap')]):
            raise UserError(_('Bạn đã có bản nháp ở mốc này. Hãy xử lý bản nháp trước khi thu hồi.'))
        super().write({'trang_thai': 'da_thu_hoi', 'thu_hoi_luc': fields.Datetime.now()})
        draft = self.create({'de_tai_id': self.de_tai_id.id, 'dot_bao_cao_id': self.dot_bao_cao_id.id,
                             'ten_tep': self.ten_tep, 'file_bao_cao': self.file_bao_cao, 'tep_ids': [fields.Command.set([f.copy({'res_id':0}).id for f in self.tep_ids])], 'ban_truoc_id': self.id})
        self.env['quanly.thongbao']._create_report_event(self, 'withdrawn')
        return draft._open_form()

    def _open_form(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_window', 'name': _('Báo cáo tiến độ'), 'res_model': self._name,
                'res_id': self.id, 'views': [(self.env.ref('quanly_datn.view_baocao_form').id, 'form')],
                'target': 'current', 'context': {'create': False}}

    def action_xem_ban_moi_nhat(self):
        self.ensure_one()
        self.check_access('read')
        latest = self._latest_submission()
        if not latest:
            raise UserError(_('Chưa có bài nộp ở mốc này.'))
        return latest._open_form()

    def action_nop_lai(self):
        self.ensure_one()
        self._check_owner()
        self._check_execution()
        if self._latest_submission() != self or self.trang_thai not in ('can_sua', 'khong_dat', 'da_thu_hoi'):
            raise UserError(_('Hãy mở bản mới nhất được yêu cầu sửa hoặc đã thu hồi để tiếp tục.'))
        action = self.dot_bao_cao_id.action_nop_bao_cao()
        if action.get('res_id'):
            draft = self.browse(action['res_id'])
            super(BaoCao, draft).write({'ban_truoc_id': self.id})
        else:
            action['context']['default_ban_truoc_id'] = self.id
        action['name'] = _('Chuẩn bị bản sửa báo cáo')
        return action

    def _check_can_review(self):
        self.check_access('write')
        for r in self:
            if not (r._is_bcn() if r.dot_bao_cao_id.nguoi_duyet == 'admin' else r.de_tai_id.giang_vien_huong_dan_id.user_id == self.env.user):
                raise AccessError(_('Bạn không phải người đánh giá mốc báo cáo này.'))
        self.mapped('dot_do_an_id')._check_open()
        for report in self:
            if report.trang_thai in ('nhap', 'da_thu_hoi') or report._latest_submission() != report:
                raise UserError(_('Chỉ nhận xét bài mới nhất đã nộp; bản nháp, bản thu hồi và lịch sử chỉ để xem.'))
            if report.de_tai_id.trang_thai in ('cho_bao_ve', 'da_bao_ve', 'da_luu_chieu'):
                raise UserError(_('Báo cáo đã dùng để xác nhận bảo vệ, không thể sửa đánh giá hoặc bài nộp.'))

    def action_nhan_xet(self):
        self.ensure_one()
        self._lock_topics()
        self._check_can_review()
        if not self.bat_dau_duyet_luc:
            super().write({'bat_dau_duyet_luc': fields.Datetime.now()})
        return self._open_form()

    def write(self, vals):
        self.check_access('write')
        if set(vals) == {'ghi_chu_nhan'} and self._is_bcn() and all(r.can_cung and r.trang_thai == 'dang_cho' for r in self):
            self.mapped('dot_do_an_id')._check_open()
            return super().write(vals)
        if self.env['quanly.dotbaocao']._is_student_actor():
            self._check_owner()
            if any(r.trang_thai != 'nhap' for r in self) or not set(vals).issubset({'ten_tep', 'file_bao_cao','tep_ids'}):
                raise AccessError(_('Sinh viên chỉ sửa tệp/tên tệp trong bản nháp. Dùng nút nghiệp vụ để nộp hoặc thu hồi.'))
            self._check_execution()
            result = super().write(vals)
            if 'tep_ids' in vals:
                self._attach_files()
            return result
        self._lock_topics()
        self._check_can_review()
        if vals.get('trang_thai') == 'dat' and any(r.can_cung and not r.nhan_luc for r in self):
            raise UserError(_('Chờ Admin xác nhận đã nhận bản cứng.'))
        if not set(vals).issubset({'phan_hoi_gvhd', 'trang_thai'}) or ('trang_thai' in vals and vals['trang_thai'] not in ('dat', 'can_sua', 'khong_dat')):
            raise AccessError(_('GVHD chỉ cập nhật nhận xét và kết quả đánh giá; tệp đã nộp không được ghi đè.'))
        changed = self.filtered(lambda r: any(r[name] != value for name, value in vals.items()))
        values = dict(vals)
        if changed:
            values['bat_dau_duyet_luc'] = fields.Datetime.now()
        result = super().write(values)
        if vals.get('trang_thai') in ('can_sua', 'khong_dat'):
            changed.mapped('de_tai_id')._return_for_revision()
        for report in changed:
            if report.trang_thai in ('dat', 'can_sua', 'khong_dat'):
                self.env['quanly.thongbao']._create_report_event(report, report.trang_thai)
        return result

    def action_dat(self):
        self.ensure_one()
        self.write({'trang_thai': 'dat'})
        return self._open_form()

    def action_can_sua(self):
        self.ensure_one()
        self.write({'trang_thai': 'can_sua'})
        return self._open_form()

    def action_khong_dat(self):
        self.ensure_one()
        self.write({'trang_thai': 'khong_dat'})
        return self._open_form()

    def unlink(self):
        self.mapped('dot_do_an_id')._check_open()
        if any(r.trang_thai != 'nhap' for r in self):
            raise UserError(_('Chỉ xóa bản nháp. Bài đã nộp và lịch sử thu hồi được giữ lại.'))
        if not self._is_bcn():
            self._check_owner()
        return super().unlink()

    def _unlink_for_withdrawal(self):
        self.check_access('unlink')
        self.mapped('de_tai_id')._check_can_withdraw()
        return super().unlink()

    @api.depends('ngay_nop', 'dot_bao_cao_id.han_nop', 'dot_bao_cao_id.han_nop_luc')
    def _compute_nop_tre(self):
        for report in self:
            if report.ngay_nop and report.dot_bao_cao_id.han_nop_luc:
                report.nop_tre = report.ngay_nop > report.dot_bao_cao_id.han_nop_luc
            elif report.ngay_nop and report.dot_bao_cao_id.han_nop:
                report.nop_tre = pytz.UTC.localize(report.ngay_nop).astimezone(pytz.timezone('Asia/Ho_Chi_Minh')).date() > report.dot_bao_cao_id.han_nop
            else:
                report.nop_tre = False


class ReportAttachment(models.Model):
    _inherit = 'ir.attachment'

    def _check_report_history(self):
        ids = [a.res_id for a in self.sudo() if a.res_model == 'quanly.baocao' and a.res_id and not a.res_field]
        if ids and self.env['quanly.baocao'].sudo().search_count([('id','in',ids), ('trang_thai','!=','nhap'),
                                                             ('tep_ids','in',self.ids)]):
            raise AccessError(_('Tệp thuộc phiên bản đã nộp. Hãy tạo bản nộp mới.'))

    def write(self, vals):
        if set(vals) & {'datas','raw','name','res_id','res_model','public','res_field','type','url'}:
            self._check_report_history()
        return super().write(vals)

    def unlink(self):
        self._check_report_history()
        return super().unlink()
