"""Stateless roster operations on existing ERD models. No wizard models/tables."""
import hmac
from collections import Counter
from psycopg2 import IntegrityError
from odoo import _, api, fields, models
from .dot_do_an import COURSES, PROGRAMS
from odoo.exceptions import AccessError, UserError
from ..services.student_import import StudentRoster


class DotDoAnRoster(models.Model):
    _inherit = 'quanly.dotdoan'

    quota_average = fields.Float('Bình quân', compute='_compute_quota', digits=(8, 2))
    ideal_min = fields.Integer('Đề xuất tối thiểu', compute='_compute_quota')
    ideal_max = fields.Integer('Đề xuất tối đa', compute='_compute_quota')
    shortage = fields.Integer('Thiếu đề tài', compute='_compute_quota')
    quota_summary = fields.Json(compute='_compute_quota')
    roster_rows = fields.Json(compute='_compute_rows', groups='quanly_datn.group_datn_truong_bo_mon')

    @api.depends('quota_delta', 'guide_ids', 'guide_ids.con_lai', 'guide_ids.proposed', 'guide_ids.quota_min',
                 'guide_ids.giang_vien_id.user_id.active', 'dang_ky_ids.trang_thai', 'dang_ky_ids.ma_hoc_phan',
                 'dang_ky_ids.trang_thai_giao_de_tai', 'ngan_hang_de_tai_ids.trang_thai')
    def _compute_quota(self):
        for batch in self.sudo():
            rows = batch.dang_ky_ids.filtered(lambda r: r.trang_thai == 'da_duyet')
            slots = batch.guide_ids.filtered(lambda g: g.giang_vien_id.user_id.active)
            n, g = len(rows), len(slots)
            batch.quota_average = n / g if g else 0
            batch.ideal_min = max(0, n // g - batch.quota_delta) if g else 0
            batch.ideal_max = n // g + batch.quota_delta if g else 0
            demand = Counter(r.sinh_vien_id.chuyen_nganh_id.id for r in rows
                             if r.trang_thai_giao_de_tai not in ('da_giao', 'cho_duyet_de_xuat'))
            free = Counter(p.giang_vien_de_xuat_id.id for p in batch.ngan_hang_de_tai_ids
                           if p.loai_de_tai == 'gv_de_xuat' and p.trang_thai == 'da_duyet')
            supply = Counter()
            for slot in slots:
                teacher = slot.giang_vien_id
                supply[teacher.chuyen_nganh_id.id] += min(slot.con_lai, free[teacher.id])
            unmet = sum(max(0, qty - supply[m]) for m, qty in demand.items() if m)
            batch.shortage = max(unmet, sum(demand.values()) - sum(supply.values()))
            batch.quota_summary = {
                'total': n, 'guides': g, 'average': batch.quota_average, 'min': batch.ideal_min,
                'max': batch.ideal_max, 'short': batch.shortage,
                'below': len(slots.filtered(lambda s: s.proposed < s.quota_min)),
                'stale': any(s.quota_min != batch.ideal_min or s.han_muc != batch.ideal_max for s in slots),
                'bachelor': len(rows.filtered(lambda r: r.ma_hoc_phan == '5505141')),
            }

    @api.depends('trang_thai', 'dang_ky_ids.ma_hoc_phan', 'dang_ky_ids.trang_thai_giao_de_tai',
                 'dang_ky_ids.gvhd_id', 'dang_ky_ids.de_tai_chon_id', 'dang_ky_ids.sinh_vien_id',
                 'dang_ky_ids.de_tai_ids.trang_thai', 'dang_ky_ids.de_tai_ids.ten_de_tai',
                 'dang_ky_ids.de_tai_ids.giang_vien_huong_dan_id', 'dang_ky_ids.de_tai_ids.hoi_dong_id.trang_thai',
                 'dang_ky_ids.de_tai_ids.da_khoa_diem', 'dang_ky_ids.de_tai_ids.diem_gvhd_da_nhap',
                 'dang_ky_ids.de_tai_ids.diem_gvhd', 'dang_ky_ids.de_tai_ids.diem_hoi_dong_tb',
                 'dang_ky_ids.de_tai_ids.gvpb_id', 'dang_ky_ids.de_tai_ids.diem_phan_bien',
                 'dang_ky_ids.de_tai_ids.pb_da_cham','dang_ky_ids.de_tai_ids.diem_lich_su',
                 'dang_ky_ids.de_tai_ids.diem_tong_ket', 'dang_ky_ids.de_tai_ids.xep_loai')
    def _compute_rows(self):
        states = dict(self.env['quanly.dangky']._fields['trang_thai_giao_de_tai'].selection)
        topics = self.env['quanly.detai']
        ranks = dict(topics._fields['xep_loai'].selection)
        outcomes = dict(topics._fields['trang_thai'].selection)
        for batch in self:
            rows = []
            for r in batch.dang_ky_ids.sorted(lambda r: r.sinh_vien_id.ma_sv):
                row = {
                    'id': r.id, 'code': r.sinh_vien_id.ma_sv, 'name': r.sinh_vien_id.ho_ten,
                    'group': r.sinh_vien_id.lop_sinh_hoat_id.ma_lop, 'course': r.ma_hoc_phan,
                    'degree': PROGRAMS[r.ma_hoc_phan][0], 'status': states[r.trang_thai_giao_de_tai],
                    'topic': r.de_tai_chon_id.ten_de_tai, 'guide': r.gvhd_id.ho_ten,
                }
                rows.append(row)
                if batch.trang_thai != 'ket_thuc':
                    continue
                # A repeat student has a separate registration and topic for each batch.
                topic = r.de_tai_ids
                row['status'] = _('Chưa có điểm công bố')
                if not topic:
                    continue
                row.update(topic=topic.ten_de_tai, guide=topic.giang_vien_huong_dan_id.ho_ten)
                if topic.trang_thai in ('vang', 'khong_duoc_bao_ve'):
                    row['status'] = outcomes[topic.trang_thai]
                    continue
                if not topic.da_khoa_diem or topic.hoi_dong_id.trang_thai != 'hoan_thanh':
                    continue
                row['grade'] = {
                    'council': topic.hoi_dong_id.ma_hoi_dong,
                    'supervisor': topic.diem_gvhd if topic.diem_gvhd_da_nhap else None,
                    'mean': topic.diem_hoi_dong_tb,
                    'reviewer': topic.gvpb_id.ho_ten,
                    'review': topic.diem_phan_bien if topic.pb_da_cham else None,
                    'legacy': bool(topic.diem_lich_su),
                    'report': topic.diem_quyen if topic.diem_lich_su and topic.quyen_da_duyet else None,
                    'total': topic.diem_tong_ket, 'rank': ranks.get(topic.xep_loai, ''),
                    'failed': topic.xep_loai == 'khong_dat',
                }
            batch.roster_rows = rows

    def action_refresh_quota(self):
        self._check_roster_management()
        return {'type': 'ir.actions.client', 'tag': 'reload'}

    def action_apply_quota(self):
        self._lock_roster()
        if not self.quota_summary['total'] or not self.quota_summary['guides'] or not self.ideal_max:
            raise UserError(_('Cần sinh viên, GVHD và hạn mức tối đa lớn hơn 0.'))
        self.guide_ids.write({'quota_min': self.ideal_min, 'han_muc': self.ideal_max})
        self.env['quanly.thongbao']._notify_users(self.guide_ids.giang_vien_id.user_id, self.ten_dot,
            _('Hãy đề xuất từ %s đến %s đề tài. Hạn mức hướng dẫn là %s sinh viên.',
              self.ideal_min, self.ideal_max, self.ideal_max))
        return self.action_refresh_quota()

    def action_remind_guides(self):
        self._check_roster_management()
        slots = self.guide_ids.filtered(lambda s: s.proposed < s.quota_min)
        if not slots:
            raise UserError(_('Không có giảng viên nào dưới mức đã giao.'))
        for slot in slots:
            self.env['quanly.thongbao']._notify_users(slot.giang_vien_id.user_id, self.ten_dot,
                _('Vui lòng bổ sung ít nhất %s đề tài.', slot.quota_min - slot.proposed))
        return {'type': 'ir.actions.client', 'tag': 'display_notification',
                'params': {'message': _('Đã nhắc %s GVHD.', len(slots)), 'type': 'success'}}

    def _check_roster_management(self):
        self.ensure_one()
        self.check_access('write')
        if not self.env.user.has_group('quanly_datn.group_datn_truong_bo_mon'):
            raise AccessError(_('Chỉ Trưởng bộ môn được quản lý danh sách sinh viên.'))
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

    def _available_guide_domain(self):
        return [('user_id.active', '=', True), ('id', 'not in', self.guide_ids.giang_vien_id.ids)]

    def action_pick_guides(self):
        self._check_roster_management()
        return {
            'type': 'ir.actions.client', 'tag': 'quanly_datn.pick_records',
            'params': {'parent_model': self._name, 'parent_id': self.id,
                       'res_model': 'quanly.giangvien', 'method': 'add_guides',
                       'title': _('Chọn giảng viên hướng dẫn · %s', self.ten_dot),
                       'domain': self._available_guide_domain(),
                       'list_view_ref': 'quanly_datn.view_guide_picker'},
        }

    def add_guides(self, teacher_ids):
        self._lock_roster()
        ids = self._selection_ids(teacher_ids)
        teachers = self.env['quanly.giangvien'].browse(ids).exists()
        teachers.check_access('read')
        if len(teachers) != len(ids) or any(not t.user_id.active for t in teachers):
            raise UserError(_('Có giảng viên không còn hoạt động. Hãy chọn lại danh sách.'))
        available = teachers - self.guide_ids.giang_vien_id
        if available:
            self.env['quanly.giangviendotdoan'].create([
                {'dot_do_an_id': self.id, 'giang_vien_id': t.id,
                 'han_muc': t.han_muc_huong_dan or 5} for t in available
            ])
        return {'added': len(available), 'skipped': len(teachers) - len(available),
                'message': _('Đã thêm %s giảng viên hướng dẫn vào đợt.', len(available))}

    def _available_student_domain(self):
        self.ensure_one()
        return [('id', 'not in', self.dang_ky_ids.sinh_vien_id.ids),
                ('trang_thai', '=', 'dang_hoc'), ('user_id.active', '=', True),
                ('user_id.datn_role', '=', 'sinh_vien')]

    def add_students(self, student_ids, course=''):
        if course not in COURSES:
            raise UserError(_('Cần chọn học phần.'))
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
        if self.dang_ky_ids.filtered(lambda r: r.sinh_vien_id in students and r.ma_hoc_phan != course):
            raise UserError(_('Có sinh viên đã đăng ký học phần khác trong đợt.'))
        available = students - self.dang_ky_ids.sinh_vien_id
        self.env['quanly.dangky'].create([
            {'dot_do_an_id': self.id, 'sinh_vien_id': s.id, 'ma_hoc_phan': course} for s in available])
        return {'added': len(available), 'skipped': len(students) - len(available),
                'message': _('Đã thêm %s sinh viên; bỏ qua %s sinh viên đã có trong đợt.',
                             len(available), len(students) - len(available))}

    def preview_students(self, file_excel, filename, sheet_name='', course=''):
        self._check_roster_management()
        sheet, rows, digest, metadata = StudentRoster(
            self.env, self, file_excel, filename, sheet_name, course).plan()
        counts = Counter(row['ket_qua'] for row in rows)
        return {'sheet': sheet, 'rows': rows, 'digest': digest, 'metadata': metadata,
                'counts': {key: counts[key] for key in ('moi', 'co_san', 'bo_qua', 'loi')},
                'message': _('Đã đọc sheet %s. Kiểm tra danh sách trước khi xác nhận import.', sheet)}

    def import_students(self, file_excel, filename, sheet_name, digest, initial_password, course=''):
        self._check_roster_management()
        if not isinstance(initial_password, str) or len(initial_password) > 1024:
            raise UserError(_('Mật khẩu không được vượt quá 1024 ký tự.'))
        self.env.cr.execute("SELECT pg_advisory_xact_lock(hashtext('quanly_datn.import_students'))")
        self._lock_roster()
        _sheet, rows, current_digest, metadata = StudentRoster(
            self.env, self, file_excel, filename, sheet_name, course).plan()
        if not initial_password.strip() and any(row['ket_qua'] == 'moi' for row in rows):
            raise UserError(_('Vui lòng nhập mật khẩu cho tài khoản mới.'))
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
                        student = self.env['quanly.sinhvien'].sudo()._create_from_roster({
                            'ma_sv': row['ma_sv'], 'ngay_sinh': row['ngay_sinh'], 'ho_ten': row['ho_ten'], 'email': row['email'],
                            'lop_sinh_hoat_id': row['lop_sinh_hoat_id'], 'sdt': row['sdt'],
                        }, initial_password)
                        student_id = student.id
                        created += 1
                    elif not self.env['quanly.sinhvien'].browse(student_id).ngay_sinh:
                        self.env['quanly.sinhvien'].browse(student_id).sudo().write({'ngay_sinh': row['ngay_sinh']})
                    enrollments.append({'dot_do_an_id': self.id, 'sinh_vien_id': student_id, 'ma_hoc_phan': row['ma_hoc_phan']})
                self.env['quanly.dangky'].create(enrollments)
        except IntegrityError as error:
            raise UserError(_('Có dữ liệu trùng vừa được tạo ở phiên khác. Toàn bộ lần import đã hoàn tác; hãy kiểm tra lại.')) from error
        skipped = sum(row['ket_qua'] == 'bo_qua' for row in rows)
        return {'created': created, 'added': len(enrollments), 'skipped': skipped,
                'message': _('Đã tạo %s tài khoản mới, thêm %s sinh viên vào đợt và bỏ qua %s dòng trùng. Tài khoản mới đăng nhập bằng MSSV và mật khẩu đã chọn; tài khoản cũ giữ nguyên mật khẩu.',
                             created, len(enrollments), skipped)}
