"""Excel validation in request memory. No ORM model or temporary table."""
import base64
from collections import defaultdict
import hashlib
import json
import re
import unicodedata
from odoo import _, fields
from odoo.exceptions import UserError
from odoo.tools import email_normalize
from .excel_roster import read_roster


def normalized(value):
    return ' '.join(unicodedata.normalize('NFC', str(value or '')).split()).casefold()


class StudentRoster:
    def __init__(self, env, batch, file_excel, filename, sheet_name='', course=''):
        if not isinstance(file_excel, (str, bytes)) or len(file_excel) > 7 * 1024 * 1024:
            raise UserError(_('File Excel không hợp lệ hoặc vượt quá 5 MB.'))
        if not isinstance(filename, str) or len(filename) > 255:
            raise UserError(_('Tên file không hợp lệ.'))
        if not isinstance(sheet_name, str) or len(sheet_name) > 100:
            raise UserError(_('Tên sheet không hợp lệ.'))
        self.course = course
        self.env, self.dot_do_an_id = env, batch
        self.file_excel, self.ten_file, self.ten_sheet = file_excel, filename, sheet_name

    def plan(self):
        try:
            raw = base64.b64decode(self.file_excel or b'', validate=True)
        except (ValueError, TypeError) as error:
            raise UserError(_('File tải lên không hợp lệ.')) from error
        sheet, rows = read_roster(raw, self.ten_file, self.ten_sheet)
        batch = self.dot_do_an_id
        allowed = dict(self.env['quanly.dangky']._fields['ma_hoc_phan'].selection)
        if not isinstance(self.course, str) or (self.course and self.course not in allowed):
            raise UserError(_('Chọn Cử nhân hoặc Kỹ sư cho danh sách chỉ có một hệ.'))
        # An empty template column and an omitted column both need an explicit choice.
        metadata = {'needs_course': not self.course and not any(r.get('course_code') for r in rows)}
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
        seen, choices = {}, defaultdict(set)
        for row in rows:
            choices[normalized(row.get('code'))].add(row.get('course_code') or self.course)
        plan = []
        for row in rows:
            code, name, email, classroom = (row.get(key, '') for key in ('code', 'name', 'email', 'class'))
            errors = [row['error']] if row['error'] else []
            course = row.get('course_code') or self.course
            if not course:
                errors.append(_('Thiếu mã học phần. Điền mã cho dòng này hoặc chọn một hệ cho cả danh sách nếu tất cả học cùng hệ.'))
            elif course not in allowed:
                errors.append(_('Mã học phần phải là 5505141 (Cử nhân) hoặc 5505323 (Kỹ sư).'))
            elif self.course and self.course != course:
                errors.append(_('Mã trong file khác hệ đã chọn. Nếu danh sách gồm cả hai hệ, chọn Đọc mã từ Excel.'))
            if len(choices[normalized(code)]) > 1:
                errors.append(_('Cùng MSSV có nhiều mã học phần trong file.'))
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}', code):
                errors.append(_('MSSV bị thiếu hoặc không hợp lệ.'))
            if len(name) < 2 or not any(c.isalpha() for c in name):
                errors.append(_('Thiếu họ tên hợp lệ.'))
            email = email or (code.lower() + '@sv.ute.udn.vn' if code else '')
            clean_email = email_normalize(email) if email and not any(c in email for c in '<>,;') else False
            if not clean_email:
                errors.append(_('Email bị thiếu hoặc không hợp lệ.'))
            elif clean_email.casefold() != code.casefold() + '@sv.ute.udn.vn':
                errors.append(_('Email phải theo định dạng MSSV@sv.ute.udn.vn.'))
            if not row.get('birth') or fields.Date.to_date(row['birth']) >= fields.Date.today():
                errors.append(_('Ngày sinh phải hợp lệ và trước hôm nay.'))
            if not classroom:
                errors.append(_('Thiếu lớp sinh hoạt.'))
            matches = students.get(normalized(code), [])
            student = matches[0] if len(matches) == 1 else False
            candidates = classes.get(normalized(classroom), set()) if classroom else set()
            class_id = next(iter(candidates)) if len(candidates) == 1 else (student.lop_sinh_hoat_id.id if student and not classroom else False)
            if classroom and len(candidates) != 1:
                errors.append(_('Không tìm thấy duy nhất lớp sinh hoạt "%s". Hãy dùng mã/tên lớp đã có trong danh mục.', classroom))
            status = 'co_san' if student else 'moi'
            if len(matches) > 1:
                errors.append(_('Có nhiều hồ sơ trùng MSSV, cần kiểm tra danh mục.'))
            if student:
                if student.ngay_sinh and fields.Date.to_string(student.ngay_sinh) != row.get('birth'):
                    errors.append(_('Ngày sinh khác hồ sơ hiện tại.'))
                if normalized(student.ho_ten) != normalized(name) or normalized(student.email) != normalized(email) or student.lop_sinh_hoat_id.id != class_id:
                    errors.append(_('Họ tên, email hoặc lớp khác hồ sơ hiện tại; kiểm tra lại trước khi dùng tài khoản này.'))
                if student.trang_thai != 'dang_hoc' or not student.user_id.active or student.user_id.datn_role != 'sinh_vien':
                    errors.append(_('Hồ sơ phải đang học và tài khoản Sinh viên còn hoạt động.'))
                enrollment = enrollments.get(student.id)
                if enrollment:
                    if enrollment.ma_hoc_phan != course:
                        errors.append(_('Đã đăng ký học phần %s trong cùng đợt.', enrollment.ma_hoc_phan))
                    elif enrollment.trang_thai == 'da_duyet':
                        status = 'bo_qua'
                    else:
                        errors.append(_('Sinh viên đã có hồ sơ chờ duyệt/từ chối trong đợt; hãy xử lý hồ sơ đó trước.'))
            else:
                if login_users.get(normalized(code)):
                    errors.append(_('MSSV đã được dùng làm tài khoản khác, không tự liên kết.'))
                if email_users.get(normalized(email)) or login_users.get(normalized(email)):
                    errors.append(_('Email đã được tài khoản khác sử dụng.'))
            key = normalized(code)
            identity = (normalized(name), clean_email and clean_email.casefold(), class_id, row.get('birth'), course)
            note = ''
            if key in seen and not errors:
                if seen[key] != identity:
                    errors.append(_('MSSV trùng nhưng thông tin khác nhau.'))
                else:
                    status = 'bo_qua'
                    note = _('MSSV lặp trong file.')
            if not errors:
                seen[key] = identity
            plan.append({'ma_hoc_phan': course, 'hoc_phan': allowed.get(course, course), 'dong_excel': row['row'], 'ma_sv': student.ma_sv if student else code,
                'ho_ten': name, 'email': clean_email or email, 'lop_excel': classroom,
                'lop_sinh_hoat_id': class_id, 'sdt': row.get('phone', ''),
                'ngay_sinh': row.get('birth') or False,
                'sinh_vien_id': student.id if student else False,
                'ket_qua': 'loi' if errors else status, 'ghi_chu': ' '.join(errors) or note})
        snapshot = {'rows': plan, 'metadata': metadata,
                    'batch_start': fields.Date.to_string(batch.ngay_bat_dau), 'fallback_course': self.course, 'batch_id': batch.id,
                    'batch_year': batch.nien_khoa, 'batch_semester': batch.hoc_ky}
        digest = hashlib.sha256(json.dumps(snapshot, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        return sheet, plan, digest, metadata

