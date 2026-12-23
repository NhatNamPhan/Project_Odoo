# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError, ValidationError
import re
from random import SystemRandom
import unicodedata


PROGRAMS = {'5505141': ('Cử nhân', 10), '5505323': ('Kỹ sư', 12)}
COURSES = {code: f'{degree} · {credits} tín chỉ' for code, (degree, credits) in PROGRAMS.items()}
COURSE_OPTIONS = [{'code': code, 'label': label} for code, label in COURSES.items()]


def normalize_topic_title(title):
    return ' '.join(unicodedata.normalize('NFC', str(title or '')).split()).casefold()

class DotDoAn(models.Model):
    _inherit = ['quanly.ui.permissions', 'quanly.auto.code']
    _name = 'quanly.dotdoan'
    _table = 'dotdoan'
    _description = 'Đợt làm đồ án tốt nghiệp'
    _rec_name = 'ten_dot'
    _rec_names_search = ['ten_dot', 'ma_dot']

    _datn_auto_code_field = 'ma_dot'
    _datn_fixed_code_fields = ('ma_dot',)

    guide_ids = fields.One2many('quanly.giangviendotdoan', 'dot_do_an_id', string='Giảng viên hướng dẫn')
    han_dang_ky = fields.Datetime('Hạn chọn đề tài', copy=False)
    allocation_checked = fields.Boolean(copy=False, readonly=True)
    selection_open = fields.Boolean(compute='_compute_selection_open')

    @api.depends('han_dang_ky', 'trang_thai')
    def _compute_selection_open(self):
        for batch in self:
            batch.selection_open = batch._accepting()

    def _accepting(self):
        return self.trang_thai == 'dang_dang_ky' and self.han_dang_ky and fields.Datetime.now() < self.han_dang_ky

    def _serialize_choices(self):
        self.ensure_one()
        # A concurrent registration, quota edit or cron run must retry on a fresh snapshot.
        self.env.cr.execute('UPDATE dotdoan SET write_date=write_date WHERE id=%s', [self.id])

    def _slot(self, teacher):
        return self.sudo().guide_ids.filtered(lambda g: g.giang_vien_id == teacher and teacher.user_id.active)

    def _allocate(self):
        self._serialize_choices()
        if self.trang_thai != 'dang_dang_ky' or not self.han_dang_ky or self._accepting():
            raise UserError(_('Chỉ phân tự động sau hạn chọn đề tài.'))
        rows = list(self.dang_ky_ids.filtered(lambda r: r.trang_thai == 'da_duyet' and
                    not r.de_tai_ids and r.trang_thai_giao_de_tai != 'cho_duyet_de_xuat'))
        pool = list(self.ngan_hang_de_tai_ids.filtered(lambda p: p.loai_de_tai == 'gv_de_xuat' and p.trang_thai == 'da_duyet'))
        rng = SystemRandom()
        rng.shuffle(rows)
        rng.shuffle(pool)
        # Give students with a major first choice before filling unrestricted places.
        rows.sort(key=lambda row: not row.sinh_vien_id.chuyen_nganh_id)
        missing = []
        capacity = {g.giang_vien_id.id:g.con_lai for g in self.guide_ids if g.giang_vien_id.user_id.active}
        by_major = {}
        for p in pool:
            by_major.setdefault(p.chuyen_nganh_id.id,[]).append(p)
        for row in rows:
            major = row.sinh_vien_id.chuyen_nganh_id
            candidates = by_major.get(major.id,[]) if major else pool
            proposal = None
            while candidates:
                p = candidates.pop()
                if capacity.get(p.giang_vien_de_xuat_id.id,0)>0 and row._available(p):
                    proposal = p
                    break
            if proposal:
                row._assign(proposal, proposal.giang_vien_de_xuat_id)
                capacity[proposal.giang_vien_de_xuat_id.id] -= 1
            else:
                missing.append(row.sinh_vien_id.ma_sv)
        if missing:
            admins = self.env.ref('quanly_datn.group_datn_truong_bo_mon').users
            self.env['quanly.thongbao']._notify_users(admins, self.ten_dot + ' · Thiếu đề tài hoặc hạn mức',
                                                     ', '.join(missing))
        self.allocation_checked = True

    def action_grades(self):
        self.ensure_one()
        self.check_access('read')
        if not any(self.env.user.has_group('quanly_datn.group_datn_' + g) for g in ('ban_chu_nhiem', 'truong_bo_mon', 'lanh_dao_khoa')):
            raise AccessError(_('Không có quyền xuất bảng điểm.'))
        return {'type':'ir.actions.act_url','url':'/datn/grades/%s'%self.id,'target':'download'}

    def action_allocate(self):
        self._check_roster_management()
        self.check_access('write')
        self.sudo()._allocate()
        return {'type': 'ir.actions.client', 'tag': 'reload'}

    @api.model
    def _cron_allocate(self):
        for batch in self.sudo().search([('trang_thai','=','dang_dang_ky'),
                ('han_dang_ky','<=',fields.Datetime.now()), ('allocation_checked','=',False)]):
            batch._allocate()

    ma_dot = fields.Char(string='Mã đợt', required=True, readonly=True, copy=False, default=lambda self: _('Tự động khi lưu'))
    ten_dot = fields.Char(string='Tên đợt làm đồ án', required=True, readonly=True)
    nam_hoc_id = fields.Many2one('quanly.namhoc', string='Năm học', required=True, ondelete='restrict', index=True)
    nien_khoa = fields.Char(string='Năm học', required=True, readonly=True)
    hoc_ky = fields.Selection([
        ('1', 'Học kỳ 1'),
        ('2', 'Học kỳ 2'),
        ('he', 'Học kỳ Hè')
    ], string='Học kỳ', default='1', required=True)
    quota_delta = fields.Integer('Chênh lệch ±', default=2, required=True)
    ngay_bat_dau = fields.Date(string='Ngày bắt đầu', required=True, copy=False)
    ngay_bat_dau_bao_ve = fields.Date(string='Ngày bắt đầu bảo vệ')
    ngay_ket_thuc_bao_ve = fields.Date(string='Ngày kết thúc bảo vệ')

    trang_thai = fields.Selection([
        ('chuan_bi', 'Chuẩn bị mở đợt'),
        ('dang_dang_ky', 'Đang chọn đề tài'),
        ('dang_thuc_hien', 'Đang thực hiện đồ án'),
        ('dang_bao_ve', 'Giai đoạn bảo vệ'),
        ('luu_chieu', 'Đang lưu chiểu'),
        ('ket_thuc', 'Đã kết thúc đợt')
    ], string='Trạng thái đợt', default='chuan_bi')

    dang_ky_ids = fields.One2many('quanly.dangky', 'dot_do_an_id', string='Sinh viên tham gia')
    ngan_hang_de_tai_ids = fields.One2many('quanly.nganhangdetai', 'dot_do_an_id', string='Ngân hàng đề tài')
    dot_bao_cao_ids = fields.One2many('quanly.dotbaocao', 'dot_do_an_id', string='Các đợt báo cáo')
    hoi_dong_ids = fields.One2many('quanly.hoidong', 'dot_do_an_id', string='Hội đồng bảo vệ')

    _sql_constraints = [
        ('semester_uniq', 'unique(nam_hoc_id,hoc_ky)', 'Học kỳ này đã có đợt đồ án cho cả hai học phần.'),
        ('quota_delta_valid', 'CHECK(quota_delta >= 0)', 'Chênh lệch không thể âm.'),
        ('ma_dot_uniq', 'unique(ma_dot)', 'Mã đợt làm đồ án đã tồn tại!')
    ]

    @api.model
    def _normalize_nam_hoc(self, value):
        text = str(value or '').strip().replace('–', '-').replace('—', '-')
        match = re.fullmatch(r'(\d{4})\s*-\s*(\d{4})', text)
        if not match or int(match[2]) != int(match[1]) + 1:
            raise ValidationError(_('Năm học phải gồm hai năm liên tiếp, ví dụ 2026 - 2027.'))
        return '%s - %s' % match.groups()

    @api.model
    def _make_ten_dot(self, nam_hoc, hoc_ky):
        labels = {'1': 'HK1', '2': 'HK2', 'he': 'HKH'}
        if hoc_ky not in labels:
            raise ValidationError(_('Học kỳ không hợp lệ.'))
        return 'ĐATN %s %s' % (labels[hoc_ky], self._normalize_nam_hoc(nam_hoc))

    @api.model
    def _resolve_year(self, vals):
        years = self.env['quanly.namhoc']
        if 'nam_hoc_id' in vals:
            year = years.browse(vals['nam_hoc_id']).exists()
        else:
            # Compatibility with importers that send the old year label.
            label = self._normalize_nam_hoc(vals.get('nien_khoa'))
            year = years.search([('ten_nam_hoc', '=', label)], limit=1)
        if len(year) != 1:
            raise ValidationError(_('Hãy chọn năm học đã được Admin tạo trong danh mục Năm học.'))
        year.check_access('read')
        vals.update(nam_hoc_id=year.id, nien_khoa=year.ten_nam_hoc)
        return year.ten_nam_hoc

    @api.model
    def _next_datn_code(self, vals):
        start, end = vals['nien_khoa'].split(' - ')
        term = 'H' if vals['hoc_ky'] == 'he' else vals['hoc_ky']
        return f"{start[-2:]}{end[-2:]}-{term}"

    @api.onchange('nam_hoc_id', 'hoc_ky')
    def _onchange_ten_dot(self):
        for batch in self:
            year = batch.nam_hoc_id.ten_nam_hoc
            batch.ten_dot = batch._make_ten_dot(year, batch.hoc_ky) if year and batch.hoc_ky else False

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access('create')
        values = []
        for vals in vals_list:
            vals = dict(vals)
            year = self._resolve_year(vals)
            semester = vals.get('hoc_ky') or self.env.context.get('default_hoc_ky', '1')
            vals.update(hoc_ky=semester, ten_dot=self._make_ten_dot(year, semester))
            if vals.get('trang_thai', 'chuan_bi') != 'chuan_bi':
                raise ValidationError(_('Đợt mới phải ở bước chuẩn bị.'))
            values.append(vals)
        return super().create(values)

    @api.constrains('ngay_bat_dau', 'ngay_bat_dau_bao_ve', 'ngay_ket_thuc_bao_ve')
    def _check_lich_bao_ve(self):
        for rec in self:
            if rec.ngay_bat_dau and rec.ngay_bat_dau_bao_ve and rec.ngay_bat_dau_bao_ve < rec.ngay_bat_dau:
                raise ValidationError(_('Ngày bắt đầu bảo vệ không được trước ngày bắt đầu đợt.'))
            if rec.ngay_bat_dau_bao_ve and rec.ngay_ket_thuc_bao_ve and rec.ngay_ket_thuc_bao_ve < rec.ngay_bat_dau_bao_ve:
                raise ValidationError(_('Ngày kết thúc bảo vệ phải sau ngày bắt đầu bảo vệ.'))

    def action_mo_dang_ky(self):
        if not self.env.user.has_group('quanly_datn.group_datn_truong_bo_mon'):
            raise AccessError(_('Chỉ Trưởng bộ môn được mở chọn đề tài.'))
        if any(rec.trang_thai != 'chuan_bi' for rec in self):
            raise UserError(_('Chỉ có thể mở chọn đề tài khi đợt đang chuẩn bị.'))
        self.write({'trang_thai': 'dang_dang_ky'})
        for batch in self:
            deadline = fields.Datetime.context_timestamp(batch.with_context(tz='Asia/Ho_Chi_Minh'),batch.han_dang_ky)
            self.env['quanly.thongbao']._notify_users(batch.dang_ky_ids.filtered(lambda r:r.trang_thai=='da_duyet').sinh_vien_id.user_id,
                batch.ten_dot + ' · Mở chọn đề tài', _('Đăng ký hoặc tự đề xuất trước %s (giờ Việt Nam).',deadline.strftime('%d/%m/%Y %H:%M')))

    def action_them_sinh_vien(self):
        self._check_roster_management()
        return {
            'type': 'ir.actions.client', 'tag': 'quanly_datn.pick_records',
            'name': _('Thêm sinh viên có sẵn'),
            'params': {'parent_model': self._name, 'parent_id': self.id,
                       'res_model': 'quanly.sinhvien', 'method': 'add_students',
                       'title': self.ten_dot,
                       'courses': COURSE_OPTIONS,
                       'domain': self._available_student_domain()},
        }

    def action_import_sinh_vien(self):
        self.ensure_one()
        self.check_access('write')
        if not self.env.user.has_group('quanly_datn.group_datn_truong_bo_mon'):
            raise AccessError(_('Chỉ Trưởng bộ môn được import danh sách sinh viên.'))
        if self.trang_thai not in ('chuan_bi', 'dang_dang_ky'):
            raise UserError(_('Chỉ import sinh viên trước khi đợt bắt đầu thực hiện.'))
        return {'type': 'ir.actions.client', 'tag': 'quanly_datn.import_students',
                'name': _('Nhập sinh viên từ Excel'),
                'params': {'batchId': self.id, 'batchName': self.ten_dot, 'courses': COURSE_OPTIONS,
                           'initialPassword': self.env['ir.config_parameter'].sudo().get_param(
                               'quanly_datn.student_initial_password') or ''}}

    def write(self, vals):
        if not self.env.su:
            if vals.get('trang_thai') == 'ket_thuc':
                if set(vals) != {'trang_thai'} or not self.env.user.has_group('quanly_datn.group_datn_lanh_dao_khoa'):
                    raise AccessError(_('Chỉ Lãnh đạo khoa được kết thúc đợt.'))
            elif not self.env.user.has_group('quanly_datn.group_datn_truong_bo_mon'):
                raise AccessError(_('Chỉ Trưởng bộ môn được chỉnh sửa đợt.'))
        vals = dict(vals)
        if 'quota_delta' in vals and any(b.trang_thai not in ('chuan_bi', 'dang_dang_ky') for b in self):
            raise UserError(_('Chỉ chỉnh chênh lệch trước giai đoạn thực hiện.'))
        if 'han_dang_ky' in vals:
            if any(r.trang_thai not in ('chuan_bi','dang_dang_ky') or
                   (r.trang_thai == 'dang_dang_ky' and not vals['han_dang_ky']) for r in self):
                raise UserError(_('Không thể bỏ hạn khi đã mở chọn hoặc sửa sau khi bắt đầu thực hiện.'))
            vals['allocation_checked'] = False
        if 'nam_hoc_id' in vals or 'nien_khoa' in vals:
            self._resolve_year(vals)
        if any(vals.get('nam_hoc_id', b.nam_hoc_id.id) != b.nam_hoc_id.id or vals.get('hoc_ky', b.hoc_ky) != b.hoc_ky for b in self):
            raise UserError(_('Năm học và học kỳ xác định mã đợt, không thể thay đổi sau khi tạo.'))
        academic_change = bool(set(vals) & {'nien_khoa', 'hoc_ky'})
        if 'ten_dot' in vals and not academic_change and any(rec.ten_dot != vals['ten_dot'] for rec in self):
            raise ValidationError(_('Tên đợt được tạo tự động từ năm học và học kỳ.'))
        if any(rec.trang_thai == 'ket_thuc' for rec in self):
            raise UserError(_('Đợt đã kết thúc, không thể chỉnh sửa dữ liệu.'))
        transitions = {'chuan_bi': 'dang_dang_ky', 'dang_dang_ky': 'dang_thuc_hien', 'dang_thuc_hien': 'dang_bao_ve', 'dang_bao_ve': 'luu_chieu', 'luu_chieu': 'ket_thuc'}
        if 'trang_thai' in vals:
            for rec in self:
                if vals['trang_thai'] == rec.trang_thai:
                    continue
                if transitions.get(rec.trang_thai) != vals['trang_thai']:
                    raise UserError(_('Không được bỏ qua hoặc quay ngược giai đoạn đồ án.'))
                if vals['trang_thai'] == 'dang_dang_ky' and not rec.dang_ky_ids.filtered(lambda row: row.trang_thai == 'da_duyet'):
                    raise UserError(_('Hãy thêm sinh viên từ danh sách học phần trước khi mở chọn đề tài.'))
                if vals['trang_thai'] == 'dang_dang_ky' and (
                    not rec.guide_ids or not rec.han_dang_ky or rec.han_dang_ky <= fields.Datetime.now()
                ):
                    raise UserError(_('Thêm GVHD và đặt hạn chọn đề tài trong tương lai trước khi mở.'))
                if vals['trang_thai'] == 'dang_dang_ky':
                    rec._serialize_choices()
                    if rec.shortage:
                        raise UserError(_('Còn thiếu %s đề tài có GVHD còn suất. Hãy bổ sung trước khi mở.', rec.shortage))
                if vals['trang_thai'] == 'dang_thuc_hien' and rec._accepting():
                    raise UserError(_('Chờ hết hạn để sinh viên có thể đổi đề tài.'))
                if vals['trang_thai'] == 'dang_thuc_hien' and rec.dang_ky_ids.filtered(
                    lambda row: row.trang_thai == 'cho_duyet' or (row.trang_thai == 'da_duyet' and not row.de_tai_ids)
                ):
                    raise UserError(_('Hãy rà soát danh sách và giao đề tài cho tất cả sinh viên tham gia trước khi bắt đầu thực hiện.'))
                if vals['trang_thai'] == 'dang_bao_ve':
                    topics = self.env['quanly.detai'].search([('dot_do_an_id', '=', rec.id)])
                    pending = topics.filtered(lambda topic: topic.trang_thai not in ('cho_bao_ve', 'khong_duoc_bao_ve'))
                    if not topics or pending:
                        raise UserError(_('Chưa thể bắt đầu bảo vệ. Cần xử lý báo cáo, xác nhận của GVHD. Đề tài chưa xử lý: %s', ', '.join(pending.mapped('ma_de_tai')) or _('Chưa có đề tài.')))
                    topics.filtered(lambda topic: topic.trang_thai == 'cho_bao_ve')._check_bao_cao_dat()
                if vals['trang_thai'] in ('luu_chieu','ket_thuc'):
                    if rec.hoi_dong_ids.filtered(lambda hd: hd.trang_thai != 'hoan_thanh'):
                        raise UserError(_('Cần hoàn thành các hội đồng trước khi kết thúc đợt.'))
                    if vals['trang_thai'] == 'luu_chieu':
                        if self.env['quanly.detai'].search_count([('dot_do_an_id','=',rec.id),('trang_thai','=','cho_bao_ve')]):
                            raise UserError(_('Còn đề tài chưa bảo vệ.'))
                        continue
                    if self.env['quanly.detai'].search_count([('dot_do_an_id','=',rec.id),('trang_thai','not in',['da_luu_chieu','khong_duoc_bao_ve','vang']), '|', ('da_khoa_diem','=',False),('diem_tong_ket','>=',5)]):
                        raise UserError(_('Cần xử lý xong đề tài và xác nhận lưu chiểu trước khi kết thúc đợt.'))
                    topics = self.env['quanly.detai'].search([('dot_do_an_id', '=', rec.id)])
                    if rec.dang_ky_ids.filtered(lambda dk: dk.trang_thai == 'cho_duyet') or (
                        rec.dang_ky_ids.filtered(lambda dk: dk.trang_thai == 'da_duyet') - topics.mapped('dang_ky_id')
                    ):
                        raise UserError(_('Còn đăng ký chưa xử lý hoặc sinh viên đã duyệt nhưng chưa giao đề tài.'))
        if academic_change:
            for batch in self:
                values = dict(vals, ten_dot=self._make_ten_dot(
                    vals.get('nien_khoa', batch.nien_khoa), vals.get('hoc_ky', batch.hoc_ky)))
                super(DotDoAn, batch).write(values)
            return True
        return super().write(vals)

    def _check_open(self):
        if any(rec.trang_thai == 'ket_thuc' for rec in self):
            raise UserError(_('Đợt đồ án đã kết thúc, không thể thay đổi dữ liệu nghiệp vụ.'))

    def unlink(self):
        if any(rec.trang_thai != 'chuan_bi' or rec.dang_ky_ids or rec.hoi_dong_ids or rec.dot_bao_cao_ids or rec.ngan_hang_de_tai_ids for rec in self):
            raise UserError(_('Không thể xóa đợt đã mở hoặc đã có dữ liệu liên quan.'))
        return super().unlink()

    def _chuyen_giai_doan(self, source, target):
        if target != 'ket_thuc' and not self.env.user.has_group('quanly_datn.group_datn_truong_bo_mon'):
            raise AccessError(_('Chỉ Trưởng bộ môn được chuyển giai đoạn.'))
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
        self._chuyen_giai_doan('luu_chieu', 'ket_thuc')

    def action_archive_phase(self):
        self._chuyen_giai_doan('dang_bao_ve', 'luu_chieu')


