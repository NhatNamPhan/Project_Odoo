"""Typed, bounded readers for school rosters. No formulas are executed."""
from datetime import date, datetime
from io import BytesIO
import math
import re
import unicodedata
from zipfile import ZipFile, BadZipFile

from odoo import _
from odoo.exceptions import UserError

MAX_ROWS = 500
MAX_BYTES = 5 * 1024 * 1024
LABELS = {'code': 'Mã sinh viên', 'name': 'Họ tên', 'email': 'Email',
          'birth': 'Ngày sinh', 'course_code': 'Mã học phần',
          'class': 'Lớp sinh hoạt', 'phone': 'Số điện thoại'}
REQUIRED_FIELDS = ('code', 'name', 'email', 'birth', 'class')
ALIASES = {
    'code': {'mssv', 'msv', 'masv', 'masinhvien', 'masosinhvien', 'studentid'},
    'name': {'hoten', 'hovaten', 'hotensinhvien', 'fullname'},
    'email': {'email', 'emailsinhvien', 'diachiemail', 'emailtruong'},
    'class': {'lopsinhhoat', 'malop', 'tenlop', 'lop', 'class'},
    'phone': {'sdt', 'sodienthoai', 'dienthoai', 'phone'},
    'birth': {'ngaysinh','ngaythangnamsinh','dob','birthdate'},
    'course_code': {'mahocphan', 'mahp', 'coursecode'},
}


def header_key(value):
    value = unicodedata.normalize('NFKD', str(value or '').replace('đ', 'd').replace('Đ', 'D'))
    return re.sub('[^a-z0-9]', '', ''.join(c for c in value if not unicodedata.combining(c)).lower())


def text_value(cell, field):
    value, fmt, kind = cell
    if kind == 'formula':
        raise ValueError(_('Ô %s có công thức. Hãy sao chép và dán thành giá trị trước khi import.', LABELS[field]))
    if value is None or value == '':
        return ''
    if kind == 'error' or isinstance(value, (bool, date, datetime)):
        raise ValueError(_('Ô %s phải là văn bản, không phải ngày/giá trị lỗi.', LABELS[field]))
    if isinstance(value, (int, float)):
        if not math.isfinite(value) or value != int(value):
            raise ValueError(_('Ô %s có số không hợp lệ.', LABELS[field]))
        value = str(int(value))
        if field == 'code' and len(value.lstrip('-')) > 15:
            raise ValueError(_('MSSV quá 15 chữ số phải lưu dạng Text để tránh Excel làm tròn.'))
        if field in ('code', 'phone', 'course_code') and re.fullmatch('0+', fmt or ''):
            value = value.zfill(len(fmt))
    return unicodedata.normalize('NFC', str(value)).strip()


def date_value(cell):
    value, fmt, kind = cell
    if kind == 'formula':
        raise ValueError(_('Ô Ngày sinh có công thức. Hãy dán thành giá trị trước khi import.'))
    if value is None or value == '':
        return ''
    if kind != 'error' and isinstance(value, (date, datetime)):
        return (value.date() if isinstance(value, datetime) else value).isoformat()
    if kind != 'error' and isinstance(value, str):
        for pattern in ('%d/%m/%Y', '%d-%m-%Y', '%Y-%m-%d'):
            try:
                return datetime.strptime(value.strip(), pattern).date().isoformat()
            except ValueError:
                continue
    raise ValueError(_('Ngày sinh không hợp lệ. Dùng ngày Excel hoặc định dạng dd/mm/yyyy, yyyy-mm-dd.'))


