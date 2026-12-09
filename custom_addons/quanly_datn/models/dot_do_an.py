# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError, ValidationError

class DotDoAn(models.Model):
    _inherit = ['quanly.ui.permissions', 'quanly.auto.code']
    _name = 'quanly.dotdoan'
    _description = 'Đợt làm đồ án tốt nghiệp'
    _rec_name = 'ten_dot'

    _datn_auto_code_field = 'ma_dot'
    _datn_code_sequence_xmlid = 'quanly_datn.seq_dotdoan'
    _datn_fixed_code_fields = ('ma_dot', 'ma_hoc_phan')

    ma_dot = fields.Char(string='Mã đợt', required=True, readonly=True, copy=False, default=lambda self: _('Tự động khi lưu'))
    ten_dot = fields.Char(string='Tên đợt làm đồ án', required=True)
    nien_khoa = fields.Char(string='Niên khóa', required=True)
    hoc_ky = fields.Selection([
        ('1', 'Học kỳ 1'),
        ('2', 'Học kỳ 2'),
        ('he', 'Học kỳ Hè')
    ], string='Học kỳ', default='1', required=True)
    ma_hoc_phan = fields.Char(string='Mã học phần')
    ten_hoc_phan = fields.Char(string='Tên học phần', default='Đồ án tốt nghiệp')
    ngay_bat_dau = fields.Date(string='Ngày bắt đầu')
    ngay_bat_dau_bao_ve = fields.Date(string='Ngày bắt đầu bảo vệ')
    ngay_ket_thuc_bao_ve = fields.Date(string='Ngày kết thúc bảo vệ')

    trong_so_gvhd = fields.Float(string='Trọng số điểm GVHD (%)', default=30.0)
    trong_so_bao_cao = fields.Float(string='Trọng số điểm Báo cáo (%)', default=20.0)
    trong_so_do_an = fields.Float(string='Trọng số điểm Đồ án Hội đồng (%)', default=50.0)

    trang_thai = fields.Selection([
        ('chuan_bi', 'Chuẩn bị mở đợt'),
        ('dang_dang_ky', 'Đang chọn đề tài'),
        ('dang_thuc_hien', 'Đang thực hiện đồ án'),
        ('dang_bao_ve', 'Giai đoạn bảo vệ'),
        ('ket_thuc', 'Đã kết thúc đợt')
    ], string='Trạng thái đợt', default='chuan_bi')

    dang_ky_ids = fields.One2many('quanly.dangky', 'dot_do_an_id', string='Sinh viên tham gia')
    ngan_hang_de_tai_ids = fields.One2many('quanly.nganhangdetai', 'dot_do_an_id', string='Ngân hàng đề tài')
    dot_bao_cao_ids = fields.One2many('quanly.dotbaocao', 'dot_do_an_id', string='Các đợt báo cáo')
    hoi_dong_ids = fields.One2many('quanly.hoidong', 'dot_do_an_id', string='Hội đồng bảo vệ')

    _sql_constraints = [
        ('ma_dot_uniq', 'unique(ma_dot)', 'Mã đợt làm đồ án đã tồn tại!')
    ]

    @api.constrains('trong_so_gvhd', 'trong_so_bao_cao', 'trong_so_do_an')
    def _check_trong_so(self):
        for rec in self:
            weights = (rec.trong_so_gvhd, rec.trong_so_bao_cao, rec.trong_so_do_an)
            if any(weight < 0 or weight > 100 for weight in weights) or abs(sum(weights) - 100) > 0.00001:
                raise ValidationError(_('Các trọng số phải nằm trong khoảng 0–100% và có tổng bằng 100%.'))

    @api.constrains('ngay_bat_dau', 'ngay_bat_dau_bao_ve', 'ngay_ket_thuc_bao_ve')
    def _check_lich_bao_ve(self):
        for rec in self:
            if rec.ngay_bat_dau and rec.ngay_bat_dau_bao_ve and rec.ngay_bat_dau_bao_ve < rec.ngay_bat_dau:
                raise ValidationError(_('Ngày bắt đầu bảo vệ không được trước ngày bắt đầu đợt.'))
            if rec.ngay_bat_dau_bao_ve and rec.ngay_ket_thuc_bao_ve and rec.ngay_ket_thuc_bao_ve < rec.ngay_bat_dau_bao_ve:
                raise ValidationError(_('Ngày kết thúc bảo vệ phải sau ngày bắt đầu bảo vệ.'))

    def action_mo_dang_ky(self):
        if not self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem'):
            raise AccessError(_('Chỉ Ban chủ nhiệm khoa được mở chọn đề tài.'))
        if any(rec.trang_thai != 'chuan_bi' for rec in self):
            raise UserError(_('Chỉ có thể mở chọn đề tài khi đợt đang chuẩn bị.'))
        self.write({'trang_thai': 'dang_dang_ky'})

    def action_them_sinh_vien(self):
        self.ensure_one()
        self.check_access('read')
        if not self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem'):
            raise AccessError(_('Chỉ Ban Chủ nhiệm Khoa được thêm sinh viên từ danh sách học phần.'))
        if self.trang_thai not in ('chuan_bi', 'dang_dang_ky'):
            raise UserError(_('Chỉ thêm sinh viên trước khi đợt bắt đầu thực hiện.'))
        return {
            'type': 'ir.actions.act_window', 'name': _('Thêm sinh viên từ danh sách học phần'),
            'res_model': 'quanly.them.sinhvien.dot', 'views': [(False, 'form')], 'target': 'new',
            'context': {'default_dot_do_an_id': self.id},
        }

    def action_import_sinh_vien(self):
        self.ensure_one()
        self.check_access('write')
        if not self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem'):
            raise AccessError(_('Chỉ Ban Chủ nhiệm Khoa được import danh sách sinh viên.'))
        if self.trang_thai not in ('chuan_bi', 'dang_dang_ky'):
            raise UserError(_('Chỉ import sinh viên trước khi đợt bắt đầu thực hiện.'))
        return {'type': 'ir.actions.act_window', 'name': _('Import sinh viên từ Excel'),
            'res_model': 'quanly.import.sinhvien',
            'views': [(self.env.ref('quanly_datn.view_import_sinh_vien_form').id, 'form')],
            'target': 'new', 'context': {'default_dot_do_an_id': self.id}}

    def write(self, vals):
        if any(rec.trang_thai == 'ket_thuc' for rec in self):
            raise UserError(_('Đợt đã kết thúc, không thể chỉnh sửa dữ liệu.'))
        transitions = {'chuan_bi': 'dang_dang_ky', 'dang_dang_ky': 'dang_thuc_hien', 'dang_thuc_hien': 'dang_bao_ve', 'dang_bao_ve': 'ket_thuc'}
        if 'trang_thai' in vals:
            for rec in self:
                if vals['trang_thai'] == rec.trang_thai:
                    continue
                if transitions.get(rec.trang_thai) != vals['trang_thai']:
                    raise UserError(_('Không được bỏ qua hoặc quay ngược giai đoạn đồ án.'))
                if vals['trang_thai'] == 'dang_dang_ky' and not rec.dang_ky_ids.filtered(lambda row: row.trang_thai == 'da_duyet'):
                    raise UserError(_('Hãy thêm sinh viên từ danh sách học phần trước khi mở chọn đề tài.'))
                if vals['trang_thai'] == 'dang_thuc_hien' and rec.dang_ky_ids.filtered(
                    lambda row: row.trang_thai == 'cho_duyet' or (row.trang_thai == 'da_duyet' and not row.de_tai_ids)
                ):
                    raise UserError(_('Hãy rà soát danh sách và giao đề tài cho tất cả sinh viên tham gia trước khi bắt đầu thực hiện.'))
                if vals['trang_thai'] == 'dang_bao_ve':
                    topics = self.env['quanly.detai'].search([('dot_do_an_id', '=', rec.id)])
                    pending = topics.filtered(lambda topic: topic.trang_thai not in ('cho_bao_ve', 'khong_duoc_bao_ve'))
                    if not topics or pending:
                        raise UserError(_('Chưa thể bắt đầu bảo vệ. Cần nộp và duyệt báo cáo, sau đó GVHD xác nhận hoặc từ chối bảo vệ cho tất cả đề tài. Đề tài chưa xử lý: %s', ', '.join(pending.mapped('ma_de_tai')) or _('Chưa có đề tài.')))
                    topics.filtered(lambda topic: topic.trang_thai == 'cho_bao_ve')._check_bao_cao_dat()
                if vals['trang_thai'] == 'ket_thuc':
                    if rec.hoi_dong_ids.filtered(lambda hd: hd.trang_thai != 'hoan_thanh'):
                        raise UserError(_('Cần hoàn thành các hội đồng trước khi kết thúc đợt.'))
                    if self.env['quanly.detai'].search_count([('dot_do_an_id', '=', rec.id), ('trang_thai', 'not in', ['da_luu_chieu', 'khong_duoc_bao_ve'])]):
                        raise UserError(_('Cần xử lý xong đề tài và xác nhận lưu chiểu trước khi kết thúc đợt.'))
                    topics = self.env['quanly.detai'].search([('dot_do_an_id', '=', rec.id)])
                    if rec.dang_ky_ids.filtered(lambda dk: dk.trang_thai == 'cho_duyet') or (
                        rec.dang_ky_ids.filtered(lambda dk: dk.trang_thai == 'da_duyet') - topics.mapped('dang_ky_id')
                    ):
                        raise UserError(_('Còn đăng ký chưa xử lý hoặc sinh viên đã duyệt nhưng chưa giao đề tài.'))
        if set(vals) & {'trong_so_gvhd', 'trong_so_bao_cao', 'trong_so_do_an'}:
            if self.env['quanly.detai'].search_count([('dot_do_an_id', 'in', self.ids), ('da_khoa_diem', '=', True)]):
                raise UserError(_('Không thể đổi trọng số khi đợt đã có đề tài khóa điểm.'))
        return super().write(vals)

    def _check_open(self):
        if any(rec.trang_thai == 'ket_thuc' for rec in self):
            raise UserError(_('Đợt đồ án đã kết thúc, không thể thay đổi dữ liệu nghiệp vụ.'))

    def unlink(self):
        if any(rec.trang_thai != 'chuan_bi' or rec.dang_ky_ids or rec.hoi_dong_ids or rec.dot_bao_cao_ids or rec.ngan_hang_de_tai_ids for rec in self):
            raise UserError(_('Không thể xóa đợt đã mở hoặc đã có dữ liệu liên quan.'))
        return super().unlink()

    def _chuyen_giai_doan(self, source, target):
        if not self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem'):
            raise AccessError(_('Chỉ Ban chủ nhiệm khoa được chuyển giai đoạn.'))
        if any(rec.trang_thai != source for rec in self):
            raise UserError(_('Giai đoạn hiện tại không phù hợp với thao tác này.'))
        self.write({'trang_thai': target})

    def action_bat_dau_thuc_hien(self):
        self._chuyen_giai_doan('dang_dang_ky', 'dang_thuc_hien')

    def action_bat_dau_bao_ve(self):
        self._chuyen_giai_doan('dang_thuc_hien', 'dang_bao_ve')

    def action_ket_thuc(self):
        if any(rec.hoi_dong_ids.filtered(lambda hd: hd.trang_thai != 'hoan_thanh') for rec in self):
            raise UserError(_('Cần hoàn thành các hội đồng trước khi kết thúc đợt.'))
        self._chuyen_giai_doan('dang_bao_ve', 'ket_thuc')