class GuideSlot(models.Model):
    _name = 'quanly.giangviendotdoan'
    _description = 'Phân bổ hướng dẫn trong đợt'
    _table = 'giangviendotdoan'
    _rec_name = 'giang_vien_id'

    dot_do_an_id = fields.Many2one('quanly.dotdoan', required=True, ondelete='cascade', string='Đợt')
    giang_vien_id = fields.Many2one('quanly.giangvien', required=True, ondelete='restrict', string='Giảng viên')
    quota_min = fields.Integer('Tối thiểu', default=0, required=True)
    proposed = fields.Integer('Đã đề xuất', compute='_compute_load')
    held = fields.Integer('Giữ chỗ', compute='_compute_load')
    han_muc = fields.Integer('Tối đa', default=5, required=True)
    da_nhan = fields.Integer('Đã nhận', compute='_compute_load')
    con_lai = fields.Integer('Còn lại', compute='_compute_load')
    _sql_constraints = [('unique_slot','unique(dot_do_an_id,giang_vien_id)','Giảng viên đã có trong đợt.')]

    @api.onchange('giang_vien_id')
    def _onchange_guide(self):
        self.han_muc = self.giang_vien_id.han_muc_huong_dan or 5

    @api.depends('han_muc', 'giang_vien_id', 'dot_do_an_id.dang_ky_ids.gvhd_id',
                 'dot_do_an_id.ngan_hang_de_tai_ids.trang_thai', 'dot_do_an_id.ngan_hang_de_tai_ids.wish_id',
                 'dot_do_an_id.ngan_hang_de_tai_ids.giang_vien_de_xuat_id')
    def _compute_load(self):
        for batch, slots in self.sudo().grouped('dot_do_an_id').items():
            bank = batch.ngan_hang_de_tai_ids
            holds = bank.filtered(lambda p: p.trang_thai in ('cho_duyet', 'du_thao') and p.sinh_vien_de_xuat_id)
            active = bank.filtered(lambda p: p.trang_thai in ('da_duyet', 'da_chon'))
            for slot in slots:
                gv = slot.giang_vien_id
                slot.proposed = len(active.filtered(lambda p: p.giang_vien_de_xuat_id == gv))
                slot.held = len(holds.filtered(lambda p: p.wish_id == gv))
                slot.da_nhan = len(batch.dang_ky_ids.filtered(lambda r: r.gvhd_id == gv))
                slot.con_lai = slot.han_muc - slot.da_nhan - slot.held

    @api.constrains('quota_min', 'han_muc', 'giang_vien_id', 'dot_do_an_id')
    def _validate_quota(self):
        for slot in self:
            slot.dot_do_an_id._serialize_choices()
            if slot.dot_do_an_id.trang_thai not in ('chuan_bi','dang_dang_ky') or not slot.giang_vien_id.user_id.active:
                raise UserError(_('Chỉ phân công GVHD đang hoạt động trước khi bắt đầu thực hiện.'))
            if slot.quota_min < 0 or slot.quota_min > slot.han_muc or slot.proposed > slot.han_muc:
                raise ValidationError(_('Kiểm tra tối thiểu, tối đa và số đề tài đã đề xuất của %s.', slot.giang_vien_id.ho_ten))
            if slot.han_muc <= 0 or slot.con_lai < 0:
                raise ValidationError(_('Hạn mức phải dương và đủ cho số sinh viên đã nhận và đang giữ chỗ.'))

    @api.model_create_multi
    def create(self, vals_list):
        slots = super().create(vals_list)
        for slot in slots:
            self.env['quanly.thongbao']._notify_users(slot.giang_vien_id.user_id,
                slot.dot_do_an_id.ten_dot, _('Bạn được phân công hướng dẫn. Hãy vào Ngân hàng đề tài để gửi đề xuất.'))
        return slots

    def write(self, vals):
        if set(vals) - {'han_muc', 'quota_min'}:
            raise UserError(_('Chỉ được sửa hạn mức.'))
        return super().write(vals)

    def unlink(self):
        for slot in self:
            batch = slot.dot_do_an_id
            batch._serialize_choices()
            if batch.trang_thai not in ('chuan_bi','dang_dang_ky') or slot.da_nhan or slot.held or slot.giang_vien_id in batch.ngan_hang_de_tai_ids.giang_vien_de_xuat_id:
                raise UserError(_('Không thể xóa phân công đã có đề xuất, sinh viên hoặc đợt đã bắt đầu.'))
        return super().unlink()


