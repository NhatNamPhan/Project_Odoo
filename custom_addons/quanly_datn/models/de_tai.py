# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import float_round
from .dot_do_an import normalize_topic_title
from .rubric import STAFF


class DeTai(models.Model):
    _inherit = ['quanly.ui.permissions', 'quanly.auto.code']
    _name = 'quanly.detai'
    _table = 'detai'
    _description = 'Đề tài tốt nghiệp chính thức'
    _rec_name = 'ten_de_tai'

    _datn_auto_code_field = 'ma_de_tai'
    _datn_code_sequence_xmlid = 'quanly_datn.seq_detai'
    _datn_fixed_code_fields = ('ma_de_tai',)

    ma_de_tai = fields.Char(string='Mã đề tài', required=True, readonly=True, copy=False, default=lambda self: _('Tự động khi lưu'))
    ten_de_tai = fields.Char(string='Tên đề tài tốt nghiệp', required=True)
    ten_de_tai_key = fields.Char(
        string='Khóa tên đề tài chuẩn hóa',
        compute='_compute_ten_de_tai_key',
        store=True,
        index=True,
    )
    mo_ta = fields.Text(string='Mô tả chi tiết nội dung')

    dang_ky_id = fields.Many2one('quanly.dangky', string='Sinh viên thực hiện', required=True, ondelete='restrict')
    sinh_vien_id = fields.Many2one(
        'quanly.sinhvien', 
        string='Sinh viên', 
        related='dang_ky_id.sinh_vien_id', 
        store=True, 
        readonly=True
    )
    dot_do_an_id = fields.Many2one(
        'quanly.dotdoan', 
        string='Đợt làm đồ án', 
        related='dang_ky_id.dot_do_an_id', 
        store=True, 
        readonly=True
    )

    ngan_hang_de_tai_id = fields.Many2one('quanly.nganhangdetai', string='Nguồn từ Ngân hàng đề tài', required=True, ondelete='restrict')
    loai_de_tai_nguon = fields.Selection(related='ngan_hang_de_tai_id.loai_de_tai')
    giang_vien_huong_dan_id = fields.Many2one('quanly.giangvien', string='Giảng viên hướng dẫn', required=True)
    hoi_dong_id = fields.Many2one('quanly.hoidong', string='Hội đồng bảo vệ', ondelete='set null')
    chuyen_nganh_id = fields.Many2one(related='giang_vien_huong_dan_id.chuyen_nganh_id', string='Chuyên ngành')

    diem_quyen = fields.Float('Điểm quyển (lịch sử)', readonly=True, digits=(4, 2), groups=STAFF, copy=False)
    quyen_da_nhap = fields.Boolean('Thư ký đã ghi điểm', copy=False)
    quyen_da_duyet = fields.Boolean('Chủ tịch đã xác nhận', copy=False)
    bien_ban = fields.Text('Biên bản và yêu cầu chỉnh sửa', copy=False)
    archive_ok = fields.Boolean('GVHD đã duyệt lưu chiểu', copy=False)
    archive_feedback = fields.Text('Phản hồi lưu chiểu', copy=False)
    ui_secretary = fields.Boolean(compute='_secretary')
    can_archive = fields.Boolean(compute='_compute_published_result')
    council_state = fields.Selection(related='hoi_dong_id.trang_thai')
    defense_slot = fields.Datetime('Giờ bảo vệ', copy=False)
    @api.depends_context('uid')
    def _secretary(self):
        for r in self:
            r.ui_secretary = bool(r.hoi_dong_id.thanh_vien_ids.filtered(
                lambda m: m.vai_tro == 'thu_ky' and m.giang_vien_id.user_id == self.env.user))

    def _record_review(self, points):
        self.ensure_one()
        self.env.cr.execute('UPDATE detai SET write_date=write_date WHERE id=%s', [self.id])
        self.invalidate_recordset()
        if self.da_khoa_diem or self.pb_da_cham or self.trang_thai!='cho_bao_ve':
            raise UserError(_('Đề tài không còn mở chấm phản biện.'))
        super().write({'diem_phan_bien': points, 'pb_da_cham': True})
        self._try_finish_defense()

    def action_absent(self):
        self.ensure_one()
        self.check_access('write')
        if (not self._is_department_head() or self.trang_thai != 'cho_bao_ve' or self.council_state != 'dang_cham'
                or self.pb_da_cham or self.phieu_cham_diem_ids.filtered(lambda p:p.trang_thai == 'da_cham')):
            raise UserError(_('Chỉ Trưởng bộ môn ghi vắng trước khi có điểm hội đồng.'))
        super().write({'trang_thai':'vang'})

    def action_review_archive(self):
        self.ensure_one()
        self.check_access('write')
        if not self._is_gvhd() or not self.bao_cao_luu_chieu or self.trang_thai != 'da_bao_ve' or self.council_state != 'hoan_thanh':
            raise AccessError(_('Chỉ GVHD duyệt bản lưu chiểu đã nộp sau công bố.'))
        super().write({'archive_ok': True})

    bao_cao_luu_chieu = fields.Binary(string='Báo cáo đã chỉnh sửa sau bảo vệ', copy=False)
    ten_luu_chieu = fields.Char(copy=False)
    ket_qua_cong_bo = fields.Char(string='Kết quả công bố', compute='_compute_published_result')

    @api.depends('hoi_dong_id.trang_thai', 'diem_tong_ket', 'xep_loai', 'da_khoa_diem')
    def _compute_published_result(self):
        labels = dict(self._fields['xep_loai'].selection)
        for rec in self:
            topic = rec.sudo()
            rec.ket_qua_cong_bo = False
            rec.can_archive = False
            if topic.da_khoa_diem and topic.hoi_dong_id.trang_thai == 'hoan_thanh':
                rec.can_archive = topic.diem_tong_ket >= 5
                rec.ket_qua_cong_bo = _(
                    'TB hội đồng %(hdong)s · GVHD %(hd)s · %(label)s %(pb)s · Tổng kết %(total)s · %(rank)s',
                    label=_('Điểm quyển (lịch sử)') if topic.diem_lich_su else _('GVPB'),
                    hd=topic.diem_gvhd, pb=topic.diem_quyen if topic.diem_lich_su else topic.diem_phan_bien,
                    hdong=topic.diem_hoi_dong_tb, total=topic.diem_tong_ket, rank=labels[topic.xep_loai],
                )

    link_github = fields.Char(string='Link Github / Source Code')
    link_demo = fields.Char(string='Link Demo sản phẩm')

    gvhd_da_duyet = fields.Boolean(string='GVHD đồng ý cho bảo vệ', default=False)
    nhan_xet_tong_ket = fields.Text(string='Nhận xét tổng kết của GVHD')

    diem_gvhd = fields.Float(groups=STAFF, string='Điểm GVHD (thang 10)', digits=(4, 2))
    diem_gvhd_da_nhap = fields.Boolean(string='Đã nhập điểm GVHD', default=False, readonly=True, copy=False)
    diem_hoi_dong_tb = fields.Float(groups=STAFF, string='Điểm TB Hội đồng', digits=(4, 2), compute='_compute_diem_hoi_dong', store=True)
    chenh_lech_diem_hd = fields.Float(groups=STAFF, string='Chênh lệch điểm HĐ', digits=(4, 2), compute='_compute_chenh_lech_diem', store=True)
    canh_bao_chenh_lech_diem = fields.Boolean(string='Cảnh báo chênh lệch > 2,0', compute='_compute_chenh_lech_diem', store=True)
    diem_tong_ket = fields.Float(groups=STAFF, string='Điểm tổng kết cuối cùng', digits=(4, 1), compute='_compute_diem_tong_ket', store=True)
    xep_loai = fields.Selection([
        ('chua_du_diem', 'Chưa đủ điểm'),
        ('xuat_sac', 'Xuất sắc'),
        ('gioi', 'Giỏi'),
        ('kha', 'Khá'),
        ('trung_binh', 'Trung bình'),
        ('khong_dat', 'Không đạt')
    ], groups=STAFF, string='Xếp loại', compute='_compute_diem_tong_ket', store=True)

    da_khoa_diem = fields.Boolean(string='Đã khóa điểm', default=False)
    trang_thai = fields.Selection([
        ('dang_thuc_hien', 'Đang thực hiện'),
        ('cho_xac_nhan_bao_ve', 'Chờ GVHD xác nhận bảo vệ'),
        ('vang', 'Vắng bảo vệ'),
        ('cho_bao_ve', 'Đủ điều kiện chờ bảo vệ'),
        ('khong_duoc_bao_ve', 'Không được bảo vệ'),
        ('da_bao_ve', 'Đã bảo vệ xong'),
        ('da_luu_chieu', 'Đã nộp lưu chiểu')
    ], string='Trạng thái đề tài', default='dang_thuc_hien')

    bao_cao_ids = fields.One2many('quanly.baocao', 'de_tai_id', string='Danh sách nộp báo cáo')
    hinh_anh_ids = fields.One2many('quanly.hinhanhdetai', 'de_tai_id', string='Thư viện ảnh sản phẩm (Showcase)')
    phieu_cham_diem_ids = fields.One2many('quanly.phieuchamdiem', 'de_tai_id', string='Phiếu chấm điểm hội đồng')

    _sql_constraints = [
        ('ma_de_tai_uniq', 'unique(ma_de_tai)', 'Mã đề tài đã tồn tại!'),
        ('dang_ky_uniq', 'unique(dang_ky_id)', 'Mỗi sinh viên chỉ được giao một đề tài trong đợt.'),
        ('nguon_de_tai_uniq', 'unique(ngan_hang_de_tai_id)', 'Đề tài trong ngân hàng đã được giao cho sinh viên khác.'),
    ]

    @api.constrains('dang_ky_id', 'ngan_hang_de_tai_id', 'giang_vien_huong_dan_id')
    def _check_phan_cong_gvhd(self):
        for rec in self:
            proposal = rec.ngan_hang_de_tai_id
            if proposal.loai_de_tai == 'gv_de_xuat' and rec.giang_vien_huong_dan_id != proposal.giang_vien_de_xuat_id:
                raise ValidationError(_('GVHD phải là chính giảng viên đã đề xuất đề tài.'))
            if (rec.sinh_vien_id.chuyen_nganh_id
                    and rec.giang_vien_huong_dan_id.chuyen_nganh_id != rec.sinh_vien_id.chuyen_nganh_id):
                raise ValidationError(_('Chỉ chọn GVHD cùng chuyên ngành với sinh viên.'))

    @api.constrains('dang_ky_id', 'ngan_hang_de_tai_id', 'hoi_dong_id')
    def _check_phan_cong(self):
        for rec in self:
            if rec.dang_ky_id.trang_thai != 'da_duyet':
                raise ValidationError(_('Chỉ được giao đề tài cho sinh viên có trong danh sách của đợt.'))
            if rec.dang_ky_id.de_tai_chon_id and rec.ngan_hang_de_tai_id != rec.dang_ky_id.de_tai_chon_id:
                raise ValidationError(_('Nguồn đề tài phải khớp với đề tài sinh viên đã chọn.'))
            if rec.ngan_hang_de_tai_id and (
                rec.ngan_hang_de_tai_id.dot_do_an_id != rec.dot_do_an_id
                or (rec.sinh_vien_id.chuyen_nganh_id and rec.ngan_hang_de_tai_id.chuyen_nganh_id != rec.sinh_vien_id.chuyen_nganh_id)
                or rec.ngan_hang_de_tai_id.trang_thai not in ('da_duyet', 'da_chon')
                or (rec.ngan_hang_de_tai_id.loai_de_tai == 'sv_de_xuat'
                    and rec.ngan_hang_de_tai_id.sinh_vien_de_xuat_id != rec.sinh_vien_id)
            ):
                raise ValidationError(_('Đề tài đề xuất phải được duyệt và thuộc cùng đợt đồ án.'))
            if rec.hoi_dong_id and (
                rec.hoi_dong_id.dot_do_an_id != rec.dot_do_an_id
                or rec.hoi_dong_id.chuyen_nganh_id != rec.chuyen_nganh_id
            ):
                raise ValidationError(_('Hội đồng phải thuộc cùng đợt đồ án và chuyên ngành của sinh viên.'))
            if rec.phieu_cham_diem_ids and any(
                phieu.hoi_dong_giang_vien_id.hoi_dong_id != rec.hoi_dong_id
                for phieu in rec.phieu_cham_diem_ids
            ):
                raise ValidationError(_('Không thể đổi hội đồng khi đã có phiếu chấm của hội đồng khác.'))

    @api.depends('ten_de_tai')
    def _compute_ten_de_tai_key(self):
        for rec in self:
            rec.ten_de_tai_key = normalize_topic_title(rec.ten_de_tai)

    @api.constrains('ten_de_tai', 'dot_do_an_id', 'ngan_hang_de_tai_id')
    def _check_trung_lap_de_tai(self):
        Topic = self.env['quanly.detai'].sudo()
        Bank = self.env['quanly.nganhangdetai'].sudo()
        for rec in self:
            key = normalize_topic_title(rec.ten_de_tai)
            if not key:
                raise ValidationError(_('Tên đề tài tốt nghiệp không được để trống.'))
            dup_topic = Topic.search(rec.ngan_hang_de_tai_id._title_conflicts(official=True) + [
                ('ten_de_tai_key', '=', key),
                ('id', '!=', rec.id),
            ], limit=1)
            if dup_topic:
                raise ValidationError(_(
                    'Tên đề tài "%(title)s" bị trùng với đề tài "%(code)s" ở đợt "%(batch)s".',
                    title=rec.ten_de_tai,
                    code=dup_topic.ma_de_tai,
                    batch=dup_topic.dot_do_an_id.ten_dot,
                ))
            dup_bank = Bank.search(rec.ngan_hang_de_tai_id._title_conflicts() + [
                ('ten_de_tai_key', '=', key),
                ('id', '!=', rec.ngan_hang_de_tai_id.id),
                ('trang_thai', '!=', 'tu_choi'),
            ], limit=1)
            if dup_bank:
                raise ValidationError(_(
                    'Tên đề tài "%(title)s" đã được đề xuất ở đợt "%(batch)s" trong Ngân hàng đề tài.',
                    title=rec.ten_de_tai,
                    batch=dup_bank.dot_do_an_id.ten_dot,
                ))

    @api.constrains('diem_gvhd')
    def _check_diem_gvhd(self):
        for rec in self:
            if not 0 <= rec.diem_gvhd <= 10:
                raise ValidationError(_('Điểm GVHD phải nằm trong khoảng 0 đến 10.'))

    @api.depends('trang_thai', 'phieu_cham_diem_ids.trang_thai', 'phieu_cham_diem_ids.diem_cham')
    def _compute_diem_hoi_dong(self):
        for rec in self:
            phieu = rec.phieu_cham_diem_ids.filtered(lambda p: p.trang_thai == 'da_cham') if rec.trang_thai in ('da_bao_ve', 'da_luu_chieu') else self.env['quanly.phieuchamdiem']
            rec.diem_hoi_dong_tb = round(sum(phieu.mapped('diem_cham')) / len(phieu), 2) if phieu else 0.0

    @api.depends('phieu_cham_diem_ids.trang_thai', 'phieu_cham_diem_ids.diem_cham')
    def _compute_chenh_lech_diem(self):
        for rec in self:
            scores = rec.phieu_cham_diem_ids.filtered(lambda p: p.trang_thai == 'da_cham').mapped('diem_cham')
            if len(scores) >= 2:
                diff = round(max(scores) - min(scores), 4)
                rec.chenh_lech_diem_hd = round(diff, 2)
                rec.canh_bao_chenh_lech_diem = diff > 2.0
            else:
                rec.chenh_lech_diem_hd = 0.0
                rec.canh_bao_chenh_lech_diem = False

    def _is_department_head(self):
        return self.env.user.has_group('quanly_datn.group_datn_truong_bo_mon')

    def _current_sinh_vien(self):
        return self.env['quanly.sinhvien'].search([('user_id', '=', self.env.user.id)], limit=1)

    def _is_gvhd(self):
        return all(rec.giang_vien_huong_dan_id.user_id == self.env.user for rec in self)

    def _is_hoi_dong_chu_tich(self):
        return bool(self) and all(
            bool(rec.hoi_dong_id.thanh_vien_ids.filtered(
                lambda m: m.vai_tro == 'chu_tich' and m.giang_vien_id.user_id == self.env.user
            ))
            for rec in self
        )

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access('create')
        default_registration = self.env.context.get('default_dang_ky_id')
        self.env['quanly.dangky'].browse([
            vals.get('dang_ky_id') or default_registration for vals in vals_list
            if vals.get('dang_ky_id') or default_registration
        ])._lock_topic_choice()
        for vals in vals_list:
            registration = self.env['quanly.dangky'].browse(vals.get('dang_ky_id') or default_registration)
            source_id = vals.get('ngan_hang_de_tai_id', self.env.context.get('default_ngan_hang_de_tai_id'))
            if not source_id:
                raise ValidationError(_('Đề tài chính thức phải có nguồn từ ngân hàng đề tài đã được duyệt.'))
            source = self.env['quanly.nganhangdetai'].browse(source_id)
            registration.dot_do_an_id._check_open()
            if (not registration or not self.env.su or registration.de_tai_ids or source.trang_thai != 'da_duyet'
                    or registration.de_tai_chon_id != source or not registration.gvhd_id):
                raise UserError(_('Chỉ tạo đề tài qua đăng ký hoặc duyệt đề xuất.'))
            if vals.get('giang_vien_huong_dan_id', registration.gvhd_id.id) != registration.gvhd_id.id:
                raise UserError(_('GVHD phải khớp phân công của Trưởng bộ môn.'))
            if set(vals) - {'dang_ky_id', 'ten_de_tai', 'mo_ta', 'ngan_hang_de_tai_id', 'giang_vien_huong_dan_id'}:
                raise UserError(_('Dùng nút Giao đề tài trên hồ sơ đã duyệt.'))
            vals.update(dang_ky_id=registration.id, ngan_hang_de_tai_id=source.id,
                        giang_vien_huong_dan_id=registration.gvhd_id.id, ten_de_tai=source.ten_de_tai,
                        trang_thai='dang_thuc_hien', da_khoa_diem=False, gvhd_da_duyet=False,
                        diem_gvhd_da_nhap=False)
        # The assignment above supplies the only accepted defaults. Context
        # defaults must not inject grades or a council into a new thesis.
        context = {k: v for k, v in self.env.context.items() if not k.startswith('default_')}
        for vals in vals_list:
            vals.update(gvpb_id=False, diem_lich_su=False, pb_da_cham=False, diem_phan_bien=0,
                        quyen_da_nhap=False, quyen_da_duyet=False, diem_quyen=0)
        records = super(DeTai, self.with_context(context)).create(vals_list).with_env(self.env)
        records.mapped('ngan_hang_de_tai_id')._sync_selection_state()
        return records

    def _check_bao_cao_dat(self):
        for rec in self:
            periods = self.env['quanly.dotbaocao'].sudo().search([('dot_do_an_id', '=', rec.dot_do_an_id.id)])
            if not periods.filtered('la_ban_cuoi'):
                raise UserError(_('Cần một mốc báo cáo được đánh dấu bản cuối để xét bảo vệ.'))
            for period in periods.filtered(lambda p: p.bat_buoc or p.la_ban_cuoi):
                latest = self.env['quanly.baocao'].sudo().search([
                    ('de_tai_id', '=', rec.id), ('dot_bao_cao_id', '=', period.id), ('trang_thai', '!=', 'nhap')
                ], order='phien_ban desc, id desc', limit=1)
                if not latest or latest.trang_thai != 'dat':
                    raise UserError(_('Cần đạt báo cáo mới nhất ở mốc bắt buộc %s.', period.ten_dot_bao_cao))

    def _check_du_diem(self):
        for rec in self:
            members = rec.hoi_dong_id.thanh_vien_ids
            graded = rec.sudo().phieu_cham_diem_ids.filtered(lambda p: p.trang_thai == 'da_cham').mapped('hoi_dong_giang_vien_id')
            if not (rec.pb_da_cham or rec.diem_lich_su) or not rec.diem_gvhd_da_nhap or not members or members - graded:
                raise UserError(_('Cần điểm GVHD, điểm phản biện đã xác nhận và đủ phiếu đã chấm của mọi thành viên.'))
            if rec.canh_bao_chenh_lech_diem:
                raise UserError(_(
                    'Chênh lệch điểm giữa các thành viên Hội đồng của đề tài %(topic)s là %(diff).2f điểm '
                    '(vượt quá 2,0 điểm theo quy định). Hội đồng cần họp thống nhất lại và mở lại phiếu chấm trước khi hoàn thành.',
                    topic=rec.ma_de_tai,
                    diff=rec.chenh_lech_diem_hd,
                ))

    def _try_finish_defense(self):
        """Finish each thesis on its last confirmed grade, independently of peers."""
        topics = self.sudo().filtered(lambda dt: dt.trang_thai == 'cho_bao_ve')
        if not topics:
            return
        # Serialize final confirmations on the thesis. Under Odoo's transaction
        # isolation concurrent graders retry rather than both missing completion.
        self.env.cr.execute(
            'UPDATE detai SET write_date = NOW() WHERE id IN %s', [tuple(sorted(topics.ids))]
        )
        topics.invalidate_recordset([
            'trang_thai', 'diem_gvhd_da_nhap', 'pb_da_cham', 'phieu_cham_diem_ids',
            'chenh_lech_diem_hd', 'canh_bao_chenh_lech_diem',
        ])
        for rec in topics:
            if rec.trang_thai != 'cho_bao_ve' or not rec.diem_gvhd_da_nhap or not rec.pb_da_cham:
                continue
            if rec.dot_do_an_id.trang_thai != 'dang_bao_ve' or rec.hoi_dong_id.trang_thai not in ('dang_cham', 'hoan_thanh'):
                continue
            papers = rec.phieu_cham_diem_ids
            papers.invalidate_recordset(['trang_thai', 'diem_cham'])
            members = rec.hoi_dong_id.thanh_vien_ids
            graded = papers.filtered(lambda p: p.trang_thai == 'da_cham').mapped('hoi_dong_giang_vien_id')
            if len(members) not in (3, 5) or members - graded:
                continue
            if rec.canh_bao_chenh_lech_diem:
                continue
            rec._validate_transition('da_bao_ve')
            # The grader may confirm only their own sheet. The system,
            # after checking all sheets and spread <= 2.0, performs this derived transition.
            super(DeTai, rec).write({'trang_thai': 'da_bao_ve', 'da_khoa_diem': True})

    def _validate_transition(self, target):
        self.mapped('dot_do_an_id')._check_open()
        allowed = {
            'dang_thuc_hien': ('cho_xac_nhan_bao_ve',),
            'cho_xac_nhan_bao_ve': ('cho_bao_ve', 'khong_duoc_bao_ve'),
            'khong_duoc_bao_ve': ('dang_thuc_hien',),
            'cho_bao_ve': ('da_bao_ve',),
            'da_bao_ve': ('da_luu_chieu',),
        }
        for rec in self:
            if target == rec.trang_thai:
                continue
            if target not in allowed.get(rec.trang_thai, ()):
                raise UserError(_('Không được bỏ qua hoặc quay ngược trạng thái đề tài.'))
            if target in ('cho_xac_nhan_bao_ve', 'cho_bao_ve', 'da_bao_ve'):
                rec._check_bao_cao_dat()
            if target == 'da_bao_ve':
                if not rec.hoi_dong_id or rec.hoi_dong_id.trang_thai not in ('dang_cham', 'hoan_thanh') or not rec.gvhd_da_duyet:
                    raise UserError(_('Chỉ hoàn tất bảo vệ khi hội đồng đang chấm và GVHD đã đồng ý.'))
                rec._check_du_diem()
            if target == 'da_luu_chieu' and (not rec.archive_ok or not rec.bao_cao_luu_chieu or rec.hoi_dong_id.trang_thai != 'hoan_thanh'):
                raise UserError(_('Cần GVHD kiểm tra bản lưu chiểu sau khi công bố.'))

    def write(self, vals):
        self.check_access('write')
        if set(vals) & {'trang_thai', 'da_khoa_diem', 'gvhd_da_duyet', 'quyen_da_duyet', 'quyen_da_nhap', 'diem_quyen', 'archive_ok',
                        'diem_phan_bien','pb_da_cham','phieu_pb_ids','diem_lich_su',
                        'diem_tong_ket', 'diem_hoi_dong_tb', 'xep_loai', 'chenh_lech_diem_hd',
                        'canh_bao_chenh_lech_diem', 'diem_gvhd_da_nhap', 'phieu_cham_diem_ids',
                        'dang_ky_id', 'ngan_hang_de_tai_id', 'ten_de_tai', 'giang_vien_huong_dan_id'}:
            raise AccessError(_('Không sửa trực tiếp phân công, trạng thái hoặc kết quả đã tính.'))
        self.mapped('dot_do_an_id')._check_open()
        if any(rec.trang_thai == 'da_luu_chieu' for rec in self):
            raise UserError(_('Đề tài đã lưu chiểu, không được thay đổi nội dung đã nộp.'))
        if 'bien_ban' in vals:
            if set(vals) != {'bien_ban'} or any(not r.ui_secretary or r.council_state!='dang_cham'
                    or r.hoi_dong_id.chair_ready or r.diem_lich_su for r in self):
                raise AccessError(_('Chỉ Thư ký được ghi biên bản khi hội đồng đang chấm.'))
            return super().write(vals)
        if 'archive_feedback' in vals:
            if set(vals) != {'archive_feedback'} or not self._is_gvhd() or any(r.trang_thai != 'da_bao_ve' for r in self):
                raise AccessError(_('Chỉ GVHD được phản hồi bản lưu chiểu.'))
            return super().write(dict(vals, archive_ok=False))
        if 'defense_slot' in vals and (not self._is_department_head() or any(r.council_state != 'du_thao' for r in self)):
            raise UserError(_('Chỉ Trưởng bộ môn xếp giờ trước khi chốt lịch.'))
        if set(vals) & {'bao_cao_luu_chieu', 'ten_luu_chieu'}:
            if any(r.sinh_vien_id.user_id != self.env.user or r.trang_thai != 'da_bao_ve'
                   or r.sudo().diem_tong_ket < 5 or r.hoi_dong_id.trang_thai != 'hoan_thanh' for r in self):
                raise AccessError(_('Sinh viên nộp bản lưu chiểu sau khi hội đồng công bố kết quả.'))
        if set(vals) & {'diem_gvhd', 'nhan_xet_tong_ket'} and (not self._is_gvhd() or any(
            r.trang_thai != 'cho_xac_nhan_bao_ve' or r.da_khoa_diem for r in self
        )):
            raise AccessError(_('Chỉ GVHD nhập điểm hướng dẫn khi chưa khóa.'))
        if 'hoi_dong_id' in vals:
            if not self._is_department_head():
                raise AccessError(_('Chỉ Trưởng bộ môn xếp hội đồng.'))
            if vals['hoi_dong_id'] and any(r.trang_thai != 'cho_bao_ve' or not r.gvhd_da_duyet for r in self):
                raise UserError(_('Chỉ phân hội đồng khi GVHD đồng ý cho bảo vệ.'))
            new_council = self.env['quanly.hoidong'].browse(vals['hoi_dong_id'])
            if any(rec.hoi_dong_id and rec.hoi_dong_id.trang_thai != 'du_thao' for rec in self) or (new_council and new_council.trang_thai != 'du_thao'):
                raise UserError(_('Chỉ được phân công đề tài vào hội đồng còn dự thảo.'))
        if self._is_department_head() and not set(vals) & {'diem_gvhd', 'nhan_xet_tong_ket'}:
            return super().write(vals)

        changed_fields = set(vals)
        if self.env.user.has_group('quanly_datn.group_datn_sinh_vien'):
            sinh_vien = self._current_sinh_vien()
            if not sinh_vien or any(rec.sinh_vien_id != sinh_vien for rec in self):
                raise AccessError(_('Bạn chỉ được cập nhật đề tài của chính mình.'))
            allowed_fields = {'mo_ta', 'link_github', 'link_demo', 'bao_cao_luu_chieu', 'ten_luu_chieu'}
            if not changed_fields.issubset(allowed_fields):
                raise AccessError(_('Sinh viên chỉ được cập nhật mô tả và các liên kết của đề tài.'))
            if set(vals) & {'bao_cao_luu_chieu','ten_luu_chieu'}:
                vals = dict(vals, archive_ok=False, archive_feedback=False)
            return super().write(vals)

        if self.env.user.has_group('quanly_datn.group_datn_giang_vien'):
            if not self._is_gvhd():
                raise AccessError(_('Chỉ giảng viên hướng dẫn của đề tài mới được thực hiện thao tác này.'))
            allowed_fields = {'diem_gvhd', 'nhan_xet_tong_ket'}
            if not changed_fields.issubset(allowed_fields):
                raise AccessError(_('Giảng viên chỉ được cập nhật nhận xét, điểm và xác nhận bảo vệ.'))
            values = dict(vals)
            if 'diem_gvhd' in vals:
                values['diem_gvhd_da_nhap'] = True
            return super().write(values)

        raise AccessError(_('Bạn không có quyền cập nhật đề tài này.'))

    def unlink(self):
        self.mapped('dot_do_an_id')._check_open()
        if any(rec.trang_thai != 'dang_thuc_hien' or rec.bao_cao_ids or rec.phieu_cham_diem_ids or rec.hoi_dong_id or rec.diem_gvhd_da_nhap or rec.diem_gvhd or rec.da_khoa_diem for rec in self):
            raise UserError(_('Không thể xóa đề tài đã phát sinh báo cáo hoặc phân công bảo vệ.'))
        proposals = self.mapped('ngan_hang_de_tai_id')
        result = super().unlink()
        proposals._sync_selection_state()
        return result

    def _check_can_withdraw(self):
        self.check_access('unlink')
        if not self.env.su and not self._is_department_head():
            raise AccessError(_('Chỉ Trưởng bộ môn được hủy tham gia đồ án.'))
        if self:
            # Serialize withdrawal with grading, including an entered score of zero.
            self.env.cr.execute(
                'UPDATE detai SET write_date = write_date WHERE id IN %s',
                [tuple(sorted(self.ids))],
            )
        self.mapped('dot_do_an_id')._check_open()
        for rec in self:
            if (rec.da_khoa_diem or rec.gvhd_da_duyet or rec.diem_gvhd_da_nhap or rec.diem_gvhd
                    or rec.trang_thai in ('da_bao_ve', 'da_luu_chieu')
                    or any(p.trang_thai == 'da_cham' for p in rec.phieu_cham_diem_ids)):
                raise UserError(_(
                    'Không thể xóa hoặc hủy tham gia của %(student)s: đề tài %(topic)s đã có điểm. '
                    'Cần giữ hồ sơ để bảo toàn kết quả học tập.',
                    student=rec.sinh_vien_id.ho_ten, topic=rec.ma_de_tai,
                ))
            if rec.hoi_dong_id and rec.hoi_dong_id.trang_thai != 'du_thao':
                raise UserError(_(
                    'Đề tài %(topic)s của %(student)s đã được chốt lịch bảo vệ, không thể xóa khỏi đợt.',
                    topic=rec.ma_de_tai, student=rec.sinh_vien_id.ho_ten,
                ))

    def _unlink_for_withdrawal(self):
        """Remove an ungraded thesis only as part of an admin withdrawal."""
        self._check_can_withdraw()
        proposals = self.mapped('ngan_hang_de_tai_id')
        self.mapped('bao_cao_ids')._unlink_for_withdrawal()
        self.mapped('phieu_cham_diem_ids').unlink()
        self.mapped('hinh_anh_ids').unlink()
        self.env['quanly.tinnhan'].search([('de_tai_id', 'in', self.ids)]).unlink()
        result = super().unlink()
        proposals._sync_selection_state()
        return result

    def action_gui_xac_nhan_bao_ve(self):
        self.ensure_one()
        sinh_vien = self._current_sinh_vien()
        if not sinh_vien or self.sinh_vien_id != sinh_vien:
            raise AccessError(_('Chỉ sinh viên thực hiện đề tài mới được gửi yêu cầu bảo vệ.'))
        if self.trang_thai != 'dang_thuc_hien':
            raise UserError(_('Đề tài không ở trạng thái có thể gửi yêu cầu bảo vệ.'))

        if self.dot_do_an_id.trang_thai != 'dang_thuc_hien':
            raise UserError(_('Chỉ gửi yêu cầu bảo vệ khi đang thực hiện đồ án.'))
        self._validate_transition('cho_xac_nhan_bao_ve')
        super().write({'trang_thai': 'cho_xac_nhan_bao_ve'})

    def action_xac_nhan_bao_ve(self):
        if not self._is_gvhd():
            raise AccessError(_('Chỉ giảng viên hướng dẫn của đề tài mới được xác nhận bảo vệ.'))
        if any(rec.trang_thai != 'cho_xac_nhan_bao_ve' for rec in self):
            raise UserError(_('Đề tài cần ở trạng thái chờ xác nhận bảo vệ.'))
        if any(not r.diem_gvhd_da_nhap for r in self):
            raise UserError(_('GVHD cần nhập điểm trước khi đồng ý bảo vệ.'))
        self._validate_transition('cho_bao_ve')
        super().write({'gvhd_da_duyet': True, 'trang_thai': 'cho_bao_ve'})

    def _return_for_revision(self):
        pending = self.filtered(lambda t: t.trang_thai == 'cho_xac_nhan_bao_ve')
        if pending:
            super(DeTai, pending).write({'trang_thai': 'dang_thuc_hien', 'gvhd_da_duyet': False,
                                         'diem_gvhd_da_nhap': False, 'diem_gvhd': 0})

    def action_tu_choi_bao_ve(self):
        if not self._is_gvhd():
            raise AccessError(_('Chỉ giảng viên hướng dẫn của đề tài mới được từ chối bảo vệ.'))
        if any(rec.trang_thai != 'cho_xac_nhan_bao_ve' for rec in self):
            raise UserError(_('Đề tài cần ở trạng thái chờ xác nhận bảo vệ.'))
        self._validate_transition('khong_duoc_bao_ve')
        super().write({'gvhd_da_duyet': False, 'trang_thai': 'khong_duoc_bao_ve'})

    def action_cho_lam_lai(self):
        if not self._is_gvhd() and not self._is_department_head():
            raise AccessError(_('Chỉ GVHD hoặc Trưởng bộ môn được cho phép bổ sung báo cáo.'))
        if any(rec.trang_thai != 'khong_duoc_bao_ve' for rec in self):
            raise UserError(_('Chỉ mở lại đề tài bị từ chối bảo vệ.'))
        if any(r.gvhd_da_duyet or r.dot_do_an_id.trang_thai != 'dang_thuc_hien' for r in self):
            raise UserError(_('Không mở lại khi đợt đã sang bảo vệ.'))
        self._validate_transition('dang_thuc_hien')
        super().write({'trang_thai': 'dang_thuc_hien', 'gvhd_da_duyet': False})

    def action_xac_nhan_diem_gvhd(self):
        if not self._is_gvhd():
            raise AccessError(_('Chỉ GVHD xác nhận điểm hướng dẫn.'))
        for rec in self:
            # Explicit confirmation makes a legitimate zero distinguishable
            # from the default zero on a newly assigned thesis.
            rec.write({'diem_gvhd': rec.diem_gvhd})

    def action_luu_chieu(self):
        if not self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem'):
            raise AccessError(_('Chỉ Admin xác nhận lưu chiểu.'))
        self._validate_transition('da_luu_chieu')
        super().write({'trang_thai': 'da_luu_chieu'})

    def action_mo_lai_cham_diem(self):
        if not self._is_department_head() and not self._is_hoi_dong_chu_tich():
            raise AccessError(_('Chỉ Trưởng bộ môn hoặc Chủ tịch Hội đồng được mở lại phiếu chấm để thống nhất điểm.'))
        self.mapped('dot_do_an_id')._check_open()
        for rec in self:
            if rec.da_khoa_diem or rec.trang_thai != 'cho_bao_ve' or rec.hoi_dong_id.trang_thai != 'dang_cham':
                raise UserError(_('Chỉ mở lại phiếu chấm khi đề tài đang chờ bảo vệ trong hội đồng đang chấm và chưa khóa điểm.'))
            if not rec.sudo().phieu_cham_diem_ids.filtered(lambda p: p.trang_thai == 'da_cham'):
                raise UserError(_('Chưa có phiếu đã xác nhận để mở lại.'))
        self.sudo().mapped('phieu_cham_diem_ids')._reopen_for_consensus()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Đã mở lại phiếu chấm'),
                'message': _('Các thành viên Hội đồng có thể cập nhật điểm theo kết quả họp thống nhất và xác nhận lại.'),
                'type': 'warning',
            },
        }

    @api.depends(
        'trang_thai', 'diem_gvhd', 'diem_gvhd_da_nhap', 'canh_bao_chenh_lech_diem', 'diem_phan_bien', 'pb_da_cham',
        'phieu_cham_diem_ids.trang_thai', 'phieu_cham_diem_ids.diem_cham',
        'phieu_cham_diem_ids.hoi_dong_giang_vien_id', 'hoi_dong_id.thanh_vien_ids',
    )
    def _compute_diem_tong_ket(self):
        for rec in self:
            if rec.diem_lich_su:
                continue
            phieu = rec.phieu_cham_diem_ids.filtered(lambda p: p.trang_thai == 'da_cham')
            members = rec.hoi_dong_id.thanh_vien_ids
            graded = phieu.mapped('hoi_dong_giang_vien_id')
            complete = (
                rec.trang_thai in ('da_bao_ve', 'da_luu_chieu')
                and rec.diem_gvhd_da_nhap
                and bool(members)
                and not (members - graded)
                and not rec.canh_bao_chenh_lech_diem
            )
            if complete and rec.pb_da_cham:
                mean = sum(phieu.mapped('diem_cham')) / len(phieu)
                total = float_round((rec.diem_gvhd + rec.diem_phan_bien + mean) / 3,
                                    precision_digits=1, rounding_method='HALF-UP')
                rec.diem_tong_ket = total
                if total >= 9.0:
                    rec.xep_loai = 'xuat_sac'
                elif total >= 8.0:
                    rec.xep_loai = 'gioi'
                elif total >= 6.5:
                    rec.xep_loai = 'kha'
                elif total >= 5.0:
                    rec.xep_loai = 'trung_binh'
                else:
                    rec.xep_loai = 'khong_dat'
            else:
                rec.diem_tong_ket = 0.0
                rec.xep_loai = 'chua_du_diem'