def read_roster(raw, filename, sheet_name=''):
    if not raw or len(raw) > MAX_BYTES:
        raise UserError(_('Tệp Excel phải có dữ liệu và không vượt quá 5 MB.'))
    suffix = (filename or '').lower().rsplit('.', 1)[-1]
    close = lambda: None
    try:
        if suffix == 'xlsx':
            from openpyxl import load_workbook
            with ZipFile(BytesIO(raw)) as archive:
                if len(archive.infolist()) > 2000 or sum(i.file_size for i in archive.infolist()) > 50 * 1024 * 1024:
                    raise UserError(_('Tệp Excel quá lớn sau giải nén. Hãy dùng một danh sách tối đa 500 sinh viên.'))
            workbook = load_workbook(BytesIO(raw), read_only=True, data_only=False, keep_links=False)
            close = workbook.close
            sheets = workbook.sheetnames
            def rows(name):
                sheet = workbook[name]
                if (sheet.max_row or 0) > 5000 or (sheet.max_column or 0) > 64:
                    raise UserError(_('Sheet có quá nhiều dòng/cột. Hãy chỉ giữ bảng danh sách sinh viên.'))
                # Some valid exporters omit <dimension>; read_only then reports
                # unknown dimensions. Enforce bounds on the streamed rows too.
                table = []
                for row in sheet.iter_rows():
                    if len(table) >= 5000 or len(row) > 64:
                        raise UserError(_('Sheet có quá nhiều dòng/cột. Hãy chỉ giữ bảng danh sách sinh viên.'))
                    table.append([(c.value, c.number_format, 'formula' if c.data_type == 'f' else 'error' if c.data_type == 'e' else 'value') for c in row])
                return table
        elif suffix == 'xls':
            import xlrd
            workbook = xlrd.open_workbook(file_contents=raw, on_demand=True, formatting_info=True)
            close = workbook.release_resources
            sheets = workbook.sheet_names()
            def rows(name):
                sheet = workbook.sheet_by_name(name)
                if sheet.nrows > 5000 or sheet.ncols > 64:
                    raise UserError(_('Sheet có quá nhiều dòng/cột. Hãy chỉ giữ bảng danh sách sinh viên.'))
                table = []
                for r in range(sheet.nrows):
                    row = []
                    for c in range(sheet.ncols):
                        value, kind = sheet.cell_value(r, c), sheet.cell_type(r, c)
                        if kind == xlrd.XL_CELL_DATE:
                            try:
                                value = xlrd.xldate_as_datetime(value, workbook.datemode)
                            except (ValueError, xlrd.XLDateError):
                                kind = xlrd.XL_CELL_ERROR
                        fmt = workbook.format_map[workbook.xf_list[sheet.cell_xf_index(r, c)].format_key].format_str
                        row.append((value, fmt, 'error' if kind in (xlrd.XL_CELL_ERROR, xlrd.XL_CELL_BOOLEAN) else 'value'))
                    table.append(row)
                return table
        else:
            raise UserError(_('Chỉ nhận file Excel .xlsx hoặc .xls.'))
        requested = (sheet_name or '').strip()
        if requested and requested not in sheets:
            raise UserError(_('Không có sheet "%s". Các sheet hiện có: %s', requested, ', '.join(sheets)))
        matches = []
        for name in [requested] if requested else sheets:
            table = rows(name)
            for index, row in enumerate(table[:30]):
                mapping, duplicates = {}, []
                for column, cell in enumerate(row):
                    key = header_key(cell[0])
                    for field, aliases in ALIASES.items():
                        if key in aliases:
                            if field in mapping:
                                duplicates.append(LABELS[field])
                            mapping[field] = column
                if all(field in mapping for field in REQUIRED_FIELDS):
                    if duplicates:
                        raise UserError(_('Tên cột bị trùng trong sheet %s: %s', name, ', '.join(duplicates)))
                    matches.append((name, table, index, mapping))
                    break
        if not matches:
            raise UserError(_('Không tìm thấy đủ năm cột: Mã sinh viên, Họ tên, Email, Ngày sinh, Lớp sinh hoạt. Có thể tải file mẫu để đối chiếu.'))
        if len(matches) > 1:
            raise UserError(_('Có nhiều sheet chứa danh sách: %s. Hãy nhập tên sheet muốn import.', ', '.join(item[0] for item in matches)))
        name, table, header, mapping = matches[0]
        result = []
        for index, row in enumerate(table[header + 1:], start=header + 2):
            cells = {field: row[column] if column < len(row) else (None, '', 'value') for field, column in mapping.items()}
            if not any(cell[0] not in (None, '') for cell in cells.values()):
                continue
            record = {'row': index, 'error': ''}
            errors = []
            for field, cell in cells.items():
                try:
                    record[field] = date_value(cell) if field == 'birth' else text_value(cell, field)
                except ValueError as error:
                    record[field] = ''
                    errors.append(str(error))
            record['error'] = ' '.join(errors)
            result.append(record)
            if len(result) > MAX_ROWS:
                raise UserError(_('Mỗi lần import tối đa 500 sinh viên. Hãy chia danh sách thành các file nhỏ hơn.'))
        if not result:
            raise UserError(_('Sheet %s chưa có dòng sinh viên nào.', name))
        return name, result
    except UserError:
        raise
    except Exception as error:
        raise UserError(_('Không đọc được file Excel. Hãy mở bằng Excel và lưu lại thành .xlsx, không đặt mật khẩu cho tệp.')) from error
    finally:
        close()
