import base64
from collections import Counter
import hashlib
import json
import re
import unicodedata

from psycopg2 import IntegrityError
from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import email_normalize
from .excel_roster import read_roster


def normalized(value):
    return ' '.join(unicodedata.normalize('NFC', str(value or '')).split()).casefold()


class ImportSinhVien(models.TransientModel):
    _name = 'quanly.import.sinhvien'
    _description = 'Import danh sách học phần từ Excel'

    dot_do_an_id = fields.Many2one('quanly.dotdoan', string='Đợt đồ án', required=True, readonly=True)
    file_excel = fields.Binary(string='File Excel', required=True, attachment=False)
    ten_file = fields.Char(string='Tên file')
    ten_sheet = fields.Char(string='Tên sheet', help='Để trống để tự tìm sheet có đủ bốn cột MSSV, Họ tên, Email, Lớp sinh hoạt.')
    mat_khau_ban_dau = fields.Char(string='Mật khẩu cho tài khoản mới', required=True,
        default=lambda self: self.env['ir.config_parameter'].sudo().get_param('quanly_datn.student_initial_password') or '123456',
        help='Chỉ dùng cho tài khoản mới. Tài khoản đã có giữ nguyên mật khẩu hiện tại.')
    trang_thai = fields.Selection([('file', 'Chọn file'), ('preview', 'Kiểm tra dữ liệu'), ('done', 'Đã import')], default='file', readonly=True, required=True)
    dong_ids = fields.One2many('quanly.import.sinhvien.dong', 'wizard_id', string='Danh sách kiểm tra', readonly=True)
    dau_kiem_tra = fields.Char(readonly=True)
    so_dong = fields.Integer(compute='_compute_counts', string='Tổng số dòng')
    so_moi = fields.Integer(compute='_compute_counts', string='Tạo tài khoản mới')
    so_co_san = fields.Integer(compute='_compute_counts', string='Dùng tài khoản đã có')
    so_bo_qua = fields.Integer(compute='_compute_counts', string='Đã có trong đợt')
    so_loi = fields.Integer(compute='_compute_counts', string='Dòng cần sửa')
    ket_qua = fields.Text(string='Kết quả', readonly=True)

    @api.model
    def default_get(self, fields_list):
        self.check_access('create')
        if not self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem'):
            raise AccessError(_('Chỉ Ban Chủ nhiệm Khoa được mở chức năng import.'))
        return super().default_get(fields_list)

    @api.depends('dong_ids.ket_qua')
    def _compute_counts(self):
        for wizard in self:
            counts = Counter(wizard.dong_ids.mapped('ket_qua'))
            wizard.so_dong = len(wizard.dong_ids)
            wizard.so_moi, wizard.so_co_san = counts['moi'], counts['co_san']
            wizard.so_bo_qua, wizard.so_loi = counts['bo_qua'], counts['loi']

    def _check_manager_batch(self):
        self.ensure_one()
        self.check_access('read')
        if not self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem'):
            raise AccessError(_('Chỉ Ban Chủ nhiệm Khoa được import danh sách sinh viên.'))
        batch = self.dot_do_an_id
        batch.check_access('write')
        if batch.trang_thai not in ('chuan_bi', 'dang_dang_ky'):
            raise UserError(_('Chỉ import sinh viên khi đợt đang chuẩn bị hoặc đang chọn đề tài.'))

    def write(self, vals):
        if set(vals) & {'trang_thai', 'dong_ids', 'dau_kiem_tra', 'ket_qua'}:
            raise AccessError(_('Kết quả kiểm tra/import do hệ thống quản lý.'))
        values = dict(vals)
        if set(values) & {'dot_do_an_id', 'file_excel', 'ten_file', 'ten_sheet', 'mat_khau_ban_dau'}:
            values.update(trang_thai='file', dau_kiem_tra=False, dong_ids=[(5, 0, 0)], ket_qua=False)
        return super().write(values)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('trang_thai', 'file') != 'file' or vals.get('dong_ids') or vals.get('dau_kiem_tra') or vals.get('ket_qua'):
                raise AccessError(_('Hãy tạo yêu cầu import từ file, không nhập trước kết quả kiểm tra.'))
        return super().create(vals_list)

    def _plan(self):
        try:
            raw = base64.b64decode(self.with_context(bin_size=False).file_excel or b'', validate=True)
        except (ValueError, TypeError) as error:
            raise UserError(_('File tải lên không hợp lệ.')) from error
        sheet, rows = read_roster(raw, self.ten_file, self.ten_sheet)
        classes = {}
        for classroom in self.env['quanly.lopsinhhoat'].search([]):
            for key in {normalized(classroom.ma_lop), normalized(classroom.ten_lop)}:
                classes.setdefault(key, set()).add(classroom.id)
        students = {}
        for student in self.env['quanly.sinhvien'].search([]):
            students.setdefault(normalized(student.ma_sv), []).append(student)
        users = self.env['res.users'].sudo().with_context(active_test=False).search([])
        login_users, email_users = {}, {}
        for user in users:
            login_users.setdefault(normalized(user.login), set()).add(user.id)
            if user.email:
                email_users.setdefault(normalized(user.email), set()).add(user.id)
        enrollments = {row.sinh_vien_id.id: row for row in self.dot_do_an_id.dang_ky_ids}
        code_counts = Counter(normalized(row.get('code')) for row in rows if row.get('code'))
        email_counts = Counter(normalized(row.get('email')) for row in rows if row.get('email'))
        plan = []
        for row in rows:
            code, name, email, classroom = (row.get(key, '') for key in ('code', 'name', 'email', 'class'))
            errors = [row['error']] if row['error'] else []
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}', code):
                errors.append(_('MSSV bị thiếu hoặc không hợp lệ.'))
            if len(name) < 2 or not any(c.isalpha() for c in name):
                errors.append(_('Thiếu họ tên hợp lệ.'))
            clean_email = email_normalize(email) if email and not any(c in email for c in '<>,;') else False
            if not clean_email:
                errors.append(_('Email bị thiếu hoặc không hợp lệ.'))
            candidates = classes.get(normalized(classroom), set())
            class_id = next(iter(candidates)) if len(candidates) == 1 else False
            if not class_id:
                errors.append(_('Không tìm thấy duy nhất lớp sinh hoạt "%s". Hãy dùng mã/tên lớp đã có trong danh mục.', classroom))
            if code_counts[normalized(code)] > 1:
                errors.append(_('MSSV bị lặp trong file.'))
            if email and email_counts[normalized(email)] > 1:
                errors.append(_('Email bị lặp trong file.'))
            matches = students.get(normalized(code), [])
            student = matches[0] if len(matches) == 1 else False
            status = 'co_san' if student else 'moi'
            if len(matches) > 1:
                errors.append(_('Có nhiều hồ sơ trùng MSSV, cần kiểm tra danh mục.'))
            if student:
                if normalized(student.ho_ten) != normalized(name) or normalized(student.email) != normalized(email) or student.lop_sinh_hoat_id.id != class_id:
                    errors.append(_('Họ tên, email hoặc lớp khác hồ sơ hiện tại; kiểm tra lại trước khi dùng tài khoản này.'))
                if student.trang_thai != 'dang_hoc' or not student.user_id.active or student.user_id.datn_role != 'sinh_vien':
                    errors.append(_('Hồ sơ phải đang học và tài khoản Sinh viên còn hoạt động.'))
                enrollment = enrollments.get(student.id)
                if enrollment:
                    if enrollment.trang_thai == 'da_duyet':
                        status = 'bo_qua'
                    else:
                        errors.append(_('Sinh viên đã có hồ sơ chờ duyệt/từ chối trong đợt; hãy xử lý hồ sơ đó trước.'))
            else:
                if login_users.get(normalized(code)):
                    errors.append(_('MSSV đã được dùng làm tài khoản khác, không tự liên kết.'))
                if email_users.get(normalized(email)) or login_users.get(normalized(email)):
                    errors.append(_('Email đã được tài khoản khác sử dụng.'))
            plan.append({'dong_excel': row['row'], 'ma_sv': student.ma_sv if student else code,
                'ho_ten': name, 'email': clean_email or email, 'lop_excel': classroom,
                'lop_sinh_hoat_id': class_id, 'sdt': row.get('phone', ''),
                'sinh_vien_id': student.id if student else False,
                'ket_qua': 'loi' if errors else status, 'ghi_chu': ' '.join(errors)})
        digest = hashlib.sha256(json.dumps(plan, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        return sheet, plan, digest

    def _open(self):
        return {'type': 'ir.actions.act_window', 'name': _('Import sinh viên từ Excel'), 'res_model': self._name, 'res_id': self.id,
                'views': [(self.env.ref('quanly_datn.view_import_sinh_vien_form').id, 'form')], 'target': 'new'}

    def action_kiem_tra(self):
        self._check_manager_batch()
        if len(self.mat_khau_ban_dau or '') < 6:
            raise UserError(_('Mật khẩu cho tài khoản mới phải có ít nhất 6 ký tự.'))
        sheet, plan, digest = self._plan()
        super().write({'trang_thai': 'preview', 'dau_kiem_tra': digest,
            'dong_ids': [(5, 0, 0)] + [(0, 0, row) for row in plan],
            'ket_qua': _('Đã đọc sheet %s. Kiểm tra danh sách trước khi xác nhận import.', sheet)})
        return self._open()

    def action_import(self):
        self.ensure_one()
        self.check_access('write')
        # Serialize imports so concurrent files cannot create the same MSSV twice.
        self.env.cr.execute("SELECT pg_advisory_xact_lock(hashtext('quanly_datn.import_students'))")
        self.env.cr.execute('SELECT id FROM quanly_import_sinhvien WHERE id=%s FOR UPDATE', [self.id])
        self.invalidate_recordset()
        if self.trang_thai == 'done':
            return self._open()
        self._check_manager_batch()
        self.env.cr.execute('UPDATE quanly_dotdoan SET write_date=write_date WHERE id=%s', [self.dot_do_an_id.id])
        self.dot_do_an_id.invalidate_recordset()
        self._check_manager_batch()
        if self.trang_thai != 'preview':
            raise UserError(_('Hãy bấm Kiểm tra dữ liệu trước khi import.'))
        sheet, plan, digest = self._plan()
        errors = [row for row in plan if row['ket_qua'] == 'loi']
        if errors:
            raise UserError(_('Danh sách còn %s dòng lỗi. Sửa file và kiểm tra lại; chưa có sinh viên/tài khoản nào được tạo.', len(errors)))
        if digest != self.dau_kiem_tra:
            raise UserError(_('Dữ liệu đã thay đổi từ lúc xem trước. Bấm Kiểm tra lại để cập nhật danh sách rồi import.'))
        if len(self.mat_khau_ban_dau or '') < 6:
            raise UserError(_('Mật khẩu cho tài khoản mới phải có ít nhất 6 ký tự.'))
        try:
            with self.env.cr.savepoint():
                created = 0
                enroll_values = []
                for row in plan:
                    if row['ket_qua'] == 'bo_qua':
                        continue
                    student_id = row['sinh_vien_id']
                    if not student_id:
                        student = self.env['quanly.sinhvien']._create_from_roster({
                            'ma_sv': row['ma_sv'], 'ho_ten': row['ho_ten'], 'email': row['email'],
                            'lop_sinh_hoat_id': row['lop_sinh_hoat_id'], 'sdt': row['sdt'],
                        }, self.mat_khau_ban_dau)
                        student_id = student.id
                        created += 1
                    enroll_values.append({'dot_do_an_id': self.dot_do_an_id.id, 'sinh_vien_id': student_id})
                self.env['quanly.dangky'].create(enroll_values)
                summary = _('Đã tạo %s hồ sơ/tài khoản mới; thêm %s sinh viên vào đợt; bỏ qua %s sinh viên đã có. Tài khoản mới đăng nhập bằng MSSV và mật khẩu đã chọn. Tài khoản cũ giữ nguyên mật khẩu.',
                    created, len(enroll_values), sum(row['ket_qua'] == 'bo_qua' for row in plan))
                super().write({'trang_thai': 'done', 'ket_qua': summary})
        except IntegrityError as error:
            raise UserError(_('Có dữ liệu trùng vừa được tạo từ phiên khác. Toàn bộ lần import này đã được hoàn tác; hãy kiểm tra lại danh sách.')) from error
        return self._open()

    def action_xem_dot(self):
        self.ensure_one()
        self.check_access('read')
        self.dot_do_an_id.check_access('read')
        return {'type': 'ir.actions.act_window', 'res_model': 'quanly.dotdoan', 'res_id': self.dot_do_an_id.id,
                'views': [(self.env.ref('quanly_datn.view_dotdoan_form').id, 'form')], 'target': 'current'}


class ImportSinhVienDong(models.TransientModel):
    _name = 'quanly.import.sinhvien.dong'
    _description = 'Dòng kiểm tra danh sách sinh viên Excel'
    _order = 'dong_excel, id'

    wizard_id = fields.Many2one('quanly.import.sinhvien', required=True, ondelete='cascade')
    dong_excel = fields.Integer(string='Dòng Excel')
    ma_sv = fields.Char(string='MSSV')
    ho_ten = fields.Char(string='Họ tên')
    email = fields.Char(string='Email')
    lop_excel = fields.Char(string='Lớp trong file')
    lop_sinh_hoat_id = fields.Many2one('quanly.lopsinhhoat', string='Lớp sinh hoạt')
    sinh_vien_id = fields.Many2one('quanly.sinhvien', string='Hồ sơ hiện có')
    sdt = fields.Char(string='Số điện thoại')
    ket_qua = fields.Selection([('moi', 'Tạo hồ sơ và tài khoản'), ('co_san', 'Dùng tài khoản hiện có'),
        ('bo_qua', 'Đã có trong đợt'), ('loi', 'Cần sửa')], string='Xử lý')
    ghi_chu = fields.Text(string='Chi tiết lỗi')