class HinhAnhDeTai(models.Model):
    _inherit = 'quanly.ui.permissions'
    _name = 'quanly.hinhanhdetai'
    _table = 'hinhanhdetai'
    _description = 'Hình ảnh demo / Showcase sản phẩm đề tài'
    _rec_name = 'ten_hinh'

    de_tai_id = fields.Many2one('quanly.detai', string='Đề tài', required=True, ondelete='cascade')
    ten_hinh = fields.Char(string='Tiêu đề hình ảnh', required=True)
    hinh_anh = fields.Image(string='File hình ảnh', max_width=1920, max_height=1080)
    url = fields.Char(string='URL đường dẫn ảnh')
    mo_ta = fields.Text(string='Mô tả ảnh')

    @api.constrains('hinh_anh', 'url')
    def _check_image_source(self):
        for rec in self.with_context(bin_size=True):
            if not rec.hinh_anh and (not rec.url or rec.url == rec._image_content_url()):
                raise ValidationError(_('Cần tải lên hình ảnh hoặc nhập URL hình ảnh.'))

    def _image_content_url(self):
        self.ensure_one()
        return f'/web/content?model=quanly.hinhanhdetai&id={self.id}&field=hinh_anh'

    def _sync_image_url(self):
        for rec in self.with_context(bin_size=True):
            if rec.hinh_anh and (not rec.url or rec.url.startswith('/web/content?model=quanly.hinhanhdetai&')) and rec.url != rec._image_content_url():
                super(HinhAnhDeTai, rec).write({'url': rec._image_content_url()})

    def _check_editable(self):
        self.mapped('de_tai_id.dot_do_an_id')._check_open()
        if any(rec.de_tai_id.trang_thai == 'da_luu_chieu' for rec in self):
            raise UserError(_('Sản phẩm đã lưu chiểu, không thể thay đổi hình ảnh.'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('hinh_anh') and not vals.get('url'):
                raise ValidationError(_('Cần tải lên hình ảnh hoặc nhập URL hình ảnh.'))
            topic = self.env['quanly.detai'].browse(vals.get('de_tai_id'))
            topic.dot_do_an_id._check_open()
            if topic.trang_thai == 'da_luu_chieu':
                raise UserError(_('Không thể thêm ảnh vào đề tài đã lưu chiểu.'))
        records = super().create(vals_list)
        records._sync_image_url()
        return records

    def write(self, vals):
        self._check_editable()
        if 'de_tai_id' in vals:
            raise UserError(_('Ảnh đã nộp không được chuyển sang đề tài khác.'))
        result = super().write(vals)
        self._sync_image_url()
        return result

    def unlink(self):
        self._check_editable()
        return super().unlink()

