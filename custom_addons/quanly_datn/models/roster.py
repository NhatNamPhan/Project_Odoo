"""Stateless roster operations on existing ERD models. No wizard models/tables."""
import hmac
from collections import Counter
from psycopg2 import IntegrityError
from odoo import _, api, models
from odoo.exceptions import AccessError, UserError
from ..services.student_import import StudentRoster


class DotDoAnRoster(models.Model):
    _inherit = 'quanly.dotdoan'

    def _check_roster_management(self):
        self.ensure_one()
        self.check_access('write')
        if not self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem'):
            raise AccessError(_('Chỉ Ban Chủ nhiệm Khoa được quản lý danh sách sinh viên.'))
        if self.trang_thai not in ('chuan_bi', 'dang_dang_ky'):
            raise UserError(_('Chỉ thêm sinh viên khi đợt đang chuẩn bị hoặc đang chọn đề tài.'))

    def _lock_roster(self):
        self._check_roster_management()
        self.env.cr.execute('UPDATE dotdoan SET write_date=write_date WHERE id=%s', [self.id])
        self.invalidate_recordset()
        self._check_roster_management()

    @api.model
    def _selection_ids(self, values):
        if (not isinstance(values, list) or not 1 <= len(values) <= 500
                or any(type(value) is not int or value <= 0 for value in values)):
            raise UserError(_('Hãy chọn từ 1 đến 500 bản ghi hợp lệ.'))
        return sorted(set(values))

    def _available_student_domain(self):
        self.ensure_one()
        return [('id', 'not in', self.dang_ky_ids.sinh_vien_id.ids),
                ('trang_thai', '=', 'dang_hoc'), ('user_id.active', '=', True),
                ('user_id.datn_role', '=', 'sinh_vien')]

    def add_students(self, student_ids):
        self._check_roster_management()
        ids = self._selection_ids(student_ids)
        self._lock_roster()
        students = self.env['quanly.sinhvien'].browse(ids).exists()
        if len(students) != len(ids):
            raise UserError(_('Có sinh viên đã bị xóa. Hãy mở lại danh sách để chọn.'))
        students.check_access('read')
        if any(s.trang_thai != 'dang_hoc' or not s.user_id.active
               or s.user_id.datn_role != 'sinh_vien' for s in students):
            raise UserError(_('Chỉ thêm sinh viên đang học và có tài khoản Sinh viên hoạt động.'))
        available = students - self.dang_ky_ids.sinh_vien_id
        self.env['quanly.dangky'].create([
            {'dot_do_an_id': self.id, 'sinh_vien_id': s.id} for s in available])
        return {'added': len(available), 'skipped': len(students) - len(available),
                'message': _('Đã thêm %s sinh viên; bỏ qua %s sinh viên đã có trong đợt.',
                             len(available), len(students) - len(available))}

    def preview_students(self, file_excel, filename, sheet_name=''):
        self._check_roster_management()
        sheet, rows, digest, metadata = StudentRoster(
            self.env, self, file_excel, filename, sheet_name).plan()
        counts = Counter(row['ket_qua'] for row in rows)
        return {'sheet': sheet, 'rows': rows, 'digest': digest, 'metadata': metadata,
                'counts': {key: counts[key] for key in ('moi', 'co_san', 'bo_qua', 'loi')},
                'message': _('Đã đọc sheet %s. Kiểm tra danh sách trước khi xác nhận import.', sheet)}

    def import_students(self, file_excel, filename, sheet_name, digest, initial_password):
        self._check_roster_management()
        if not isinstance(initial_password, str) or not 8 <= len(initial_password.strip()) <= 1024:
            raise UserError(_('Mật khẩu ban đầu phải có từ 8 đến 1024 ký tự.'))
        self.env.cr.execute("SELECT pg_advisory_xact_lock(hashtext('quanly_datn.import_students'))")
        self._lock_roster()
        _sheet, rows, current_digest, metadata = StudentRoster(
            self.env, self, file_excel, filename, sheet_name).plan()
        errors = sum(row['ket_qua'] == 'loi' for row in rows)
        if errors:
            raise UserError(_('Danh sách còn %s dòng lỗi. Chưa có tài khoản/sinh viên nào được tạo.', errors))
        if (not isinstance(digest, str) or len(digest) != 64
                or any(c not in '0123456789abcdef' for c in digest)
                or not hmac.compare_digest(current_digest, digest)):
            raise UserError(_('Dữ liệu đã thay đổi từ lúc xem trước. Hãy bấm Kiểm tra lại trước khi import.'))
        try:
            with self.env.cr.savepoint():
                created = 0
                enrollments = []
                for row in rows:
                    if row['ket_qua'] == 'bo_qua':
                        continue
                    student_id = row['sinh_vien_id']
                    if not student_id:
                        student = self.env['quanly.sinhvien']._create_from_roster({
                            'ma_sv': row['ma_sv'], 'ngay_sinh': row['ngay_sinh'], 'ho_ten': row['ho_ten'], 'email': row['email'],
                            'lop_sinh_hoat_id': row['lop_sinh_hoat_id'], 'sdt': row['sdt'],
                        }, initial_password)
                        student_id = student.id
                        created += 1
                    elif not self.env['quanly.sinhvien'].browse(student_id).ngay_sinh:
                        self.env['quanly.sinhvien'].browse(student_id).write({'ngay_sinh': row['ngay_sinh']})
                    enrollments.append({'dot_do_an_id': self.id, 'sinh_vien_id': student_id})
                self.env['quanly.dangky'].create(enrollments)
        except IntegrityError as error:
            raise UserError(_('Có dữ liệu trùng vừa được tạo ở phiên khác. Toàn bộ lần import đã hoàn tác; hãy kiểm tra lại.')) from error
        skipped = sum(row['ket_qua'] == 'bo_qua' for row in rows)
        return {'created': created, 'added': len(enrollments), 'skipped': skipped,
                'message': _('Đã tạo %s tài khoản mới, thêm %s sinh viên vào đợt và bỏ qua %s sinh viên đã có. Tài khoản mới đăng nhập bằng MSSV và mật khẩu đã chọn; tài khoản cũ giữ nguyên mật khẩu.',
                             created, len(enrollments), skipped)}