class DangKy(models.Model):
    _inherit = 'quanly.ui.permissions'
    _name = 'quanly.dangky'
    _description = 'Sinh viên trong danh sách học phần đồ án'
    _rec_name = 'display_name'

    sinh_vien_id = fields.Many2one('quanly.sinhvien', string='Sinh viên', required=True, ondelete='cascade')
    dot_do_an_id = fields.Many2one('quanly.dotdoan', string='Đợt đồ án', required=True, ondelete='cascade')
    ngay_dang_ky = fields.Date(string='Ngày đưa vào danh sách', default=fields.Date.context_today)
    de_tai_ids = fields.One2many('quanly.detai', 'dang_ky_id', string='Đề tài đã giao')
    de_tai_chon_id = fields.Many2one('quanly.nganhangdetai', string='Đề tài sinh viên chọn', readonly=True, copy=False, ondelete='set null')
    da_giao_de_tai = fields.Boolean(compute='_compute_da_giao_de_tai')
    giai_doan_dot = fields.Selection(related='dot_do_an_id.trang_thai')
    trang_thai_giao_de_tai = fields.Selection([
        ('chua_chon', 'Chưa chọn đề tài'),
        ('cho_duyet_de_xuat', 'Chờ duyệt đề xuất'),
        ('cho_giao', 'Chờ giao đề tài'),
        ('can_chon_lai', 'Cần chọn lại'),
        ('da_giao', 'Đã giao đề tài'),
        ('chua_mo', 'Chưa mở chọn đề tài'),
        ('da_dong', 'Đã đóng chọn đề tài'),
    ], string='Tình trạng giao đề tài', compute='_compute_assignment_status')
    trang_thai = fields.Selection([
        ('cho_duyet', 'Chờ đối chiếu danh sách'),
        ('da_duyet', 'Có trong danh sách'),
        ('tu_choi', 'Không thuộc danh sách')
    ], string='Trạng thái', default='da_duyet')

    display_name = fields.Char(string='Tên hiển thị', compute='_compute_display_name', store=True)

    _sql_constraints = [
        ('sinhvien_dot_uniq', 'unique(sinh_vien_id, dot_do_an_id)', 'Sinh viên đã có trong danh sách của đợt này.')
    ]

    def _is_bcn(self):
        return self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem')

    @api.depends('de_tai_ids')
    def _compute_da_giao_de_tai(self):
        for row in self:
            row.da_giao_de_tai = bool(row.sudo().de_tai_ids)

    def _matches_proposal(self, proposal):
        self.ensure_one()
        return (
            self.dot_do_an_id == proposal.dot_do_an_id
            and self.sinh_vien_id.chuyen_nganh_id == proposal.chuyen_nganh_id
            and (proposal.loai_de_tai != 'sv_de_xuat' or self.sinh_vien_id == proposal.sinh_vien_de_xuat_id)
        )

    @api.depends(
        'de_tai_ids', 'trang_thai', 'giai_doan_dot', 'sinh_vien_id.chuyen_nganh_id',
        'de_tai_chon_id.trang_thai', 'de_tai_chon_id.dot_do_an_id', 'de_tai_chon_id.chuyen_nganh_id',
        'de_tai_chon_id.loai_de_tai', 'de_tai_chon_id.sinh_vien_de_xuat_id',
    )
    def _compute_assignment_status(self):
        for row in self.sudo():
            proposal = row.de_tai_chon_id
            if row.da_giao_de_tai:
                state = 'da_giao'
            elif row.giai_doan_dot == 'chuan_bi':
                state = 'chua_mo'
            elif row.giai_doan_dot != 'dang_dang_ky' or row.trang_thai != 'da_duyet':
                state = 'da_dong'
            elif not proposal:
                state = 'chua_chon'
            elif not row._matches_proposal(proposal):
                state = 'can_chon_lai'
            elif proposal.trang_thai == 'da_duyet':
                state = 'cho_giao'
            elif proposal.loai_de_tai == 'sv_de_xuat' and proposal.trang_thai == 'cho_duyet':
                state = 'cho_duyet_de_xuat'
            else:
                state = 'can_chon_lai'
            row.trang_thai_giao_de_tai = state

    def write(self, vals):
        self.mapped('dot_do_an_id')._check_open()
        if 'de_tai_chon_id' in vals:
            raise AccessError(_('Đề tài sinh viên chọn được ghi từ ngân hàng đề tài.'))
        if vals.get('dot_do_an_id'):
            self.env['quanly.dotdoan'].browse(vals['dot_do_an_id'])._check_open()
        if 'trang_thai' in vals and any(
            vals['trang_thai'] != rec.trang_thai and (rec.trang_thai != 'cho_duyet' or vals['trang_thai'] not in ('da_duyet', 'tu_choi'))
            for rec in self
        ):
            raise UserError(_('Chỉ được duyệt hoặc từ chối đăng ký đang chờ duyệt.'))
        if set(vals) & {'sinh_vien_id', 'dot_do_an_id'} and any(rec.trang_thai != 'cho_duyet' for rec in self):
            raise UserError(_('Không thể đổi người hoặc đợt của đăng ký đã xử lý.'))
        if set(vals) & {'sinh_vien_id', 'dot_do_an_id', 'trang_thai'}:
            topics = self.env['quanly.detai'].search([('dang_ky_id', 'in', self.ids)])
            if topics and (set(vals) & {'sinh_vien_id', 'dot_do_an_id'} or vals.get('trang_thai', 'da_duyet') != 'da_duyet'):
                raise UserError(_('Đăng ký đã giao đề tài, không thể đổi sinh viên, đợt hoặc hủy duyệt.'))
        return super().write(vals)

    @api.model_create_multi
    def create(self, vals_list):
        if not self._is_bcn():
            raise AccessError(_('Chỉ Ban Chủ nhiệm Khoa được đưa sinh viên vào danh sách học phần.'))
        default_batch_id = self.env.context.get('default_dot_do_an_id')
        batch_ids = {vals.get('dot_do_an_id', default_batch_id) for vals in vals_list} - {False, None}
        if batch_ids:
            # Serialize adding members with opening or closing the topic selection period.
            self.env.cr.execute(
                'UPDATE quanly_dotdoan SET write_date = write_date WHERE id IN %s', [tuple(sorted(batch_ids))]
            )
        for vals in vals_list:
            batch = self.env['quanly.dotdoan'].browse(vals.get('dot_do_an_id', default_batch_id))
            batch._check_open()
            if not self.env.su:
                if batch.trang_thai not in ('chuan_bi', 'dang_dang_ky'):
                    raise UserError(_('Chỉ thêm sinh viên trước khi đợt bắt đầu thực hiện.'))
                student_id = vals.get('sinh_vien_id') or self.env.context.get('default_sinh_vien_id')
                student = self.env['quanly.sinhvien'].browse(student_id)
                if student.trang_thai != 'dang_hoc':
                    raise UserError(_('Chỉ thêm sinh viên có hồ sơ đang học vào danh sách.'))
                if not student.user_id.active or not student.user_id.sudo().has_group('quanly_datn.group_datn_sinh_vien'):
                    raise UserError(_('Sinh viên phải có tài khoản đang hoạt động thuộc nhóm Sinh viên.'))
                vals['trang_thai'] = 'da_duyet'
                vals['de_tai_chon_id'] = False
        records = super().create(vals_list)
        self.env['quanly.thongbao'].search([
            ('dot_do_an_id', 'in', records.mapped('dot_do_an_id').ids), ('dot_bao_cao_id', '!=', False),
        ])._tao_nguoi_nhan_tu_dot_do_an()
        return records

    def _withdrawal_proposals(self):
        proposals = self.env['quanly.nganhangdetai']
        for row in self:
            proposals |= proposals.search([
                ('dot_do_an_id', '=', row.dot_do_an_id.id),
                ('sinh_vien_de_xuat_id', '=', row.sinh_vien_id.id),
            ])
        return proposals

    def _check_can_withdraw(self):
        self.check_access('unlink')
        if not self._is_bcn():
            raise AccessError(_('Chỉ Ban Chủ nhiệm Khoa được hủy tham gia đồ án.'))
        batches = self.mapped('dot_do_an_id')
        if batches:
            self.env.cr.execute(
                'UPDATE quanly_dotdoan SET write_date = write_date WHERE id IN %s',
                [tuple(sorted(batches.ids))],
            )
        self._lock_topic_choice()
        batches._check_open()
        self.mapped('de_tai_ids')._check_can_withdraw()
        proposals = self._withdrawal_proposals()
        # A personal proposal must not be removed out from under another student.
        if proposals and (self.env['quanly.detai'].search_count([
                ('ngan_hang_de_tai_id', 'in', proposals.ids), ('dang_ky_id', 'not in', self.ids),
        ]) or self.search_count([
                ('de_tai_chon_id', 'in', proposals.ids), ('id', 'not in', self.ids),
        ])):
            raise UserError(_('Đề xuất của sinh viên đang liên kết với hồ sơ khác. Cần kiểm tra trước khi hủy tham gia.'))

    def unlink(self):
        with self.env.cr.savepoint():
            self._check_can_withdraw()
            proposals = self._withdrawal_proposals()
            recipients = self.env['quanly.nguoinhanthongbao']
            for row in self:
                if row.sinh_vien_id.user_id:
                    recipients |= recipients.search([
                        ('nguoi_nhan_id', '=', row.sinh_vien_id.user_id.id),
                        ('thong_bao_id.dot_do_an_id', '=', row.dot_do_an_id.id),
                    ])
            # Remove children through the ORM before deleting the enrollment (FK restrict).
            self.mapped('de_tai_ids')._unlink_for_withdrawal()
            super().write({'de_tai_chon_id': False})
            result = super().unlink()
            proposals.unlink()
            recipients.unlink()
        return result

    def action_huy_tham_gia(self):
        self.ensure_one()
        batch_id = self.dot_do_an_id.id
        self.unlink()
        return {
            'type': 'ir.actions.act_window', 'res_model': 'quanly.dotdoan',
            'res_id': batch_id, 'views': [(False, 'form')], 'target': 'current',
        }

    def _lock_topic_choice(self):
        if self:
            self.env.cr.execute(
                'UPDATE quanly_dangky SET write_date = write_date WHERE id IN %s', [tuple(sorted(self.ids))]
            )

    def _set_topic_choice(self, proposal):
        self._lock_topic_choice()
        if self.de_tai_ids:
            raise UserError(_('Sinh viên đã được giao đề tài.'))
        if proposal and (self.giai_doan_dot != 'dang_dang_ky' or self.trang_thai != 'da_duyet' or not self._matches_proposal(proposal)):
            raise UserError(_('Chỉ ghi nhận lựa chọn của sinh viên đúng đợt và chuyên ngành khi đợt đang mở chọn.'))
        super(DangKy, self.sudo()).write({'de_tai_chon_id': proposal.id})

    def action_giao_de_tai(self):
        self.ensure_one()
        self.check_access('read')
        if not self._is_bcn():
            raise AccessError(_('Chỉ Ban Chủ nhiệm Khoa được giao đề tài.'))
        if self.trang_thai_giao_de_tai != 'cho_giao':
            raise UserError(_('Cần có đề tài đã duyệt, còn trống và được sinh viên chọn trong đợt đang mở chọn.'))
        proposal = self.de_tai_chon_id
        return {
            'type': 'ir.actions.act_window', 'name': _('Giao đề tài'),
            'res_model': 'quanly.detai', 'views': [(False, 'form')], 'target': 'current',
            'context': {
                'datn_giao_tu_lua_chon': True,
                'default_dang_ky_id': self.id, 'default_ngan_hang_de_tai_id': proposal.id,
                'default_ten_de_tai': proposal.ten_de_tai, 'default_mo_ta': proposal.mo_ta,
                'default_giang_vien_huong_dan_id': proposal.giang_vien_de_xuat_id.id if proposal.loai_de_tai == 'gv_de_xuat' else False,
            },
        }

    def action_open_topic_bank(self):
        self.ensure_one()
        self.check_access('read')
        action = self.env['ir.actions.actions']._for_xml_id('quanly_datn.action_nganhangdetai')
        action.update({
            'domain': [('dot_do_an_id', '=', self.dot_do_an_id.id)],
            'context': {'default_dot_do_an_id': self.dot_do_an_id.id},
        })
        return action

    def action_tu_de_xuat(self):
        self.ensure_one()
        self.check_access('read')
        bank = self.env['quanly.nganhangdetai']
        if not bank._is_student_actor() or self.sinh_vien_id.user_id != self.env.user:
            raise AccessError(_('Chỉ sinh viên được gửi đề xuất cho hồ sơ của mình.'))
        if self.trang_thai != 'da_duyet' or self.giai_doan_dot != 'dang_dang_ky' or self.da_giao_de_tai:
            raise UserError(_('Chỉ đề xuất trong đợt đang mở chọn khi bạn chưa được giao đề tài.'))
        return {
            'type': 'ir.actions.act_window', 'name': _('Tự đề xuất đề tài'),
            'res_model': bank._name, 'views': [(False, 'form')], 'target': 'current',
            'context': {'default_dot_do_an_id': self.dot_do_an_id.id},
        }

    def action_open_report_periods(self):
        self.ensure_one()
        self.check_access('read')
        if not self.env['quanly.dotbaocao']._is_student_actor() or self.sinh_vien_id.user_id != self.env.user:
            raise AccessError(_('Chỉ sinh viên được xem các mốc báo cáo từ hồ sơ của mình.'))
        if not self.da_giao_de_tai:
            raise UserError(_('Bạn chưa được giao đề tài chính thức.'))
        return {
            'type': 'ir.actions.act_window', 'name': _('Các mốc báo cáo của tôi'),
            'res_model': 'quanly.dotbaocao', 'view_mode': 'list,form', 'target': 'current',
            'domain': [('dot_do_an_id', '=', self.dot_do_an_id.id)],
            'context': {'default_dot_do_an_id': self.dot_do_an_id.id},
            'help': _('Khoa chưa cấu hình mốc báo cáo cho đợt này. Bạn sẽ nhận thông báo khi có kế hoạch nộp.'),
        }

    @api.depends('sinh_vien_id.ho_ten', 'dot_do_an_id.ten_dot')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.sinh_vien_id.ho_ten or ''} - {rec.dot_do_an_id.ten_dot or ''}"

    def action_duyet(self):
        if not self._is_bcn():
            raise AccessError(_('Chỉ Ban chủ nhiệm khoa được duyệt đăng ký.'))
        if any(rec.trang_thai != 'cho_duyet' for rec in self):
            raise UserError(_('Chỉ có thể duyệt đăng ký đang chờ duyệt.'))
        self.write({'trang_thai': 'da_duyet'})

    def action_tu_choi(self):
        if not self._is_bcn():
            raise AccessError(_('Chỉ Ban chủ nhiệm khoa được từ chối đăng ký.'))
        if any(rec.trang_thai != 'cho_duyet' for rec in self):
            raise UserError(_('Chỉ có thể từ chối đăng ký đang chờ duyệt.'))
        self.write({'trang_thai': 'tu_choi'})

