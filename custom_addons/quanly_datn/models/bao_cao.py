# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import AccessError, ValidationError, UserError
import pytz
from markupsafe import Markup

class DotBaoCao(models.Model):
    _inherit = 'quanly.ui.permissions'
    _name = 'quanly.dotbaocao'
    _description = 'Đợt nộp báo cáo tiến độ'
    _rec_name = 'ten_dot_bao_cao'
    _order = 'thu_tu asc, han_nop asc'

    dot_do_an_id = fields.Many2one('quanly.dotdoan', string='Đợt đồ án', required=True, ondelete='cascade')
    ten_dot_bao_cao = fields.Char(string='Tên đợt báo cáo', required=True)
    noi_dung_yeu_cau = fields.Text(string='Nội dung yêu cầu nộp')
    thu_tu = fields.Integer(string='Thứ tự đợt', default=1, required=True)
    han_nop = fields.Date(string='Hạn nộp cuối cùng', required=True)
    la_ban_cuoi = fields.Boolean(string='Là bản nộp hoàn thiện (Bản cuối)', default=False)

    bao_cao_ids = fields.One2many('quanly.baocao', 'dot_bao_cao_id', string='Danh sách bài nộp')
    de_tai_cua_toi_id = fields.Many2one('quanly.detai', compute='_compute_my_submission', string='Đề tài của tôi')
    bai_nop_moi_nhat_id = fields.Many2one('quanly.baocao', compute='_compute_my_submission', string='Bài nộp mới nhất')
    trang_thai_bai_nop = fields.Selection([
        ('chua_nop', 'Chưa nộp'), ('dang_cho', 'Chờ GVHD duyệt'),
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
        topics, latest = {}, {}
        if self._is_student_actor():
            own_topics = self.env['quanly.detai'].search([
                ('dot_do_an_id', 'in', self.mapped('dot_do_an_id').ids),
                ('sinh_vien_id.user_id', '=', self.env.uid),
            ])
            topics = {topic.dot_do_an_id.id: topic for topic in own_topics}
            reports = self.env['quanly.baocao'].search([
                ('de_tai_id', 'in', own_topics.ids), ('dot_bao_cao_id', 'in', self.ids),
            ], order='ngay_nop desc, id desc')
            for report in reports:
                latest.setdefault(report.dot_bao_cao_id.id, report)
        for period in self:
            topic = topics.get(period.dot_do_an_id.id)
            report = latest.get(period.id)
            period.de_tai_cua_toi_id = topic or False
            period.bai_nop_moi_nhat_id = report or False
            period.trang_thai_bai_nop = report.trang_thai if report else 'chua_nop'
            period.duoc_nop_bao_cao = bool(topic and topic.trang_thai == 'dang_thuc_hien'
                and period.dot_do_an_id.trang_thai in ('dang_thuc_hien', 'dang_bao_ve'))

    def action_nop_bao_cao(self):
        self.ensure_one()
        self.check_access('read')
        if not self._is_student_actor():
            raise AccessError(_('Chỉ sinh viên được nộp báo cáo cho đề tài của mình.'))
        if not self.duoc_nop_bao_cao:
            raise UserError(_('Chỉ nộp báo cáo sau khi được giao đề tài, đợt bắt đầu thực hiện và đề tài còn đang thực hiện.'))
        return {
            'type': 'ir.actions.act_window', 'name': _('Nộp báo cáo: %s', self.ten_dot_bao_cao),
            'res_model': 'quanly.baocao', 'views': [(self.env.ref('quanly_datn.view_baocao_form').id, 'form')],
            'target': 'current', 'context': {
                'default_de_tai_id': self.de_tai_cua_toi_id.id, 'default_dot_bao_cao_id': self.id,
            },
        }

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
                'noi_dung': Markup('<p>Đợt đồ án: <strong>%s</strong>.</p><p>Mốc báo cáo: <strong>%s</strong>; hạn nộp: <strong>%s</strong>.</p><p>%s</p><p>Sinh viên vào <strong>Đợt Đồ Án → Đợt đồ án của tôi → Nộp báo cáo</strong>, chọn mốc và bấm <strong>Nộp báo cáo</strong>. Đề tài và mốc được điền sẵn; tải tệp PDF/Word rồi lưu. Bài đã nộp và phản hồi GVHD hiển thị trong danh sách mốc.</p><p>Chỉ nộp khi đã được giao đề tài và đợt bắt đầu thực hiện. Khi cần sửa, nộp phiên bản mới.</p>') % (
                    period.dot_do_an_id.ten_dot, period.ten_dot_bao_cao,
                    period.han_nop.strftime('%d/%m/%Y'), period.noi_dung_yeu_cau or 'Nộp báo cáo theo yêu cầu của Khoa và GVHD.',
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

    def _check_edit_periods(self, batches):
        batches._check_open()
        if self.env['quanly.detai'].sudo().search_count([
            ('dot_do_an_id', 'in', batches.ids), ('trang_thai', 'not in', ['dang_thuc_hien', 'khong_duoc_bao_ve'])
        ]):
            raise UserError(_('Không thể đổi các đợt báo cáo khi đã có đề tài gửi yêu cầu bảo vệ.'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._check_edit_periods(self.env['quanly.dotdoan'].browse(vals.get('dot_do_an_id')))
        records = super().create(vals_list)
        records._notify_report_periods()
        return records

    def write(self, vals):
        self.mapped('dot_do_an_id')._check_open()
        if 'dot_do_an_id' in vals and any(period.dot_do_an_id.id != vals['dot_do_an_id'] for period in self):
            if self.mapped('bao_cao_ids') or self.env['quanly.thongbao'].search_count([('dot_bao_cao_id', 'in', self.ids)]):
                raise UserError(_('Không thể chuyển mốc báo cáo đã có bài nộp hoặc thông báo sang đợt đồ án khác.'))
        if set(vals) & {'dot_do_an_id', 'thu_tu', 'la_ban_cuoi'}:
            self._check_edit_periods(self.mapped('dot_do_an_id'))
            if vals.get('dot_do_an_id'):
                self._check_edit_periods(self.env['quanly.dotdoan'].browse(vals['dot_do_an_id']))
        planning = set(vals) & {'ten_dot_bao_cao', 'noi_dung_yeu_cau', 'han_nop', 'thu_tu', 'la_ban_cuoi'}
        changed = self.filtered(lambda rec: any(rec[name] != rec._fields[name].convert_to_cache(vals[name], rec) for name in planning))
        result = super().write(vals)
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
    _description = 'Báo cáo tiến độ đề tài'
    _rec_name = 'ten_tep'
    _order = 'ngay_nop desc'

    de_tai_id = fields.Many2one('quanly.detai', string='Đề tài', required=True, ondelete='cascade')
    dot_do_an_id = fields.Many2one(related='de_tai_id.dot_do_an_id', string='Đợt đồ án')
    dot_bao_cao_id = fields.Many2one('quanly.dotbaocao', string='Đợt báo cáo', required=True, ondelete='restrict')
    phien_ban = fields.Integer(string='Phiên bản nộp', default=1)
    ten_tep = fields.Char(string='Tên tệp báo cáo', required=True)
    file_bao_cao = fields.Binary(string='Tệp đính kèm (PDF/Word)', required=True)
    url_tep = fields.Char(string='Đường dẫn tệp báo cáo', compute='_compute_url_tep', store=True)
    ngay_nop = fields.Datetime(string='Ngày nộp', default=fields.Datetime.now, readonly=True)
    nop_tre = fields.Boolean(string='Nộp trễ hạn', compute='_compute_nop_tre', store=True)
    phan_hoi_gvhd = fields.Text(string='Nhận xét / Phản hồi của GVHD')
    bai_nop_moi_nhat_id = fields.Many2one('quanly.baocao', compute='_compute_revision_actions', string='Bài nộp mới nhất')
    la_ban_moi_nhat = fields.Boolean(compute='_compute_revision_actions', string='Bản mới nhất')
    duoc_nop_lai = fields.Boolean(compute='_compute_revision_actions')
    trang_thai = fields.Selection([
        ('dang_cho', 'Đang chờ duyệt'),
        ('dat', 'Đạt yêu cầu'),
        ('can_sua', 'Cần sửa đổi nộp lại'),
        ('khong_dat', 'Không đạt')
    ], string='Trạng thái duyệt', default='dang_cho')

    _sql_constraints = [
        ('de_tai_dot_phien_ban_uniq', 'unique(de_tai_id, dot_bao_cao_id, phien_ban)', 'Phiên bản báo cáo đã tồn tại trong đợt này.'),
    ]

    @api.depends_context('uid')
    @api.depends('de_tai_id', 'dot_bao_cao_id', 'trang_thai',
                 'de_tai_id.trang_thai', 'de_tai_id.dot_do_an_id.trang_thai',
                 'de_tai_id.sinh_vien_id.user_id', 'de_tai_id.bao_cao_ids',
                 'de_tai_id.bao_cao_ids.ngay_nop', 'de_tai_id.bao_cao_ids.trang_thai',
                 'de_tai_id.bao_cao_ids.dot_bao_cao_id')
    def _compute_revision_actions(self):
        saved = self.filtered(lambda report: bool(report.id))
        latest = {}
        if saved:
            reports = self.search([
                ('de_tai_id', 'in', saved.mapped('de_tai_id').ids),
                ('dot_bao_cao_id', 'in', saved.mapped('dot_bao_cao_id').ids),
            ], order='ngay_nop desc, id desc')
            for report in reports:
                latest.setdefault((report.de_tai_id.id, report.dot_bao_cao_id.id), report)
        student = self.env['quanly.dotbaocao']._is_student_actor()
        for report in self:
            newest = latest.get((report.de_tai_id.id, report.dot_bao_cao_id.id)) if report.id else False
            report.bai_nop_moi_nhat_id = newest or False
            report.la_ban_moi_nhat = bool(newest and report == newest)
            report.duoc_nop_lai = bool(student and report.la_ban_moi_nhat
                and report.de_tai_id.sinh_vien_id.user_id == self.env.user
                and report.trang_thai in ('can_sua', 'khong_dat')
                and report.de_tai_id.trang_thai == 'dang_thuc_hien'
                and report.dot_do_an_id.trang_thai in ('dang_thuc_hien', 'dang_bao_ve'))

    def action_xem_ban_moi_nhat(self):
        self.ensure_one()
        self.check_access('read')
        if not self.bai_nop_moi_nhat_id:
            raise UserError(_('Chưa có bài nộp cho mốc báo cáo này.'))
        return {
            'type': 'ir.actions.act_window', 'name': _('Bài nộp mới nhất'),
            'res_model': self._name, 'res_id': self.bai_nop_moi_nhat_id.id,
            'views': [(self.env.ref('quanly_datn.view_baocao_form').id, 'form')],
            'target': 'current', 'context': {'create': False},
        }

    def action_nop_lai(self):
        self.ensure_one()
        self.check_access('read')
        if not self.env['quanly.dotbaocao']._is_student_actor() or self.de_tai_id.sinh_vien_id.user_id != self.env.user:
            raise AccessError(_('Chỉ sinh viên thực hiện đề tài được nộp bản sửa của mình.'))
        if not self.la_ban_moi_nhat:
            raise UserError(_('Đã có phiên bản mới hơn. Hãy bấm Xem bản mới nhất để xem kết quả hiện tại.'))
        if not self.duoc_nop_lai:
            raise UserError(_('Chỉ nộp bản sửa khi bài mới nhất cần sửa hoặc không đạt và đề tài còn đang thực hiện.'))
        action = self.dot_bao_cao_id.action_nop_bao_cao()
        action['name'] = _('Sửa và nộp lại báo cáo')
        action['context']['datn_revision_from_id'] = self.id
        action['context']['default_phien_ban'] = self.phien_ban + 1
        return action

    @api.depends('file_bao_cao', 'ten_tep')
    def _compute_url_tep(self):
        for rec in self:
            rec.url_tep = f'/web/content?model=quanly.baocao&id={rec.id}&field=file_bao_cao&filename_field=ten_tep&download=true' if rec.id else False

    @api.constrains('phien_ban')
    def _check_phien_ban(self):
        for rec in self:
            if rec.phien_ban < 1:
                raise ValidationError(_('Phiên bản báo cáo phải lớn hơn 0.'))

    def _is_bcn(self):
        return self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem')

    def action_dat(self):
        self.write({'trang_thai': 'dat'})

    def action_can_sua(self):
        self.write({'trang_thai': 'can_sua'})

    def action_khong_dat(self):
        self.write({'trang_thai': 'khong_dat'})

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('file_bao_cao'):
                raise ValidationError(_('Cần tải lên tệp báo cáo.'))
            vals.pop('url_tep', None)
            de_tai = self.env['quanly.detai'].browse(vals.get('de_tai_id'))
            dot_bao_cao = self.env['quanly.dotbaocao'].browse(vals.get('dot_bao_cao_id'))
            if not de_tai.exists() or not dot_bao_cao.exists() or dot_bao_cao.dot_do_an_id != de_tai.dot_do_an_id:
                raise ValidationError(_('Đợt báo cáo phải thuộc cùng đợt đồ án với đề tài.'))
            de_tai.dot_do_an_id._check_open()
            if not self.env.su and de_tai.trang_thai != 'dang_thuc_hien':
                raise UserError(_('Chỉ được nộp báo cáo khi đề tài đang thực hiện.'))
        if not self._is_bcn():
            sinh_vien = self.env['quanly.sinhvien'].search([('user_id', '=', self.env.user.id)], limit=1)
            if not sinh_vien:
                raise AccessError(_('Tài khoản này chưa có hồ sơ sinh viên.'))
            next_versions = {}
            for vals in vals_list:
                de_tai = self.env['quanly.detai'].browse(vals.get('de_tai_id'))
                if not de_tai.exists() or de_tai.sinh_vien_id != sinh_vien:
                    raise AccessError(_('Bạn chỉ được nộp báo cáo cho đề tài của chính mình.'))
                if de_tai.trang_thai != 'dang_thuc_hien':
                    raise ValidationError(_('Chỉ được nộp báo cáo khi đề tài đang thực hiện.'))
                key = (de_tai.id, vals['dot_bao_cao_id'])
                # Serialize submissions for this thesis to allocate versions safely.
                self.env.cr.execute('SELECT id FROM quanly_detai WHERE id = %s FOR UPDATE', [de_tai.id])
                if key not in next_versions:
                    previous = self.search([
                        ('de_tai_id', '=', key[0]), ('dot_bao_cao_id', '=', key[1])
                    ], order='phien_ban desc', limit=1)
                    source_id = self.env.context.get('datn_revision_from_id')
                    if source_id and (previous.id != source_id or previous.trang_thai not in ('can_sua', 'khong_dat')):
                        raise UserError(_('Bài nộp đã có phiên bản mới hoặc GVHD đã thay đổi kết quả. Hãy mở bản mới nhất trước khi nộp lại.'))
                    next_versions[key] = (previous.phien_ban or 0) + 1
                vals['phien_ban'] = next_versions[key]
                next_versions[key] += 1
                vals['trang_thai'] = 'dang_cho'
                vals['ngay_nop'] = fields.Datetime.now()
                vals.pop('phan_hoi_gvhd', None)
        return super().create(vals_list)

    @api.constrains('de_tai_id', 'dot_bao_cao_id')
    def _check_dot_bao_cao(self):
        for rec in self:
            if rec.dot_bao_cao_id.dot_do_an_id != rec.de_tai_id.dot_do_an_id:
                raise ValidationError(_('Đợt báo cáo phải thuộc cùng đợt đồ án với đề tài.'))

    def _check_can_review(self):
        self.check_access('write')
        if not self._is_bcn() and (not self.env.user.has_group('quanly_datn.group_datn_giang_vien') or any(
            rec.de_tai_id.giang_vien_huong_dan_id.user_id != self.env.user for rec in self
        )):
            raise AccessError(_('Chỉ giảng viên hướng dẫn được phản hồi báo cáo.'))
        self.mapped('de_tai_id.dot_do_an_id')._check_open()
        if any(rec.de_tai_id.trang_thai in ('cho_bao_ve', 'da_bao_ve', 'da_luu_chieu') for rec in self):
            raise UserError(_('Báo cáo đã dùng để xác nhận bảo vệ, không thể sửa đánh giá hoặc bài nộp.'))

    def action_nhan_xet(self):
        self.ensure_one()
        self._check_can_review()
        return {
            'type': 'ir.actions.act_window', 'name': _('Nhận xét báo cáo'),
            'res_model': self._name, 'res_id': self.id,
            'views': [(self.env.ref('quanly_datn.view_baocao_form').id, 'form')],
            'target': 'current', 'context': {'create': False},
        }

    def write(self, vals):
        self._check_can_review()
        if 'url_tep' in vals:
            raise AccessError(_('Đường dẫn báo cáo do hệ thống tạo từ tệp đã nộp.'))
        if set(vals) & {'de_tai_id', 'dot_bao_cao_id', 'phien_ban', 'ngay_nop', 'file_bao_cao', 'ten_tep'}:
            raise UserError(_('Bài đã nộp không được ghi đè. Cần nộp phiên bản mới.'))
        if self._is_bcn():
            return super().write(vals)
        allowed_fields = {'phan_hoi_gvhd', 'trang_thai'}
        if not set(vals).issubset(allowed_fields):
            raise AccessError(_('Giảng viên chỉ được cập nhật phản hồi và trạng thái duyệt báo cáo.'))
        return super().write(vals)

    def unlink(self):
        self.mapped('de_tai_id.dot_do_an_id')._check_open()
        if any(rec.trang_thai != 'dang_cho' or rec.de_tai_id.trang_thai != 'dang_thuc_hien' for rec in self):
            raise UserError(_('Không thể xóa báo cáo đã đánh giá hoặc đã gửi yêu cầu bảo vệ.'))
        return super().unlink()

    def _unlink_for_withdrawal(self):
        self.check_access('unlink')
        self.mapped('de_tai_id')._check_can_withdraw()
        return super().unlink()

    @api.depends('ngay_nop', 'dot_bao_cao_id.han_nop')
    def _compute_nop_tre(self):
        for rec in self:
            if rec.ngay_nop and rec.dot_bao_cao_id.han_nop:
                rec.nop_tre = pytz.UTC.localize(rec.ngay_nop).astimezone(pytz.timezone('Asia/Ho_Chi_Minh')).date() > rec.dot_bao_cao_id.han_nop
            else:
                rec.nop_tre = False