class DangKy(models.Model):
    _inherit = 'quanly.ui.permissions'
    _name = 'quanly.dangky'
    _table = 'dangky'
    _description = 'Sinh viên trong danh sách học phần đồ án'
    ma_hoc_phan = fields.Selection([(code, f'{code} · {label}') for code, label in COURSES.items()],
                                  string='Học phần', required=True, index=True)
    _rec_name = 'display_name'

    sinh_vien_id = fields.Many2one('quanly.sinhvien', string='Sinh viên', required=True, ondelete='cascade')
    dot_do_an_id = fields.Many2one('quanly.dotdoan', string='Đợt đồ án', required=True, ondelete='cascade')
    ngay_dang_ky = fields.Date(string='Ngày đưa vào danh sách', default=fields.Date.context_today)
    de_tai_ids = fields.One2many('quanly.detai', 'dang_ky_id', string='Đề tài đã giao')
    gvhd_id = fields.Many2one('quanly.giangvien', string='GVHD được phân công', copy=False, ondelete='restrict')
    han_dang_ky = fields.Datetime(related='dot_do_an_id.han_dang_ky', string='Hạn chọn')
    selection_open = fields.Boolean(related='dot_do_an_id.selection_open')
    de_tai_chon_id = fields.Many2one('quanly.nganhangdetai', string='Đề tài sinh viên chọn', readonly=True, copy=False, ondelete='set null')
    da_giao_de_tai = fields.Boolean(compute='_compute_da_giao_de_tai')
    giai_doan_dot = fields.Selection(related='dot_do_an_id.trang_thai')
    trang_thai_giao_de_tai = fields.Selection([
        ('chua_chon', 'Chưa chọn đề tài'),
        ('cho_duyet_de_xuat', 'Chờ duyệt đề xuất'),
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

    def _is_department_head(self):
        return self.env.user.has_group('quanly_datn.group_datn_truong_bo_mon')

    @api.depends('de_tai_ids')
    def _compute_da_giao_de_tai(self):
        for row in self:
            row.da_giao_de_tai = bool(row.sudo().de_tai_ids)

    def _can_request(self, slot):
        major = self.sudo().sinh_vien_id.chuyen_nganh_id
        return (slot.giang_vien_id.user_id.active and slot.con_lai > 0 and
                (not major or slot.giang_vien_id.chuyen_nganh_id == major))

    def _check_selection(self):
        self.ensure_one()
        self.check_access('read')
        if (not self.env['quanly.nganhangdetai']._is_student_actor()
                or self.sinh_vien_id.user_id != self.env.user):
            raise AccessError(_('Chỉ sinh viên được đăng ký trên hồ sơ của mình.'))
        if (not self.dot_do_an_id._accepting() or self.trang_thai != 'da_duyet'
                or self.trang_thai_giao_de_tai == 'cho_duyet_de_xuat'):
            raise UserError(_('Chưa mở chọn, đã hết hạn hoặc bạn đang chờ duyệt đề xuất.'))

    def action_open_topic_bank(self):
        self._check_selection()
        batch = self.sudo().dot_do_an_id
        options = []
        for slot in batch.guide_ids.sorted(lambda s: s.giang_vien_id.ho_ten):
            teacher = slot.giang_vien_id
            major = self.sudo().sinh_vien_id.chuyen_nganh_id
            if not teacher.user_id.active or (major and teacher.chuyen_nganh_id != major):
                continue
            topics = batch.ngan_hang_de_tai_ids.filtered(
                lambda p: p.giang_vien_de_xuat_id == teacher and self._available(p))
            options.append({
                'id': teacher.id, 'name': teacher.ho_ten, 'left': slot.con_lai,
                'canPropose': not self.da_giao_de_tai and self._can_request(slot),
                'topics': [{'id': p.id, 'name': p.ten_de_tai, 'description': p.mo_ta} for p in topics],
            })
        return {'type': 'ir.actions.client', 'tag': 'quanly_datn.choose_topic',
                'params': {'rowId': self.id, 'batch': batch.ten_dot,
                           'course': self.ma_hoc_phan + ' · ' + COURSES[self.ma_hoc_phan],
                           'teachers': options, 'replacing': bool(self.da_giao_de_tai)}}

    def register_choice(self, teacher_id, topic_id=False, title='', description=''):
        self._check_selection()
        batch = self.dot_do_an_id
        batch._serialize_choices()
        bank = self.env['quanly.nganhangdetai']
        if topic_id:
            topic = bank.browse(topic_id).exists()
            if not topic or topic.dot_do_an_id != batch or topic.giang_vien_de_xuat_id.id != teacher_id:
                raise UserError(_('Đề tài không thuộc GVHD và đợt bạn chọn.'))
            topic.action_chon_de_tai()
        else:
            bank.create({'dot_do_an_id': batch.id, 'wish_id': teacher_id,
                         'ten_de_tai': title.strip(), 'mo_ta': description.strip()})
        return True

    def _available(self, p):
        row = self.sudo()
        guide = p.giang_vien_de_xuat_id
        slot = row.dot_do_an_id._slot(guide)
        major = row.sinh_vien_id.chuyen_nganh_id
        return (row.trang_thai == 'da_duyet' and row.dot_do_an_id == p.dot_do_an_id
                and p.trang_thai == 'da_duyet' and p.loai_de_tai == 'gv_de_xuat'
                and (not major or major == guide.chuyen_nganh_id)
                and slot and (slot.con_lai > 0 or guide == row.gvhd_id))

    @api.depends('de_tai_ids','de_tai_chon_id.trang_thai','giai_doan_dot','trang_thai')
    def _compute_assignment_status(self):
        for row in self.sudo():
            p = row.de_tai_chon_id
            if row.de_tai_ids:
                state = 'da_giao'
            elif row.giai_doan_dot == 'chuan_bi':
                state = 'chua_mo'
            elif row.giai_doan_dot != 'dang_dang_ky' or row.trang_thai != 'da_duyet':
                state = 'da_dong'
            elif p and p.loai_de_tai == 'sv_de_xuat' and p.trang_thai in ('cho_duyet','du_thao'):
                state = 'cho_duyet_de_xuat'
            else:
                state = 'can_chon_lai' if p else 'chua_chon'
            row.trang_thai_giao_de_tai = state

    def write(self, vals):
        self.mapped('dot_do_an_id')._check_open()
        if 'ma_hoc_phan' in vals:
            raise UserError(_('Học phần đã đăng ký không thể đổi trực tiếp.'))
        if 'gvhd_id' in vals:
            raise AccessError(_('GVHD được xác định khi đăng ký hoặc duyệt đề xuất.'))
        if not self._is_department_head():
            raise AccessError(_('Chỉ Khoa được sửa danh sách tham gia.'))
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
        if not self._is_department_head():
            raise AccessError(_('Chỉ Trưởng bộ môn được đưa sinh viên vào danh sách học phần.'))
        for vals in vals_list:
            vals.update(gvhd_id=False, de_tai_chon_id=False)
        default_batch_id = self.env.context.get('default_dot_do_an_id')
        batch_ids = {vals.get('dot_do_an_id', default_batch_id) for vals in vals_list} - {False, None}
        if batch_ids:
            # Serialize adding members with opening or closing the topic selection period.
            self.env.cr.execute(
                'UPDATE dotdoan SET write_date = write_date WHERE id IN %s', [tuple(sorted(batch_ids))]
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
        if not self._is_department_head():
            raise AccessError(_('Chỉ Trưởng bộ môn được hủy tham gia đồ án.'))
        batches = self.mapped('dot_do_an_id')
        if batches:
            self.env.cr.execute(
                'UPDATE dotdoan SET write_date = write_date WHERE id IN %s',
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
            # Scope cleanup to the checked enrollment, without granting global inbox access.
            recipients = self.env['quanly.nguoinhanthongbao'].sudo()
            for row in self:
                if row.sinh_vien_id.user_id:
                    recipients |= recipients.search([
                        ('nguoi_nhan_id', '=', row.sinh_vien_id.user_id.id),
                        ('thong_bao_id.dot_do_an_id', '=', row.dot_do_an_id.id),
                    ])
            # Remove children through the ORM before deleting the enrollment (FK restrict).
            self.mapped('de_tai_ids').sudo()._unlink_for_withdrawal()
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
                'UPDATE dangky SET write_date = write_date WHERE id IN %s', [tuple(sorted(self.ids))]
            )

    def _assign(self, proposal, guide):
        self.ensure_one()
        row = self.sudo().with_context({})
        batch = row.dot_do_an_id
        slot = batch._slot(guide)
        if (not slot or (slot.con_lai <= 0 and row.gvhd_id != guide) or row.trang_thai != 'da_duyet'
                or batch.trang_thai != 'dang_dang_ky' or proposal.dot_do_an_id != batch
                or proposal.trang_thai != 'da_duyet'):
            raise UserError(_('Kiểm tra đề tài còn trống và hạn mức GVHD trong đợt.'))
        if row.de_tai_ids:
            old = row.gvhd_id
            if not batch._accepting() or row.de_tai_ids.bao_cao_ids or row.de_tai_ids.hoi_dong_id:
                raise UserError(_('Không thể đổi đề tài đã khóa.'))
            row.de_tai_ids._check_can_withdraw()
            if old != guide:
                row.env['quanly.thongbao']._notify_users(old.user_id, batch.ten_dot,
                    _('%s đã đổi sang đề tài khác.',row.sinh_vien_id.ho_ten))
            row.de_tai_ids._unlink_for_withdrawal()
        super(DangKy, row).write({'de_tai_chon_id':proposal.id, 'gvhd_id':guide.id})
        topic = row.env['quanly.detai'].sudo().with_context({}).create({
            'dang_ky_id': row.id, 'ngan_hang_de_tai_id': proposal.id, 'mo_ta':proposal.mo_ta})
        row.env['quanly.thongbao']._notify_users(row.sinh_vien_id.user_id | guide.user_id,
            batch.ten_dot + ' · Đã giao đề tài', '%s · %s · GVHD %s' % (row.sinh_vien_id.ho_ten, topic.ten_de_tai, guide.ho_ten))
        return topic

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
        if not self._is_department_head():
            raise AccessError(_('Chỉ Trưởng bộ môn được duyệt đăng ký.'))
        if any(rec.trang_thai != 'cho_duyet' for rec in self):
            raise UserError(_('Chỉ có thể duyệt đăng ký đang chờ duyệt.'))
        self.write({'trang_thai': 'da_duyet'})

    def action_tu_choi(self):
        if not self._is_department_head():
            raise AccessError(_('Chỉ Trưởng bộ môn được từ chối đăng ký.'))
        if any(rec.trang_thai != 'cho_duyet' for rec in self):
            raise UserError(_('Chỉ có thể từ chối đăng ký đang chờ duyệt.'))
        self.write({'trang_thai': 'tu_choi'})

class NganHangDeTai(models.Model):
    _inherit = 'quanly.ui.permissions'
    _name = 'quanly.nganhangdetai'
    _table = 'nganhangdetai'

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
        kind, profile = self._proposal_author()
        if profile:
            defaults = {'loai_de_tai': kind, 'chuyen_nganh_id': profile.chuyen_nganh_id.id,
                        'trang_thai': 'da_duyet' if kind == 'gv_de_xuat' else 'cho_duyet'}
            defaults['sinh_vien_de_xuat_id' if kind == 'sv_de_xuat' else 'giang_vien_de_xuat_id'] = profile.id
            values.update({key: value for key, value in defaults.items() if key in field_names})
        return values

    @api.model
    def suggest_titles(self, query, batch_id=False, current_id=False):
        """Only the signed-in lecturer's own earlier proposals, never the bank at large."""
        if not isinstance(query, str) or len(query.strip()) < 2:
            return []
        kind, profile = self._proposal_author()
        if kind != 'gv_de_xuat' or not profile:
            return []
        term = normalize_topic_title(query[:200])
        # Treat SQL wildcard characters as literal characters.
        pattern = term.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
        domain = [('giang_vien_de_xuat_id', '=', profile.id), ('loai_de_tai', '=', kind),
                  ('ten_de_tai', 'ilike', pattern)]
        if batch_id:
            domain.append(('dot_do_an_id', '!=', int(batch_id)))
        if current_id:
            domain.append(('id', '!=', int(current_id)))
        seen, results = set(), []
        for item in self.search_fetch(domain, ['ten_de_tai'], order='id desc', limit=80):
            title = item.ten_de_tai.strip()
            key = normalize_topic_title(title)
            if key not in seen and term in key:
                seen.add(key)
                results.append(title)
                if len(results) == 8:
                    break
        return results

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
        return bool(roster and self.dot_do_an_id._accepting() and
                    roster.trang_thai_giao_de_tai != 'cho_duyet_de_xuat' and roster._available(self))
    def _is_student_actor(self):
        return not self._is_department_head() and self.env.user.has_group('quanly_datn.group_datn_sinh_vien')

    @api.depends_context('uid')
    @api.depends('trang_thai', 'dot_do_an_id.trang_thai', 'giang_vien_de_xuat_id.user_id', 'sinh_vien_de_xuat_id.user_id')
    def _compute_can_edit(self):
        for proposal in self:
            authors = proposal.giang_vien_de_xuat_id.user_id | proposal.sinh_vien_de_xuat_id.user_id
            proposal.sua_duoc = bool(
                (proposal.trang_thai in ('du_thao', 'cho_duyet') or
                 (proposal.loai_de_tai == 'gv_de_xuat' and proposal.trang_thai == 'da_duyet'))
                and proposal.dot_do_an_id.trang_thai in ('chuan_bi', 'dang_dang_ky')
                and self.env.user in authors
            )

    def action_chon_de_tai(self):
        self.ensure_one()
        self.check_access('read')
        if not self._is_student_actor():
            raise AccessError(_('Chỉ tài khoản sinh viên được gửi lựa chọn đề tài.'))
        roster = self._student_roster()
        self.dot_do_an_id._serialize_choices()
        if not self._student_can_choose(roster):
            raise UserError(_('Đã hết hạn, đề tài không còn phù hợp hoặc bạn đang chờ duyệt đề xuất.'))
        roster._assign(self, self.giang_vien_de_xuat_id)
        return {
            'type': 'ir.actions.act_window', 'name': _('Đợt và đề tài của tôi'),
            'res_model': roster._name, 'res_id': roster.id, 'views': [(False, 'form')],
            'target': 'current',
        }

    guide_id = fields.Many2one('quanly.giangvien', string='GVHD cho đề xuất sinh viên', copy=False)
    wish_id = fields.Many2one('quanly.giangvien', string='GVHD mong muốn', copy=False)
    teacher_ids = fields.Many2many('quanly.giangvien', compute='_teachers')
    eligible_guide_ids = fields.Many2many(
        'quanly.giangvien', compute='_compute_eligible_guides',
        groups='quanly_datn.group_datn_truong_bo_mon',
    )
    gvhd_hien_thi_id = fields.Many2one('quanly.giangvien', string='GVHD', compute='_compute_display_guide')
    feedback = fields.Text('Phản hồi của Trưởng bộ môn', copy=False)

    @api.depends('giang_vien_de_xuat_id', 'guide_id', 'trang_thai')
    def _compute_display_guide(self):
        for proposal in self:
            proposal.gvhd_hien_thi_id = (proposal.giang_vien_de_xuat_id
                                         or (proposal.guide_id if proposal.trang_thai == 'da_chon' else False))

    @api.depends('wish_id', 'sinh_vien_de_xuat_id.chuyen_nganh_id', 'dot_do_an_id.guide_ids.con_lai',
                 'dot_do_an_id.guide_ids.giang_vien_id.user_id.active',
                 'dot_do_an_id.guide_ids.giang_vien_id.chuyen_nganh_id')
    def _compute_eligible_guides(self):
        for proposal in self:
            student = proposal.sinh_vien_de_xuat_id
            if not student:
                proposal.eligible_guide_ids = False
                continue
            major = student.chuyen_nganh_id
            slots = proposal.dot_do_an_id.guide_ids.filtered(
                lambda slot: (slot.con_lai > 0 or slot.giang_vien_id == proposal.wish_id)
                and slot.giang_vien_id.user_id.active
                and (not major or slot.giang_vien_id.chuyen_nganh_id == major)
            )
            proposal.eligible_guide_ids = slots.giang_vien_id

    @api.depends('dot_do_an_id.guide_ids')
    def _teachers(self):
        for p in self:
            p.teacher_ids = p.dot_do_an_id.guide_ids.giang_vien_id

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access('create')
        kind, profile = self._proposal_author()
        if not profile:
            raise AccessError(_('Cần hồ sơ giảng viên hoặc sinh viên để đề xuất.'))
        result = self.browse()
        for vals in vals_list:
            batch = self.env['quanly.dotdoan'].browse(vals.get('dot_do_an_id') or self.env.context.get('default_dot_do_an_id'))
            batch.check_access('read')
            batch._serialize_choices()
            student = kind == 'sv_de_xuat'
            if student:
                row = self.env['quanly.dangky'].search([('dot_do_an_id', '=', batch.id),
                    ('sinh_vien_id', '=', profile.id), ('trang_thai', '=', 'da_duyet')], limit=1)
                if not row or not batch._accepting() or row.de_tai_ids or row.trang_thai_giao_de_tai == 'cho_duyet_de_xuat':
                    raise UserError(_('Chỉ gửi một đề xuất khi còn hạn và chưa có đề tài.'))
            elif batch.trang_thai not in ('chuan_bi','dang_dang_ky') or not batch._slot(profile):
                raise UserError(_('Bạn chưa được phân công hướng dẫn trong đợt đang mở.'))
            if student:
                slot = batch.sudo().guide_ids.filtered(lambda g: g.giang_vien_id.id == vals.get('wish_id'))
                if not slot or not row._can_request(slot):
                    raise UserError(_('Chọn GVHD trong đợt, phù hợp chuyên ngành và còn suất hướng dẫn.'))
            else:
                slot = batch._slot(profile)
                if slot.proposed >= slot.han_muc:
                    raise UserError(_('Đã đạt mức tối đa %s đề tài trong đợt.', slot.han_muc))
            if not (vals.get('mo_ta') or '').strip():
                raise UserError(_('Hãy mô tả đề tài.'))
            proposal = super(NganHangDeTai, self.with_context({})).create({
                'ten_de_tai': vals.get('ten_de_tai'), 'mo_ta': vals['mo_ta'],
                'dot_do_an_id': batch.id, 'loai_de_tai': kind,
                'wish_id': vals.get('wish_id') if student else False,
                'guide_id': vals.get('wish_id') if student else False,
                'chuyen_nganh_id': profile.chuyen_nganh_id.id or self.env['quanly.chuyennganh']._default_chuyen_nganh_id(),
                'sinh_vien_de_xuat_id': profile.id if student else False,
                'giang_vien_de_xuat_id': profile.id if not student else False, 'trang_thai': 'cho_duyet' if student else 'da_duyet'})
            if student:
                super(DangKy, row.sudo()).write({'de_tai_chon_id':proposal.id})
                self.env['quanly.thongbao']._notify_users(
                    self.env.ref('quanly_datn.group_datn_truong_bo_mon').sudo().users,
                    batch.ten_dot + ' · Đề xuất sinh viên', '%s · %s' % (profile.ho_ten, proposal.ten_de_tai))
            result |= proposal
        return result

    def write(self, vals):
        self.check_access('write')
        for p in self:
            p.dot_do_an_id._serialize_choices()
            if p.loai_de_tai == 'gv_de_xuat':
                if (p.trang_thai != 'da_duyet' or p.giai_doan_dot not in ('chuan_bi', 'dang_dang_ky')
                        or p.giang_vien_de_xuat_id.user_id != self.env.user or set(vals) - {'ten_de_tai', 'mo_ta'}):
                    raise AccessError(_('Chỉ tác giả được sửa đề tài chưa có sinh viên chọn.'))
                continue
            if p.trang_thai not in ('cho_duyet','du_thao') or p.giai_doan_dot not in ('chuan_bi','dang_dang_ky'):
                raise UserError(_('Đề xuất đã khóa.'))
            if 'wish_id' in vals and vals['wish_id'] != p.wish_id.id:
                raise UserError(_('Không thể thay đổi GVHD mong muốn khi đang giữ chỗ.'))
            if set(vals) <= {'guide_id','feedback'} and self._is_department_head():
                if 'guide_id' in vals and (not p.sinh_vien_de_xuat_id or p.trang_thai != 'cho_duyet'):
                    raise UserError(_('Chỉ phân công GVHD cho đề xuất sinh viên đang chờ duyệt.'))
                if vals.get('guide_id') and vals['guide_id'] not in p.eligible_guide_ids.ids:
                    raise UserError(_('Chọn GVHD đang hoạt động trong đợt, cùng chuyên ngành và còn hạn mức.'))
                continue
            if (set(vals) - {'ten_de_tai','mo_ta','wish_id'} or self.env.user not in
                    (p.giang_vien_de_xuat_id.user_id | p.sinh_vien_de_xuat_id.user_id)
                    or (p.sinh_vien_de_xuat_id and not p.dot_do_an_id._accepting() and p.trang_thai != 'du_thao')):
                raise AccessError(_('Chỉ người đề xuất được sửa nội dung khi còn hạn hoặc được yêu cầu sửa.'))
        if 'mo_ta' in vals and not (vals['mo_ta'] or '').strip():
            raise UserError(_('Hãy mô tả đề tài.'))
        return super().write(vals)

    def unlink(self):
        self.mapped('dot_do_an_id')._check_open()
        for proposal in self:
            proposal.dot_do_an_id._serialize_choices()
            if not self.env.su and not self._is_department_head() and (
                    proposal.giang_vien_de_xuat_id.user_id != self.env.user or
                    proposal.trang_thai != 'da_duyet' or proposal.giai_doan_dot not in ('chuan_bi', 'dang_dang_ky')):
                raise AccessError(_('Chỉ được xóa đề tài còn trống của chính mình.'))
        if self.env['quanly.detai'].sudo().search_count([('ngan_hang_de_tai_id', 'in', self.ids)]):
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

    def _is_department_head(self):
        return self.env.user.has_group('quanly_datn.group_datn_truong_bo_mon')

    def _decide(self, state):
        self.ensure_one()
        self.check_access('write')
        batch = self.dot_do_an_id
        batch._serialize_choices()
        if (self.loai_de_tai != 'sv_de_xuat' or not self._is_department_head() or self.trang_thai not in ('cho_duyet','du_thao')
                or batch.trang_thai not in ('chuan_bi','dang_dang_ky')):
            raise AccessError(_('Chỉ Trưởng bộ môn xử lý đề xuất đang chờ.'))
        if state == 'da_duyet' and self.trang_thai != 'cho_duyet':
            raise UserError(_('Chờ tác giả gửi lại đề xuất sau khi sửa.'))
        if state != 'da_duyet' and not (self.feedback or '').strip():
            raise UserError(_('Hãy nhập lý do trong Phản hồi của Trưởng bộ môn.'))
        if state == 'da_duyet' and self.guide_id not in self.eligible_guide_ids:
            raise UserError(_('GVHD không còn phù hợp hoặc đã hết suất. Vui lòng chọn lại.'))
        super().write({'trang_thai':state})
        if self.sinh_vien_de_xuat_id:
            row = self.luot_chon_ids
            if state == 'da_duyet':
                if not self.guide_id or not row:
                    raise UserError(_('Chọn GVHD trước khi duyệt đề xuất của sinh viên.'))
                row._assign(self, self.guide_id)
            elif state == 'tu_choi' and not batch._accepting():
                batch.sudo()._allocate()
        users = self.sinh_vien_de_xuat_id.user_id | self.giang_vien_de_xuat_id.user_id
        self.env['quanly.thongbao']._notify_users(users, self.ten_de_tai,
            dict(self._fields['trang_thai'].selection)[state] + ' · ' + (self.feedback or ''))

    def action_duyet(self):
        self._decide('da_duyet')

    def action_tu_choi(self):
        self._decide('tu_choi')

    def action_request_edit(self):
        self._decide('du_thao')

    def action_resubmit(self):
        self.ensure_one()
        self.check_access('write')
        self.dot_do_an_id._serialize_choices()
        if (self.trang_thai != 'du_thao' or not self.sua_duoc or
                self.env.user not in (self.sinh_vien_de_xuat_id.user_id | self.giang_vien_de_xuat_id.user_id)):
            raise AccessError(_('Chỉ tác giả gửi lại đề xuất cần sửa.'))
        super().write({'trang_thai':'cho_duyet'})
    _description = 'Ngân hàng đề tài đề xuất'
    _rec_name = 'ten_de_tai'

    dot_do_an_id = fields.Many2one('quanly.dotdoan', string='Đợt đồ án', required=True)
    chuyen_nganh_id = fields.Many2one(
        'quanly.chuyennganh',
        string='Chuyên ngành',
        required=True,
        default=lambda self: self.env['quanly.chuyennganh']._default_chuyen_nganh_id(),
    )
    loai_de_tai = fields.Selection([
        ('gv_de_xuat', 'Giảng viên đề xuất'),
        ('sv_de_xuat', 'Sinh viên đề xuất'),
        ('khoa_de_xuat', 'Khoa/Doanh nghiệp đề xuất')
    ], string='Nguồn đề xuất', default='gv_de_xuat', required=True)

    giang_vien_de_xuat_id = fields.Many2one('quanly.giangvien', string='Giảng viên đề xuất')
    sinh_vien_de_xuat_id = fields.Many2one('quanly.sinhvien', string='Sinh viên đề xuất')

    ten_de_tai = fields.Char(string='Tên đề tài', required=True)
    ten_de_tai_key = fields.Char(
        string='Khóa tên đề tài chuẩn hóa',
        compute='_compute_ten_de_tai_key',
        store=True,
        index=True,
    )
    mo_ta = fields.Text(string='Mô tả mục tiêu & yêu cầu đề tài')
    giai_doan_dot = fields.Selection(related='dot_do_an_id.trang_thai')
    de_tai_ids = fields.One2many('quanly.detai', 'ngan_hang_de_tai_id')
    luot_chon_ids = fields.One2many(
        'quanly.dangky', 'de_tai_chon_id', string='Sinh viên đã chọn',
        groups='quanly_datn.group_datn_truong_bo_mon',
    )
    duoc_chon = fields.Boolean(compute='_compute_can_choose')
    da_chon_cua_toi = fields.Boolean(compute='_compute_can_choose')
    sua_duoc = fields.Boolean(compute='_compute_can_edit')
    trang_thai = fields.Selection([
        ('du_thao', 'Cần chỉnh sửa'),
        ('cho_duyet', 'Chờ Trưởng bộ môn duyệt'),
        ('da_duyet', 'Còn trống'),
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

    @api.depends('ten_de_tai')
    def _compute_ten_de_tai_key(self):
        for proposal in self:
            proposal.ten_de_tai_key = normalize_topic_title(proposal.ten_de_tai)

    def _title_conflicts(self, official=False):
        """A lecturer may re-use their own proposal in another batch only."""
        self.ensure_one()
        if self.loai_de_tai != 'gv_de_xuat' or not self.giang_vien_de_xuat_id:
            return []
        source = 'ngan_hang_de_tai_id.' if official else ''
        return ['|', ('dot_do_an_id', '=', self.dot_do_an_id.id),
                (source + 'giang_vien_de_xuat_id', '!=', self.giang_vien_de_xuat_id.id)]

    @api.constrains('ten_de_tai', 'dot_do_an_id', 'trang_thai')
    def _check_trung_lap_de_tai(self):
        Topic = self.env['quanly.detai'].sudo()
        Bank = self.env['quanly.nganhangdetai'].sudo()
        for proposal in self:
            key = normalize_topic_title(proposal.ten_de_tai)
            if not key:
                raise ValidationError(_('Tên đề tài không được để trống.'))
            if proposal.trang_thai == 'tu_choi':
                continue
            dup_topic = Topic.search([
                ('ten_de_tai_key', '=', key),
                ('id', 'not in', proposal.de_tai_ids.ids),
            ] + proposal._title_conflicts(official=True), limit=1)
            if dup_topic:
                raise ValidationError(_(
                    'Tên đề tài "%(title)s" bị trùng với đề tài đã có ở đợt "%(batch)s" (%(code)s).',
                    title=proposal.ten_de_tai,
                    batch=dup_topic.dot_do_an_id.ten_dot,
                    code=dup_topic.ma_de_tai,
                ))
            dup_bank = Bank.search(proposal._title_conflicts() + [
                ('ten_de_tai_key', '=', key),
                ('id', '!=', proposal.id),
                ('trang_thai', '!=', 'tu_choi'),
            ], limit=1)
            if dup_bank:
                raise ValidationError(_(
                    'Tên đề tài "%(title)s" đã tồn tại trong Ngân hàng đề tài ở đợt "%(batch)s".',
                    title=proposal.ten_de_tai,
                    batch=dup_bank.dot_do_an_id.ten_dot,
                ))