class NganHangDeTai(models.Model):
    _inherit = 'quanly.ui.permissions'
    _name = 'quanly.nganhangdetai'

    @api.model
    def _proposal_author(self):
        for model, role, kind in (
            ('quanly.sinhvien', 'sinh_vien', 'sv_de_xuat'),
            ('quanly.giangvien', 'giang_vien', 'gv_de_xuat'),
        ):
            if self.env.user.has_group('quanly_datn.group_datn_' + role):
                profile = self.env[model].search([('user_id', '=', self.env.uid)], limit=1)
                return kind, profile
        return False, False

    @api.model
    def default_get(self, field_names):
        values = super().default_get(field_names)
        if not self._is_bcn():
            kind, profile = self._proposal_author()
            if profile:
                defaults = {'loai_de_tai': kind, 'chuyen_nganh_id': profile.chuyen_nganh_id.id}
                defaults['sinh_vien_de_xuat_id' if kind == 'sv_de_xuat' else 'giang_vien_de_xuat_id'] = profile.id
                values.update({key: value for key, value in defaults.items() if key in field_names})
        return values

    def _student_roster(self):
        self.ensure_one()
        if not self._is_student_actor():
            return self.env['quanly.dangky']
        return self.env['quanly.dangky'].search([
            ('dot_do_an_id', '=', self.dot_do_an_id.id), ('sinh_vien_id.user_id', '=', self.env.uid),
            ('trang_thai', '=', 'da_duyet'),
        ], limit=1)

    @api.depends_context('uid')
    @api.depends(
        'trang_thai', 'dot_do_an_id.trang_thai', 'chuyen_nganh_id', 'loai_de_tai', 'sinh_vien_de_xuat_id',
        'dot_do_an_id.dang_ky_ids.de_tai_chon_id', 'dot_do_an_id.dang_ky_ids.trang_thai_giao_de_tai',
    )
    def _compute_can_choose(self):
        for proposal in self:
            roster = proposal._student_roster()
            available = proposal._student_can_choose(roster)
            proposal.duoc_chon = bool(available and roster.de_tai_chon_id != proposal)
            proposal.da_chon_cua_toi = bool(available and roster.de_tai_chon_id == proposal)

    def _student_can_choose(self, roster):
        self.ensure_one()
        return (
            self.trang_thai == 'da_duyet' and self.giai_doan_dot == 'dang_dang_ky'
            and roster and not roster.da_giao_de_tai and roster._matches_proposal(self)
        )

    def _is_student_actor(self):
        return not self._is_bcn() and self.env.user.has_group('quanly_datn.group_datn_sinh_vien')

    @api.depends_context('uid')
    @api.depends('trang_thai', 'dot_do_an_id.trang_thai', 'giang_vien_de_xuat_id.user_id', 'sinh_vien_de_xuat_id.user_id')
    def _compute_can_edit(self):
        manager = self._is_bcn()
        for proposal in self:
            authors = proposal.giang_vien_de_xuat_id.user_id | proposal.sinh_vien_de_xuat_id.user_id
            proposal.sua_duoc = bool(
                proposal.trang_thai in ('du_thao', 'cho_duyet')
                and proposal.dot_do_an_id.trang_thai in ('chuan_bi', 'dang_dang_ky')
                and (manager or self.env.user in authors)
            )

    def action_chon_de_tai(self):
        self.ensure_one()
        self.check_access('read')
        if not self._is_student_actor():
            raise AccessError(_('Chỉ tài khoản sinh viên được gửi lựa chọn đề tài.'))
        roster = self._student_roster()
        if not self._student_can_choose(roster):
            raise UserError(_('Chỉ sinh viên trong danh sách được chọn đề tài đã duyệt, đúng chuyên ngành, khi đợt đang mở chọn.'))
        if roster.de_tai_chon_id != self:
            roster._set_topic_choice(self)
        return {
            'type': 'ir.actions.act_window', 'name': _('Đợt và đề tài của tôi'),
            'res_model': roster._name, 'res_id': roster.id, 'views': [(False, 'form')],
            'target': 'current',
        }

    @api.depends('luot_chon_ids.trang_thai_giao_de_tai')
    def _compute_pending_assignments(self):
        for proposal in self:
            proposal.so_sinh_vien_cho_giao = len(proposal._pending_assignments())

    def _pending_assignments(self):
        self.ensure_one()
        return self.luot_chon_ids.filtered(lambda row: row.trang_thai_giao_de_tai == 'cho_giao')

    def action_giao_tu_ngan_hang(self):
        self.ensure_one()
        self.check_access('read')
        if not self._is_bcn():
            raise AccessError(_('Chỉ Ban Chủ nhiệm Khoa được giao đề tài.'))
        candidates = self._pending_assignments()
        if not candidates:
            raise UserError(_('Chưa có sinh viên đủ điều kiện nhận đề tài này.'))
        if len(candidates) == 1:
            return candidates.action_giao_de_tai()
        action = self.env['ir.actions.actions']._for_xml_id('quanly_datn.action_dangky')
        action.update({
            'name': _('Sinh viên đang chờ giao đề tài'),
            'domain': [('id', 'in', candidates.ids)],
            'context': {'create': False},
        })
        return action

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access('create')
        manager = self._is_bcn()
        kind, profile = (False, False) if manager else self._proposal_author()
        if not manager and not profile:
            raise AccessError(_('Cần có hồ sơ sinh viên hoặc giảng viên để gửi đề xuất.'))
        student_rosters = {}
        for index, vals in enumerate(vals_list):
            batch_id = vals.get('dot_do_an_id') or self.env.context.get('default_dot_do_an_id')
            batch = self.env['quanly.dotdoan'].browse(batch_id)
            batch.check_access('read')
            batch._check_open()
            if not self.env.su:
                if batch.trang_thai not in ('chuan_bi', 'dang_dang_ky'):
                    raise UserError(_('Chỉ gửi đề xuất trước khi đợt bắt đầu thực hiện.'))
                vals['trang_thai'] = 'cho_duyet'
            if not manager:
                if kind == 'sv_de_xuat':
                    roster = self.env['quanly.dangky'].search([
                        ('dot_do_an_id', '=', batch_id), ('sinh_vien_id', '=', profile.id),
                        ('trang_thai', '=', 'da_duyet'),
                    ], limit=1)
                    if not roster or batch.trang_thai != 'dang_dang_ky' or roster.da_giao_de_tai:
                        raise UserError(_('Chỉ đề xuất trong đợt bạn tham gia đang mở chọn và chưa được giao đề tài.'))
                    student_rosters[index] = roster
                vals.update({
                    'loai_de_tai': kind, 'chuyen_nganh_id': profile.chuyen_nganh_id.id,
                    'sinh_vien_de_xuat_id': profile.id if kind == 'sv_de_xuat' else False,
                    'giang_vien_de_xuat_id': profile.id if kind == 'gv_de_xuat' else False,
                })
        proposals = super().create(vals_list)
        for index, roster in student_rosters.items():
            roster._set_topic_choice(proposals[index])
        return proposals

    def write(self, vals):
        self.check_access('write')
        self.mapped('dot_do_an_id')._check_open()
        if not self._is_bcn() and (set(vals) - {'ten_de_tai', 'mo_ta'} or any(
            rec.trang_thai != 'cho_duyet' or rec.dot_do_an_id.trang_thai not in ('chuan_bi', 'dang_dang_ky')
            or self.env.user not in (rec.giang_vien_de_xuat_id.user_id | rec.sinh_vien_de_xuat_id.user_id)
            for rec in self
        )):
            raise AccessError(_('Chỉ sửa nội dung đề xuất của mình khi còn chờ duyệt.'))
        if vals.get('dot_do_an_id'):
            self.env['quanly.dotdoan'].browse(vals['dot_do_an_id'])._check_open()
        if not self.env.su and 'trang_thai' in vals:
            for proposal in self:
                if vals['trang_thai'] == proposal.trang_thai:
                    continue
                if proposal.giai_doan_dot not in ('chuan_bi', 'dang_dang_ky') or proposal.trang_thai not in ('du_thao', 'cho_duyet') or vals['trang_thai'] not in ('da_duyet', 'tu_choi'):
                    raise UserError(_('Chỉ duyệt hoặc từ chối đề xuất đang chờ trước khi đợt bắt đầu thực hiện.'))
        identity = {'dot_do_an_id', 'chuyen_nganh_id', 'loai_de_tai', 'giang_vien_de_xuat_id', 'sinh_vien_de_xuat_id'}
        if not self.env.su and set(vals) & identity and any(proposal.trang_thai in ('da_duyet', 'da_chon') for proposal in self):
            raise UserError(_('Không đổi thông tin phân loại hoặc người đề xuất sau khi đề tài đã được duyệt.'))
        if set(vals) & {'dot_do_an_id', 'trang_thai', 'chuyen_nganh_id'}:
            topics = self.env['quanly.detai'].search([('ngan_hang_de_tai_id', 'in', self.ids)])
            if topics and (set(vals) & {'dot_do_an_id', 'chuyen_nganh_id'} or vals.get('trang_thai', 'da_chon') not in ('da_duyet', 'da_chon')):
                raise UserError(_('Đề xuất đã giao đề tài, không được đổi đợt hoặc hủy duyệt.'))
        return super().write(vals)

    def unlink(self):
        self.mapped('dot_do_an_id')._check_open()
        if self.env['quanly.detai'].search_count([('ngan_hang_de_tai_id', 'in', self.ids)]):
            raise UserError(_('Không thể xóa nguồn đề xuất đã được giao đề tài.'))
        if self.env['quanly.dangky'].sudo().search_count([('de_tai_chon_id', 'in', self.ids)]):
            raise UserError(_('Không thể xóa đề tài đang được sinh viên chọn.'))
        return super().unlink()

    def _sync_selection_state(self):
        for rec in self.sudo().filtered(lambda r: r.trang_thai in ('da_duyet', 'da_chon')):
            selected = self.env['quanly.detai'].sudo().search_count([('ngan_hang_de_tai_id', '=', rec.id)])
            target = 'da_chon' if selected else 'da_duyet'
            if rec.trang_thai != target:
                super(NganHangDeTai, rec).write({'trang_thai': target})

    def _is_bcn(self):
        return self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem')

    def action_duyet(self):
        if not self._is_bcn():
            raise AccessError(_('Chỉ Ban chủ nhiệm khoa được duyệt đề tài đề xuất.'))
        if any(rec.trang_thai not in ('du_thao', 'cho_duyet') for rec in self):
            raise UserError(_('Chỉ có thể duyệt đề tài ở trạng thái dự thảo hoặc chờ duyệt.'))
        if any(rec.dot_do_an_id.trang_thai not in ('chuan_bi', 'dang_dang_ky') for rec in self):
            raise UserError(_('Chỉ duyệt đề xuất trước khi đợt bắt đầu thực hiện.'))
        self.write({'trang_thai': 'da_duyet'})

    def action_tu_choi(self):
        if not self._is_bcn():
            raise AccessError(_('Chỉ Ban chủ nhiệm khoa được từ chối đề tài đề xuất.'))
        if any(rec.trang_thai not in ('du_thao', 'cho_duyet') for rec in self):
            raise UserError(_('Đề tài này không ở trạng thái có thể từ chối.'))
        if any(rec.giai_doan_dot not in ('chuan_bi', 'dang_dang_ky') for rec in self):
            raise UserError(_('Chỉ xử lý đề xuất trước khi đợt bắt đầu thực hiện.'))
        self.write({'trang_thai': 'tu_choi'})
    _description = 'Ngân hàng đề tài đề xuất'
    _rec_name = 'ten_de_tai'

    dot_do_an_id = fields.Many2one('quanly.dotdoan', string='Đợt đồ án', required=True)
    chuyen_nganh_id = fields.Many2one('quanly.chuyennganh', string='Chuyên ngành', required=True)
    loai_de_tai = fields.Selection([
        ('gv_de_xuat', 'Giảng viên đề xuất'),
        ('sv_de_xuat', 'Sinh viên đề xuất'),
        ('khoa_de_xuat', 'Khoa/Doanh nghiệp đề xuất')
    ], string='Nguồn đề xuất', default='gv_de_xuat', required=True)

    giang_vien_de_xuat_id = fields.Many2one('quanly.giangvien', string='Giảng viên đề xuất')
    sinh_vien_de_xuat_id = fields.Many2one('quanly.sinhvien', string='Sinh viên đề xuất')

    ten_de_tai = fields.Char(string='Tên đề tài', required=True)
    mo_ta = fields.Text(string='Mô tả mục tiêu & yêu cầu đề tài')
    giai_doan_dot = fields.Selection(related='dot_do_an_id.trang_thai')
    de_tai_ids = fields.One2many('quanly.detai', 'ngan_hang_de_tai_id')
    luot_chon_ids = fields.One2many(
        'quanly.dangky', 'de_tai_chon_id', string='Sinh viên đã chọn',
        groups='quanly_datn.group_datn_ban_chu_nhiem',
    )
    so_sinh_vien_cho_giao = fields.Integer(
        string='Số sinh viên chờ giao', compute='_compute_pending_assignments',
        groups='quanly_datn.group_datn_ban_chu_nhiem',
    )
    duoc_chon = fields.Boolean(compute='_compute_can_choose')
    da_chon_cua_toi = fields.Boolean(compute='_compute_can_choose')
    sua_duoc = fields.Boolean(compute='_compute_can_edit')
    trang_thai = fields.Selection([
        ('du_thao', 'Dự thảo'),
        ('cho_duyet', 'Chờ BCN Khoa duyệt'),
        ('da_duyet', 'Đã duyệt'),
        ('da_chon', 'Đã có sinh viên nhận'),
        ('tu_choi', 'Không duyệt')
    ], string='Trạng thái', default='cho_duyet')

    @api.constrains('loai_de_tai', 'giang_vien_de_xuat_id', 'sinh_vien_de_xuat_id')
    def _check_proposal_author(self):
        for proposal in self:
            if proposal.loai_de_tai == 'gv_de_xuat' and not proposal.giang_vien_de_xuat_id:
                raise ValidationError(_('Cần chọn giảng viên đề xuất.'))
            if proposal.loai_de_tai == 'sv_de_xuat' and not proposal.sinh_vien_de_xuat_id:
                raise ValidationError(_('Cần chọn sinh viên đề xuất.'))

