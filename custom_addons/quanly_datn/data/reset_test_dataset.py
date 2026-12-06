"""Explicit maintenance entry point: replace DATN business data, keep Odoo/Admin.

Not imported by the addon and never run during install/upgrade. The caller must
back up PostgreSQL and filestore and pass the exact intended database name.
All changes stay in the caller's transaction until validation and commit.
"""
import base64
import io
import json
import textwrap
import zipfile
from datetime import date, datetime
from unittest.mock import patch
from xml.sax.saxutils import escape

from odoo import models
from odoo import fields as ofields
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

VERSION = '2026-12-01-v1'
PASSWORD = '123456'
XML_MODULE = 'quanly_datn_test'
FONT_FILE = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

MAJORS = {
    'KTPM': {
        'name': 'Kỹ thuật phần mềm',
        'teachers': ['PGS.TS. Nguyễn Minh Tâm', 'TS. Trần Thị Bích Ngọc', 'ThS. Lê Anh Dũng', 'ThS. Phạm Hoài Nam'],
        'students': ['Nguyễn Hoàng An', 'Trần Minh Bảo', 'Lê Khánh Chi', 'Phạm Anh Duy', 'Hoàng Thị Hạnh', 'Võ Minh Hiếu', 'Đặng Quốc Hưng', 'Bùi Thị Lan', 'Đỗ Hoài Nam', 'Ngô Ngọc Linh', 'Dương Gia Phúc', 'Lý Thanh Tâm', 'Phan Đức Toàn', 'Nguyễn Thảo Vy', 'Trần Quốc Việt', 'Lê Minh Trang', 'Phạm Gia Bảo', 'Hoàng Khánh Ngân', 'Võ Đức Minh', 'Đặng Nhật Huy', 'Bùi Anh Thư', 'Đỗ Quang Hải'],
        'history': ['Hệ thống quản lý thư viện trường đại học', 'Ứng dụng đặt lịch khám bệnh trực tuyến', 'Nền tảng quản lý thực tập doanh nghiệp', 'Hệ thống bán hàng và quản lý kho cho cửa hàng', 'Cổng đặt lịch sử dụng phòng thí nghiệm'],
        'defense': ['Ứng dụng quản lý học tập cá nhân', 'Cổng quản lý tuyển dụng và hồ sơ ứng viên', 'Hệ thống quản lý bảo trì thiết bị', 'Ứng dụng quản lý chi tiêu sinh viên'],
        'progress': ['Hệ thống quản lý đồ án tốt nghiệp trên Odoo', 'Nền tảng đặt lịch tư vấn học tập', 'Hệ thống quản lý sự kiện và điểm danh QR', 'Cổng tiếp nhận và xử lý phản ánh sinh viên'],
        'selection': ['Hệ thống quản lý câu lạc bộ sinh viên', 'Ứng dụng đặt sân thể thao trong trường', 'Nền tảng quản lý học bổng và minh chứng', 'Cổng quản lý yêu cầu hỗ trợ kỹ thuật', 'Ứng dụng quản lý ký túc xá và dịch vụ', 'Ứng dụng bán hàng chưa xác định phạm vi'],
        'personal': ['Ứng dụng lập kế hoạch học nhóm theo môn học', 'Cổng quản lý hoạt động tình nguyện và minh chứng', 'Nền tảng tổng hợp dịch vụ chưa xác định đối tượng'],
        'preparation': ['Hệ thống quản lý tài sản phòng thực hành', 'Ứng dụng quản lý đề nghị mua sắm vật tư'],
    },
    'KHMT': {
        'name': 'Khoa học máy tính',
        'teachers': ['PGS.TS. Hoàng Tuấn Anh', 'TS. Võ Thị Thanh Hà', 'ThS. Đặng Minh Quân', 'ThS. Bùi Ngọc Mai'],
        'students': ['Trần Gia An', 'Nguyễn Hữu Bình', 'Phạm Ngọc Châu', 'Lê Anh Dương', 'Võ Thanh Hà', 'Hoàng Minh Khôi', 'Đặng Thị Mai', 'Bùi Thành Long', 'Ngô Tuấn Kiệt', 'Dương Thu Ngân', 'Phan Hải Nam', 'Lý Bảo Trân', 'Trần Quốc Phong', 'Nguyễn Phương Anh', 'Phạm Minh Quân', 'Lê Ngọc Hân', 'Võ Đức Tín', 'Hoàng Thùy Dung', 'Đặng Gia Huy', 'Bùi Thảo Nhi', 'Ngô Trọng Nghĩa', 'Dương Hoàng Phúc'],
        'history': ['Nhận dạng biển số xe trong khuôn viên trường', 'Phân loại cảm xúc phản hồi học phần', 'Dự báo nhu cầu mượn sách thư viện', 'Phát hiện thư điện tử rác bằng học máy', 'Phân cụm hành vi học tập trên hệ thống LMS'],
        'defense': ['Nhận diện đồ vật trong phòng thực hành', 'Trợ lý tra cứu thông tin học vụ', 'Nhận dạng chữ viết tay tiếng Việt', 'Hệ thống gợi ý lộ trình học tập'],
        'progress': ['Phân loại đề tài theo chuyên ngành bằng NLP', 'Dự báo số lượng đăng ký học phần', 'Tìm kiếm tài liệu học thuật theo ngữ nghĩa', 'Phát hiện văn bản trùng lặp trong báo cáo'],
        'selection': ['Trợ lý tìm kiếm học liệu theo môn học', 'Phân tích phản hồi về dịch vụ sinh viên', 'Nhận dạng loại rác tái chế bằng thị giác máy tính', 'Hệ thống gợi ý đề tài theo năng lực sinh viên', 'Dự báo mức sử dụng phòng máy', 'Mô hình AI tổng quát chưa xác định dữ liệu'],
        'personal': ['Công cụ tóm tắt bài giảng tiếng Việt', 'Phân loại câu hỏi trên diễn đàn học tập', 'Mô hình dự báo chưa xác định tiêu chí đánh giá'],
        'preparation': ['Phân tích chủ đề nghiên cứu từ kho luận văn', 'Hệ thống tìm kiếm hình ảnh học liệu tương tự'],
    },
    'MMT': {
        'name': 'Mạng máy tính và An toàn thông tin',
        'teachers': ['PGS.TS. Đỗ Quốc Khánh', 'TS. Ngô Minh Hải', 'ThS. Phan Thị Ánh', 'ThS. Dương Hoàng Long'],
        'students': ['Lê Quốc An', 'Phạm Hoàng Bách', 'Nguyễn Bảo Châu', 'Trần Anh Đức', 'Bùi Ngọc Hà', 'Võ Công Hậu', 'Hoàng Thị Hoa', 'Đặng Trung Kiên', 'Dương Minh Khang', 'Ngô Thanh Loan', 'Phan Tuấn Minh', 'Lý Hải Yến', 'Lê Quốc Nhật', 'Phạm Thu Phương', 'Nguyễn Hữu Quang', 'Trần Khánh Quỳnh', 'Bùi Quốc Sơn', 'Võ Thanh Thảo', 'Hoàng Trọng Tài', 'Đặng Hồng Vân', 'Dương Việt Anh', 'Ngô Bảo Ngọc'],
        'history': ['Giám sát hiệu năng mạng phòng thực hành', 'Thiết kế mạng VLAN cho tòa nhà học tập', 'Hệ thống sao lưu dữ liệu máy chủ nội bộ', 'Quản lý truy cập mạng theo vai trò', 'Đánh giá cấu hình an toàn máy chủ nội bộ'],
        'defense': ['Giám sát nhật ký máy chủ tập trung', 'Hệ thống cảnh báo bất thường lưu lượng mạng', 'Quản lý và luân chuyển chứng chỉ TLS', 'Mô phỏng mạng riêng ảo giữa các cơ sở'],
        'progress': ['Giám sát dịch vụ với Prometheus và Grafana', 'Triển khai kho ứng dụng container nội bộ', 'Quản lý cấu hình thiết bị mạng tập trung', 'Đánh giá phân quyền dịch vụ lưu trữ nội bộ'],
        'selection': ['Cổng giám sát trạng thái dịch vụ sinh viên', 'Quản lý tài nguyên phòng máy theo lịch', 'Hệ thống lưu trữ và phục hồi cấu hình mạng', 'Giám sát dung lượng và cảnh báo sao lưu', 'Phân tích hiệu năng hệ thống Wi-Fi', 'Giải pháp hạ tầng chưa xác định yêu cầu'],
        'personal': ['Bảng điều khiển giám sát máy chủ thực hành', 'Ứng dụng quản lý yêu cầu cấp quyền dịch vụ', 'Hệ thống mạng tổng hợp chưa có phương án kiểm thử'],
        'preparation': ['Thiết kế mô hình mạng dự phòng cho phòng máy', 'Tự động kiểm tra cấu hình an toàn dịch vụ nội bộ'],
    },
}


def utc(day, hour=2):
    return datetime.fromisoformat(day).replace(hour=hour)


def pdf_bytes(title, rows, paragraphs):
    if 'TestSans' not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont('TestSans', FONT_FILE))
        pdfmetrics.registerFont(TTFont('TestBold', FONT_BOLD))
    body = ParagraphStyle('body', fontName='TestSans', fontSize=10, leading=15, spaceAfter=8)
    heading = ParagraphStyle('heading', fontName='TestBold', fontSize=16, leading=23, textColor=colors.HexColor('#302d59'), spaceAfter=12)
    small = ParagraphStyle('small', parent=body, fontSize=8, leading=12, textColor=colors.HexColor('#555555'))
    stream = io.BytesIO()
    doc = SimpleDocTemplate(stream, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm, topMargin=16*mm, bottomMargin=18*mm, title=title, author='Bộ dữ liệu kiểm thử ĐATN')
    story = [Paragraph('DỮ LIỆU KIỂM THỬ - KHÔNG PHẢI HỒ SƠ THỰC', small), Spacer(1, 5*mm), Paragraph(escape(title), heading)]
    table = Table([[Paragraph(escape(str(k)), body), Paragraph(escape(str(v)), body)] for k, v in rows], colWidths=[37*mm, 137*mm])
    table.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'), ('BACKGROUND',(0,0),(0,-1),colors.HexColor('#f0f0f7')), ('LINEBELOW',(0,0),(-1,-1),0.4,colors.HexColor('#dddddd')), ('LEFTPADDING',(0,0),(-1,-1),8), ('RIGHTPADDING',(0,0),(-1,-1),8), ('TOPPADDING',(0,0),(-1,-1),6), ('BOTTOMPADDING',(0,0),(-1,-1),4)]))
    story.extend([table, Spacer(1, 7*mm)])
    for label, content in paragraphs:
        story.append(Paragraph(escape(label), ParagraphStyle('section', parent=body, fontName='TestBold', spaceBefore=4)))
        story.append(Paragraph(escape(content), body))
    def footer(canvas, document):
        canvas.setFont('TestSans', 8)
        canvas.setFillColor(colors.HexColor('#555555'))
        canvas.drawString(18*mm, 10*mm, 'Bộ dữ liệu kiểm thử ĐATN - ' + VERSION)
        canvas.drawRightString(192*mm, 10*mm, str(document.page))
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return stream.getvalue()


def product_png(topic, page):
    img = Image.new('RGB', (1200, 720), '#f2f4f8')
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT_FILE, 22)
    bold = ImageFont.truetype(FONT_BOLD, 29)
    draw.rectangle((0,0,1200,105), fill='#39315c')
    draw.text((35,22), 'SẢN PHẨM KIỂM THỬ ĐỒ ÁN TỐT NGHIỆP', fill='white', font=bold)
    draw.text((35,65), topic.ma_de_tai + ' | ' + topic.sinh_vien_id.ma_sv, fill='white', font=font)
    y = 140
    for line in textwrap.wrap(topic.ten_de_tai, width=67):
        draw.text((35,y), line, fill='#252638', font=bold)
        y += 41
    draw.text((35,y+14), 'Sinh viên: ' + topic.sinh_vien_id.ho_ten, fill='#252638', font=font)
    draw.text((35,y+52), 'GVHD: ' + topic.giang_vien_huong_dan_id.ho_ten, fill='#252638', font=font)
    for index, label in enumerate(['Đăng nhập và phân quyền', 'Xử lý nghiệp vụ chính', 'Kiểm thử và báo cáo']):
        left = 35 + index*390
        draw.rounded_rectangle((left,390,left+355,550), radius=14, fill='white', outline='#d2d7e2')
        draw.text((left+18,412), '0' + str(index+1), fill='#39315c', font=bold)
        for row, text in enumerate(textwrap.wrap(label, width=22)):
            draw.text((left+18,460+row*30), text, fill='#252638', font=font)
    draw.text((35,615), 'Ảnh minh họa dữ liệu kiểm thử - màn hình ' + str(page), fill='#4d5264', font=font)
    draw.text((35,654), 'Không đại diện cho một sản phẩm đã triển khai thực tế.', fill='#4d5264', font=font)
    out = io.BytesIO()
    img.save(out, format='PNG')
    return out.getvalue()


class Dataset:
    def __init__(self, env, expected_database):
        if env.cr.dbname != expected_database or expected_database in ('postgres','template0','template1'):
            raise RuntimeError('Reset target does not match the explicitly named database')
        self.env = env['res.users'].sudo().with_context(no_reset_password=True, tracking_disable=True, mail_create_nosubscribe=True, mail_create_nolog=True, tz='Asia/Ho_Chi_Minh').env
        self.admin = self.env.ref('base.user_admin')
        self.refs, self.students, self.teachers, self.batches, self.periods = {}, {}, {}, {}, {}
        self.topics, self.councils = {}, {}
        self.removed_users = []

    def model(self, name, user=None):
        return self.env[name].with_user(user or self.admin)

    def ref(self, name, record):
        self.env['ir.model.data'].create({'module': XML_MODULE, 'name': name, 'model': record._name, 'res_id': record.id, 'noupdate': True})
        self.refs[name] = record
        return record

    def clear(self):
        users = self.env['res.users'].with_context(active_test=False).search([('datn_role','in',('sinh_vien','giang_vien'))])
        protected = users.filtered(lambda u: u.id in (1, self.admin.id) or u.has_group('base.group_system') or u.has_group('quanly_datn.group_datn_ban_chu_nhiem'))
        if protected:
            raise RuntimeError('Cannot remove a privileged account as part of business-data reset')
        partners = users.mapped('partner_id')
        self.removed_users = users.ids
        # Maintenance only: finalized/closed business records intentionally need removal.
        # Calling the base ORM unlink retains attachment/XML-ID/default cleanup and FKs.
        order = ['quanly.tinnhan','quanly.nguoinhanthongbao','quanly.tepthongbao','quanly.thongbao',
                 'quanly.phieuchamdiem','quanly.hinhanhdetai','quanly.baocao','quanly.detai',
                 'quanly.dangky','quanly.nganhangdetai','quanly.hoidonggiangvien','quanly.hoidong',
                 'quanly.dotbaocao','quanly.them.sinhvien.dot','quanly.dotdoan','quanly.sinhvien',
                 'quanly.giangvien','quanly.lopsinhhoat','quanly.chuyennganh']
        for model_name in order:
            records = self.env[model_name].search([])
            if records:
                models.Model.unlink(records)
        users.unlink()
        partners.exists().filtered(lambda p: not self.env['res.users'].with_context(active_test=False).search_count([('partner_id','=',p.id)])).unlink()
        self.env['ir.model.data'].search([('module','=',XML_MODULE)]).unlink()
        print('PURGED: old DATN business rows, student/teacher accounts and their contacts; Admin/system preserved', flush=True)

    def people(self):
        for major_number, (code, data) in enumerate(MAJORS.items(), 1):
            major = self.ref('major_' + code.lower(), self.model('quanly.chuyennganh').create({'ma_chuyen_nganh':code,'ten_chuyen_nganh':data['name'],'mo_ta':'Chuyên ngành trong bộ dữ liệu kiểm thử tổng hợp.'}))
            rooms = {}
            for cohort in (22,23):
                rooms[cohort] = self.ref(f'class_{code.lower()}_{cohort}', self.model('quanly.lopsinhhoat').create({'ma_lop':f'{cohort}{code}','ten_lop':f'Lớp {cohort}{code} - {data["name"]}','nien_khoa':f'20{cohort} - 20{cohort+4}','chuyen_nganh_id':major.id}))
            self.teachers[code] = []
            for index, name in enumerate(data['teachers']):
                teacher_code = f'GV{(major_number-1)*4+index+1:03d}'
                teacher = self.model('quanly.giangvien').create({'ma_gv':teacher_code,'ho_ten':name,'email':teacher_code.lower()+'@khoa.example.test','sdt':f'090000{major_number}{index+1:03d}','chuyen_nganh_id':major.id,'hoc_ham_hoc_vi':('pho_giao_su','tien_si','thac_si','thac_si')[index],'han_muc_huong_dan':(8,6,6,4)[index]})
                teacher.user_id.sudo().write({'password':PASSWORD,'tz':'Asia/Ho_Chi_Minh','notification_type':'inbox'})
                self.ref(f'teacher_{code.lower()}_{index+1:02d}', teacher)
                self.teachers[code].append(teacher)
            self.students[code] = {}
            for index, name in enumerate(data['students'], 1):
                cohort = 22 if index in (1,2,3,4,13) else 23
                student_code = f'{cohort}115053{major_number}{index:05d}'
                student = self.model('quanly.sinhvien').create({'ma_sv':student_code,'ho_ten':name,'email':student_code+'@sv.example.test','sdt':f'0910{major_number}{index:05d}','lop_sinh_hoat_id':rooms[cohort].id})
                preferences = {'tz':'Asia/Ho_Chi_Minh','notification_type':'inbox'}
                if self.env['ir.config_parameter'].get_param('quanly_datn.student_initial_password') != PASSWORD:
                    preferences['password'] = PASSWORD
                student.user_id.sudo().write(preferences)
                self.ref(f'student_{code.lower()}_{index:02d}', student)
                self.students[code][index] = student
            print(f'PEOPLE: {code}: 4 lecturers, 22 students, 2 classes', flush=True)

    def batch(self, key, title, school_year, semester, start, defense_start, defense_end, students, weights=(30,20,50), deadlines=()):
        batch = self.model('quanly.dotdoan').create({'ten_dot':title,'nien_khoa':school_year,'hoc_ky':semester,'ma_hoc_phan':'1022133','ten_hoc_phan':'Đồ án tốt nghiệp','ngay_bat_dau':start,'ngay_bat_dau_bao_ve':defense_start,'ngay_ket_thuc_bao_ve':defense_end,'trong_so_gvhd':weights[0],'trong_so_bao_cao':weights[1],'trong_so_do_an':weights[2]})
        self.batches[key] = self.ref('batch_' + key, batch)
        for code in MAJORS:
            for index in students:
                row = self.model('quanly.dangky').create({'dot_do_an_id':batch.id,'sinh_vien_id':self.students[code][index].id,'ngay_dang_ky':start})
                self.ref(f'enrollment_{key}_{code.lower()}_{index:02d}', row)
        self.periods[key] = []
        for index, deadline in enumerate(deadlines, 1):
            period = self.model('quanly.dotbaocao').create({'dot_do_an_id':batch.id,'ten_dot_bao_cao':('Đề cương và phân tích yêu cầu','Thiết kế và bản thử nghiệm','Báo cáo hoàn chỉnh và kiểm thử')[index-1],'noi_dung_yeu_cau':'Nộp PDF có nội dung, phiên bản và minh chứng; bản sửa tạo phiên bản mới.','thu_tu':index,'han_nop':deadline,'la_ban_cuoi':index==3})
            self.periods[key].append(self.ref(f'period_{key}_{index:02d}',period))
        return batch

    def proposal(self, key, code, index, teacher, title, kind='gv_de_xuat', decision='da_duyet', ref_name=None):
        values = {'dot_do_an_id':self.batches[key].id,'ten_de_tai':title,'mo_ta':'Dữ liệu kiểm thử. Mục tiêu: khảo sát yêu cầu, thiết kế giải pháp, xây dựng bản thử nghiệm và đánh giá bằng các ca kiểm thử có minh chứng.'}
        if kind == 'gv_de_xuat':
            actor = teacher.user_id
        elif kind == 'sv_de_xuat':
            actor = self.students[code][index].user_id
        else:
            actor = self.admin
            values.update({'loai_de_tai':kind,'chuyen_nganh_id':self.students[code][index].chuyen_nganh_id.id})
        proposal = self.model('quanly.nganhangdetai',actor).create(values)
        if decision == 'da_duyet': proposal.with_user(self.admin).action_duyet()
        elif decision == 'tu_choi':
            proposal.with_user(self.admin).write({'mo_ta':values['mo_ta']+' Tình huống bị từ chối: phạm vi hoặc dữ liệu đánh giá chưa được xác định đủ rõ.'})
            proposal.with_user(self.admin).action_tu_choi()
        if ref_name: self.ref(ref_name, proposal)
        return proposal

    def assign(self, key, code, index, teacher, title, kind='gv_de_xuat', proposal=None):
        row = self.refs[f'enrollment_{key}_{code.lower()}_{index:02d}']
        proposal = proposal if proposal is not None else self.proposal(key,code,index,teacher,title,kind)
        student = self.students[code][index]
        if row.de_tai_chon_id != proposal:
            proposal.with_user(student.user_id).action_chon_de_tai()
        action = row.with_user(self.admin).action_giao_de_tai()
        values = {} if proposal.loai_de_tai == 'gv_de_xuat' else {'giang_vien_huong_dan_id':teacher.id}
        topic = self.model('quanly.detai').with_context(**action['context']).create(values)
        self.topics[key,code,index] = self.ref(f'topic_{key}_{code.lower()}_{index:02d}',topic)
        self.ref(f'source_{key}_{code.lower()}_{index:02d}',proposal)
        return topic

    def report(self, key, code, index, number, when, result='dat'):
        topic = self.topics[key,code,index]
        period = self.periods[key][number-1]
        version = self.model('quanly.baocao').search_count([('de_tai_id','=',topic.id),('dot_bao_cao_id','=',period.id)]) + 1
        content = pdf_bytes('BÁO CÁO TIẾN ĐỘ ĐỒ ÁN', [('Sinh viên',topic.sinh_vien_id.ho_ten),('Mã sinh viên',topic.sinh_vien_id.ma_sv),('Đề tài',topic.ten_de_tai),('Mã đề tài',topic.ma_de_tai),('GVHD',topic.giang_vien_huong_dan_id.ho_ten),('Mốc báo cáo',f'{number}. {period.ten_dot_bao_cao}'),('Phiên bản / ngày nộp',f'{version} / {when:%d/%m/%Y}'),('Đợt đồ án',topic.dot_do_an_id.ten_dot)], [('Công việc đã thực hiện','Khảo sát yêu cầu, mô tả các tác nhân và luồng xử lý; thiết kế dữ liệu; xây dựng và kiểm tra các chức năng trong phạm vi đề tài.'),('Minh chứng và phiên bản','Bản sửa đã bổ sung các nội dung theo góp ý của GVHD.' if version>1 else 'Đây là phiên bản đầu của mốc báo cáo; sinh viên chờ GVHD phản hồi trên hệ thống.'),('Kế hoạch tiếp theo','Hoàn thiện sản phẩm, kiểm tra quyền truy cập, xử lý trường hợp dữ liệu không hợp lệ và cập nhật tài liệu sử dụng.')])
        with patch.object(ofields.Datetime,'now',return_value=when):
            report = self.model('quanly.baocao',topic.sinh_vien_id.user_id).create({'de_tai_id':topic.id,'dot_bao_cao_id':period.id,'ten_tep':f'BC_{topic.sinh_vien_id.ma_sv}_P{number}_V{version}.pdf','file_bao_cao':base64.b64encode(content)})
            report.action_nop_bao_cao()
        if result != 'dang_cho':
            teacher_report = report.with_user(topic.giang_vien_huong_dan_id.user_id)
            teacher_report.write({'phan_hoi_gvhd': 'Cần bổ sung minh chứng kiểm thử và sửa nội dung theo góp ý.' if result=='can_sua' else 'Nội dung đáp ứng yêu cầu của mốc báo cáo; cần tiếp tục bám sát kế hoạch.'})
            getattr(teacher_report, {'dat':'action_dat','can_sua':'action_can_sua','khong_dat':'action_khong_dat'}[result])()
        return self.ref(f'report_{key}_{code.lower()}_{index:02d}_p{number}_v{version}',report)

    def eligibility(self, key, code, index, decision=True):
        topic = self.topics[key,code,index]
        topic.with_user(topic.sinh_vien_id.user_id).action_gui_xac_nhan_bao_ve()
        if decision is not None:
            teacher_topic = topic.with_user(topic.giang_vien_huong_dan_id.user_id)
            if decision: teacher_topic.action_xac_nhan_bao_ve()
            else:
                teacher_topic.write({'nhan_xet_tong_ket':'Báo cáo đã nộp đủ nhưng sản phẩm và phần trình bày chưa đáp ứng yêu cầu xét bảo vệ; cho phép bổ sung trước đợt sau.'})
                teacher_topic.action_tu_choi_bao_ve()

    def council(self, key, code, indices, guide_position, when, stage):
        batch = self.batches[key]
        council = self.model('quanly.hoidong').create({'dot_do_an_id':batch.id,'chuyen_nganh_id':self.students[code][indices[0]].chuyen_nganh_id.id,'ten_hoi_dong':f'Hội đồng {code} - {batch.ten_dot}','thoi_gian_bao_ve':when,'dia_diem':{'KTPM':'Phòng A201','KHMT':'Phòng A202','MMT':'Phòng A203'}[code]})
        members = [g for n,g in enumerate(self.teachers[code]) if n!=guide_position]
        for teacher, role in zip(members,('chu_tich','thu_ky','phan_bien')):
            self.model('quanly.hoidonggiangvien').create({'hoi_dong_id':council.id,'giang_vien_id':teacher.id,'vai_tro':role})
        for index in indices: self.topics[key,code,index].write({'hoi_dong_id':council.id})
        self.councils[key,code] = self.ref(f'council_{key}_{code.lower()}',council)
        if stage in ('da_chot_lich','dang_cham'):
            council.action_chot_lich()
        if stage == 'dang_cham': council.action_bat_dau_cham()
        return council

    def grade(self, key, code, index, guide, scores, confirmed=3, when=None):
        topic = self.topics[key,code,index]
        if guide is not None:
            topic.with_user(topic.giang_vien_huong_dan_id.user_id).write({'diem_gvhd':guide,'nhan_xet_tong_ket':'Đánh giá mức độ đáp ứng yêu cầu, tiến độ và khả năng làm việc của sinh viên theo quá trình hướng dẫn.'})
        papers = topic.phieu_cham_diem_ids.sorted('id')
        for position, (paper, score) in enumerate(zip(papers,scores)):
            grader = paper.with_user(paper.giang_vien_id.user_id)
            grader.write({'diem_bao_cao':score[0],'diem_do_an':score[1],'nhan_xet':'Đánh giá theo nội dung báo cáo, chất lượng sản phẩm, minh chứng kiểm thử và phần trả lời câu hỏi.'})
            if position < confirmed:
                with patch.object(ofields.Datetime,'now',return_value=when or utc('2026-11-30',4)):
                    grader.action_xac_nhan_diem()

    def archive(self, key, code, index):
        topic = self.topics[key,code,index]
        data = io.BytesIO()
        with zipfile.ZipFile(data,'w',zipfile.ZIP_DEFLATED) as archive:
            archive.writestr('README.md',f'# {topic.ten_de_tai}\n\nMã đề tài: {topic.ma_de_tai}\nSinh viên: {topic.sinh_vien_id.ma_sv}\n\nĐây là gói mã nguồn minh họa phục vụ kiểm thử thao tác lưu chiểu, không phải sản phẩm hoàn chỉnh.\n')
            archive.writestr('src/main.py',"print('DATN test source archive')\n")
        attachment = self.env['ir.attachment'].create({'name':topic.ma_de_tai+'_source.zip','type':'binary','datas':base64.b64encode(data.getvalue()),'res_model':'quanly.detai','res_id':topic.id,'mimetype':'application/zip'})
        topic.with_user(topic.sinh_vien_id.user_id).write({'link_github':f'/web/content/{attachment.id}?download=1'})
        for page in (1,2):
            self.model('quanly.hinhanhdetai',topic.sinh_vien_id.user_id).create({'de_tai_id':topic.id,'ten_hinh':('Tổng quan sản phẩm','Minh chứng kiểm thử')[page-1],'hinh_anh':base64.b64encode(product_png(topic,page)),'mo_ta':'Ảnh minh họa hợp lệ của bộ dữ liệu kiểm thử.'})
        topic.action_luu_chieu()

    def notice(self, key, title, when, attachment=False):
        batch = self.batches[key]
        notice = self.model('quanly.thongbao').create({'tieu_de':title,'dot_do_an_id':batch.id,'ngay_tao':when,'noi_dung':f'<p>Khoa thông báo kế hoạch của <strong>{escape(batch.ten_dot)}</strong>.</p><p>Sinh viên kiểm tra đề tài, GVHD, các mốc báo cáo và thông báo trên hệ thống. Mọi đề xuất phải được duyệt trước khi giao đề tài chính thức.</p><p>Đây là dữ liệu kiểm thử tổng hợp, không phải thông báo học vụ thực tế.</p>'})
        self.ref('notice_'+key+('_guide' if attachment else ''),notice)
        if attachment:
            content = pdf_bytes(title,[('Đợt đồ án',batch.ten_dot),('Mã đợt',batch.ma_dot),('Ngày thông báo',when.strftime('%d/%m/%Y'))],[('Hướng dẫn','Sinh viên chỉ nhìn thấy đợt mà Khoa đã đưa mình vào danh sách. Chọn đề tài đã duyệt hoặc tự đề xuất; đề xuất cá nhân cần Admin duyệt và phân công GVHD đúng chuyên ngành.'),('Báo cáo và đánh giá','Nộp báo cáo theo từng mốc, xem phản hồi của GVHD và nộp phiên bản sửa khi được yêu cầu. Chỉ có kết quả cuối cùng sau khi đủ điểm GVHD và phiếu hội đồng đã xác nhận.')])
            self.model('quanly.tepthongbao').create({'thong_bao_id':notice.id,'ten_tep':'Huong_dan_'+key+'.pdf','file_dinh_kem':base64.b64encode(content)})
        # Exercise read/unread receipts without making every mailbox already read.
        receipt = notice.sudo().nguoi_nhan_ids.filtered(lambda r:r.nguoi_nhan_id.datn_role=='sinh_vien')[:1]
        if receipt:
            with patch.object(ofields.Datetime,'now',return_value=when.replace(hour=when.hour+1)):
                receipt.with_user(receipt.nguoi_nhan_id).action_danh_dau_da_doc()

    def conversation(self, key, code, index, when, three=False):
        topic = self.topics[key,code,index]
        actors = [topic.sinh_vien_id.user_id,topic.giang_vien_huong_dan_id.user_id]
        contents = ['Em đã cập nhật nội dung theo kế hoạch. Nhờ thầy/cô xem và góp ý phần minh chứng kiểm thử.', 'Thầy/cô đã nhận được. Em kiểm tra lại các tình huống dữ liệu không hợp lệ và cập nhật phần đánh giá kết quả.']
        if three:
            actors.append(actors[0])
            contents.append('Em đã bổ sung minh chứng và nộp phiên bản mới. Em sẽ tiếp tục hoàn thiện theo góp ý.')
        for offset,(actor,content) in enumerate(zip(actors,contents)):
            sent = when.replace(hour=when.hour+offset)
            with patch.object(ofields.Datetime,'now',return_value=sent):
                message = self.model('quanly.tinnhan',actor).create({'de_tai_id':topic.id,'ngay_gui':sent,'noi_dung':content})
            if offset==0:
                message.with_user(topic.giang_vien_huong_dan_id.user_id).action_danh_dau_da_doc()

    def build(self):
        self.clear()
        self.people()
        self.batch('history','ĐATN HK2 2025-2026 - Đã kết thúc','2025 - 2026','2','2026-01-05','2026-06-20','2026-06-25',[1,2,3,4,13],deadlines=['2026-02-28','2026-04-30','2026-06-10'])
        self.batch('defense','ĐATN HK1 2026-2027 - Bảo vệ và chấm điểm','2026 - 2027','1','2026-08-03','2026-11-28','2026-12-02',[5,6,7,8],deadlines=['2026-09-10','2026-10-15','2026-11-20'])
        self.batch('progress','ĐATN HK1 2026-2027 - Theo dõi tiến độ','2026 - 2027','1','2026-10-01','2027-01-12','2027-01-15',[9,10,11,12],weights=(25,25,50),deadlines=['2026-10-31','2026-11-20','2026-12-20'])
        self.batch('selection','ĐATN HK2 2026-2027 - Đang chọn đề tài','2026 - 2027','2','2026-12-01','2027-04-15','2027-04-17',range(13,19))
        self.batch('preparation','ĐATN HK2 2026-2027 - Chuẩn bị mở đợt','2026 - 2027','2','2027-01-18','2027-05-20','2027-05-22',[19],weights=(20,30,50))
        for key in ('history','defense','progress','selection'):
            self.batches[key].action_mo_dang_ky()
        for key,indices,guide_position in [('history',[1,2,3,4,13],0),('defense',[5,6,7,8],1),('progress',[9,10,11,12],2)]:
            for code,data in MAJORS.items():
                for offset,index in enumerate(indices):
                    kind = 'sv_de_xuat' if offset==2 else 'khoa_de_xuat' if offset==3 else 'gv_de_xuat'
                    self.assign(key,code,index,self.teachers[code][guide_position],data[key][offset],kind)
            self.batches[key].action_bat_dau_thuc_hien()
            print('ASSIGNED:',key,flush=True)
        for code,data in MAJORS.items():
            for offset,title in enumerate(data['selection']):
                teacher = self.teachers[code][offset%4]
                decision = 'cho_duyet' if offset==4 else 'tu_choi' if offset==5 else 'da_duyet'
                proposal = self.proposal('selection',code,14,teacher,title,decision=decision,ref_name=f'bank_selection_{code.lower()}_{offset+1:02d}')
                if offset==0: proposal.with_user(self.students[code][14].user_id).action_chon_de_tai()
                if offset==3: self.assign('selection',code,18,teacher,title,proposal=proposal)
            for index,decision,title in zip((15,16,17),('cho_duyet','da_duyet','tu_choi'),data['personal']):
                self.proposal('selection',code,index,self.teachers[code][3],title,'sv_de_xuat',decision,ref_name=f'personal_selection_{code.lower()}_{index}')
            for offset,title in enumerate(data['preparation']):
                self.proposal('preparation',code,19,self.teachers[code][offset],title,decision='da_duyet' if offset==0 else 'cho_duyet',ref_name=f'bank_preparation_{code.lower()}_{offset+1:02d}')
        print('BANK: assigned, available, selected, pending and rejected proposals created',flush=True)
        for code in MAJORS:
            for index in (1,2,3,4,13):
                for period,day in enumerate(('2026-02-26','2026-04-28','2026-06-08'),1):
                    if index==1 and period==2:
                        self.report('history',code,index,period,utc('2026-04-25'),'can_sua')
                    self.report('history',code,index,period,utc(day))
                self.eligibility('history',code,index,index!=13)
            for index in (5,6,7,8):
                for period,day in enumerate(('2026-09-08','2026-10-14','2026-11-18'),1):
                    self.report('defense',code,index,period,utc(day))
                self.eligibility('defense',code,index)
            self.report('progress',code,9,1,utc('2026-10-30'))
            self.report('progress',code,9,2,utc('2026-11-19'),'can_sua')
            self.report('progress',code,9,2,utc('2026-11-23'),'dang_cho')
            for index in (10,11,12):
                for period,day in enumerate(('2026-10-30','2026-11-19','2026-11-27'),1):
                    self.report('progress',code,index,period,utc(day))
                self.eligibility('progress',code,index,{10:None,11:True,12:False}[index])
            self.council('progress',code,[11],2,utc('2027-01-12',1+list(MAJORS).index(code)), 'du_thao')
            print('REPORTS:',code,'40 genuine PDF versions; eligibility scenarios checked',flush=True)
        for key in ('history','defense'): self.batches[key].action_bat_dau_bao_ve()
        historic_scores = [(9.5,[(9.2,9.6),(9.4,9.5),(9.3,9.4)]),(8.5,[(8.3,8.4),(8.5,8.5),(8.2,8.3)]),(7.5,[(7.1,7.4),(7.3,7.2),(7.2,7.3)]),(5.8,[(5.4,5.6),(5.6,5.5),(5.7,5.4)])]
        for position,code in enumerate(MAJORS):
            self.council('history',code,[1,2,3,4],0,utc('2026-06-'+str(22+position),1),'dang_cham')
            for index,(guide,scores) in enumerate(historic_scores,1):
                self.grade('history',code,index,guide,scores,when=utc('2026-06-'+str(22+position),5))
                self.archive('history',code,index)
            self.councils['history',code].action_hoan_thanh()
            self.conversation('history',code,1,utc('2026-06-03'))
        self.notice('history','Thông báo kết quả và lưu chiểu đợt HK2 2025-2026',utc('2026-06-25'))
        self.batches['history'].action_ket_thuc()
        for code in MAJORS:
            for index in (1,2,3,4): self.students[code][index].write({'trang_thai':'da_tot_nghiep'})
        self.council('defense','KTPM',[5,6,7,8],1,utc('2026-11-28',1),'dang_cham')
        self.grade('defense','KTPM',5,9.5,[(9,9.2),(9.25,9.45),(9.5,9.49)],when=utc('2026-11-28',5))
        for index,guide,scores in [(6,8.5,[(8.3,8.4),(8.5,8.5),(8.2,8.3)]),(7,7.4,[(7,7.1),(7.2,7.3),(7.1,7.2)]),(8,5,[(0,0),(4,4),(4.5,4.3)])]:
            self.grade('defense','KTPM',index,guide,scores,when=utc('2026-11-28',5))
        self.archive('defense','KTPM',6)
        self.councils['defense','KTPM'].action_hoan_thanh()
        self.council('defense','KHMT',[5,6,7,8],1,utc('2026-11-30',1),'dang_cham')
        for index,guide,confirmed in [(5,8.4,3),(6,8,1),(7,None,3),(8,None,0)]:
            self.grade('defense','KHMT',index,guide,[(8,8.2),(8.4,8.3),(8.3,8.5)],confirmed,utc('2026-11-30',5))
        self.council('defense','MMT',[5,6,7,8],1,utc('2026-12-02',1),'da_chot_lich')
        self.notice('defense','Lịch bảo vệ và hướng dẫn xác nhận phiếu chấm',utc('2026-11-25'))
        self.notice('progress','Kế hoạch theo dõi tiến độ và nộp báo cáo',utc('2026-10-02'))
        self.notice('progress','Nhắc nộp báo cáo mốc 2 và phản hồi GVHD',utc('2026-11-15'),True)
        self.notice('selection','Mở chọn đề tài HK2 2026-2027',utc('2026-12-01'),True)
        self.notice('preparation','Chuẩn bị đợt đồ án và kiểm tra danh sách học phần',utc('2026-12-01'),True)
        for code in MAJORS:
            for index in (9,10): self.conversation('progress',code,index,utc('2026-11-24'),True)
            self.conversation('selection',code,18,utc('2026-12-01'))
            self.students[code][21].write({'trang_thai':'tam_dung'})
            self.students[code][22].user_id.sudo().write({'active':False})
        self.conversation('defense','KHMT',7,utc('2026-11-30',7))
        print('BUILT: five batches, grading, archives, notifications and conversations',flush=True)

    def validate(self):
        from PyPDF2 import PdfReader
        counts = {}
        expected = {'chuyennganh':3,'lopsinhhoat':6,'giangvien':12,'sinhvien':66,'dotdoan':5,'dangky':60,'nganhangdetai':72,'detai':42,'dotbaocao':9,'baocao':120,'hoidong':9,'hoidonggiangvien':27,'phieuchamdiem':60,'hinhanhdetai':26,'thongbao':252,'tepthongbao':3,'tinnhan':32}
        for model,count in expected.items():
            counts[model] = self.env['quanly.'+model].search_count([])
            assert counts[model]==count,(model,counts[model],count)
        assert not self.env['res.users'].with_context(active_test=False).browse(self.removed_users).exists()
        assert self.env['res.users'].with_context(active_test=False).search_count([('datn_role','in',('sinh_vien','giang_vien'))])==78
        assert len(set(self.env['quanly.sinhvien'].search([]).mapped('email')+self.env['quanly.giangvien'].search([]).mapped('email')))==78
        for model,codefield in [('quanly.sinhvien','ma_sv'),('quanly.giangvien','ma_gv')]:
            for person in self.env[model].search([]):
                assert person.user_id.login==person[codefield]
                assert person.user_id.datn_role==('sinh_vien' if model.endswith('sinhvien') else 'giang_vien')
                assert person.email==person.user_id.partner_id.email
        for topic in self.env['quanly.detai'].search([]):
            student,teacher,source = topic.sinh_vien_id,topic.giang_vien_huong_dan_id,topic.ngan_hang_de_tai_id
            assert topic.dang_ky_id.sinh_vien_id==student and topic.dang_ky_id.dot_do_an_id==topic.dot_do_an_id
            assert student.chuyen_nganh_id==teacher.chuyen_nganh_id==source.chuyen_nganh_id
            assert source.dot_do_an_id==topic.dot_do_an_id and source.trang_thai=='da_chon'
            if source.loai_de_tai=='gv_de_xuat': assert teacher==source.giang_vien_de_xuat_id
            if source.loai_de_tai=='sv_de_xuat': assert student==source.sinh_vien_de_xuat_id
            if topic.hoi_dong_id:
                assert topic.hoi_dong_id.dot_do_an_id==topic.dot_do_an_id
                assert topic.hoi_dong_id.chuyen_nganh_id==student.chuyen_nganh_id
                assert teacher not in topic.hoi_dong_id.thanh_vien_ids.giang_vien_id
            if topic.trang_thai in ('da_bao_ve','da_luu_chieu'):
                assert topic.da_khoa_diem and topic.diem_gvhd_da_nhap
                assert len(topic.phieu_cham_diem_ids)==3 and all(p.trang_thai=='da_cham' for p in topic.phieu_cham_diem_ids)
                expected_total = round((topic.diem_gvhd*topic.dot_do_an_id.trong_so_gvhd+topic.diem_bao_cao_tb*topic.dot_do_an_id.trong_so_bao_cao+topic.diem_do_an_tb*topic.dot_do_an_id.trong_so_do_an)/100,2)
                assert abs(topic.diem_tong_ket-expected_total)<.001
                assert topic.xep_loai!='chua_du_diem'
            else:
                assert not topic.da_khoa_diem and topic.diem_tong_ket==topic.diem_bao_cao_tb==topic.diem_do_an_tb==0
                assert topic.xep_loai=='chua_du_diem'
        for code in MAJORS:
            assert self.env['quanly.dangky'].search_count([('sinh_vien_id','=',self.students[code][13].id)])==2
            for index in (20,21,22): assert not self.env['quanly.dangky'].search_count([('sinh_vien_id','=',self.students[code][index].id)])
            assert not self.students[code][22].user_id.active
            for teacher in self.teachers[code]:
                assert self.env['quanly.detai'].search_count([('giang_vien_huong_dan_id','=',teacher.id)])<=teacher.han_muc_huong_dan
        for report in self.env['quanly.baocao'].search([]):
            assert report.dot_bao_cao_id.dot_do_an_id==report.de_tai_id.dot_do_an_id
            assert report.ngay_nop.date()>=report.de_tai_id.dot_do_an_id.ngay_bat_dau
            reader = PdfReader(io.BytesIO(base64.b64decode(report.file_bao_cao)))
            assert len(reader.pages)>=1 and report.de_tai_id.ma_de_tai in ''.join(p.extract_text() or '' for p in reader.pages)
        for image in self.env['quanly.hinhanhdetai'].search([]):
            img = Image.open(io.BytesIO(base64.b64decode(image.hinh_anh)))
            assert img.size==(1200,720)
            img.verify()
        for notice in self.env['quanly.thongbao'].search([]):
            assert notice.nguoi_nhan_ids
            if notice.loai_thong_bao=='chinh_thuc':
                assert notice.nguoi_gui_id==self.admin
                required = notice.dot_do_an_id.dang_ky_ids.sinh_vien_id.user_id.filtered('active')
                assert set(required.ids)<=set(notice.nguoi_nhan_ids.nguoi_nhan_id.ids)
            else:
                report=notice.bao_cao_id
                student,guide=report.de_tai_id.sinh_vien_id.user_id,report.de_tai_id.giang_vien_huong_dan_id.user_id
                assert notice.nguoi_gui_id in (student,guide)
                assert notice.nguoi_nhan_ids.nguoi_nhan_id==(guide if notice.nguoi_gui_id==student else student)
        for message in self.env['quanly.tinnhan'].search([]):
            assert message.nguoi_gui_id in (message.de_tai_id.sinh_vien_id.user_id,message.de_tai_id.giang_vien_huong_dan_id.user_id)
        assert self.topics['defense','KTPM',5].diem_tong_ket==9.39
        assert self.topics['defense','KTPM',8].xep_loai=='khong_dat'
        assert not self.topics['defense','KHMT',7].diem_gvhd_da_nhap
        assert all(p.trang_thai=='da_cham' for p in self.topics['defense','KHMT',7].phieu_cham_diem_ids)
        assert self.env['quanly.detai'].search_count([('trang_thai','=','da_luu_chieu')])==13
        assert self.env['quanly.phieuchamdiem'].search_count([('trang_thai','=','da_cham')])==55
        manifest = {'version':VERSION,'database':self.env.cr.dbname,'counts':counts,'batches':{k:{'id':b.id,'code':b.ma_dot,'name':b.ten_dot,'state':b.trang_thai,'students':len(b.dang_ky_ids)} for k,b in self.batches.items()},'accounts':{'admin':self.admin.login,'selection_student':self.students['KTPM'][13].ma_sv,'personal_pending_student':self.students['KTPM'][15].ma_sv,'progress_student':self.students['KTPM'][9].ma_sv,'teacher':'GV003','computer_science_teacher':'GV005'}}
        print('VALIDATED:',json.dumps(manifest,ensure_ascii=False),flush=True)
        return manifest


def run(env, expected_database, commit=False):
    """Explicit destructive maintenance; call only after a verified backup."""
    admin_id = env.ref('base.user_admin').id
    env.cr.execute('SELECT login,password,active FROM res_users WHERE id=%s',(admin_id,))
    admin_before = env.cr.fetchone()
    try:
        dataset = Dataset(env,expected_database)
        dataset.build()
        manifest = dataset.validate()
        env.cr.execute('SELECT login,password,active FROM res_users WHERE id=%s',(admin_id,))
        assert env.cr.fetchone()==admin_before,'Admin credentials changed unexpectedly'
        dataset.env['ir.config_parameter'].set_param('quanly_datn.test_dataset_version',VERSION)
        dataset.env['ir.config_parameter'].set_param('quanly_datn.test_dataset_manifest',json.dumps(manifest,ensure_ascii=False))
        if commit:
            env.cr.commit()
            print('COMMITTED:',expected_database,flush=True)
        else:
            env.cr.rollback()
            print('DRY RUN: rolled back all business changes',flush=True)
        return manifest
    except Exception:
        env.cr.rollback()
        print('FAILED: rolled back all business changes',flush=True)
        raise
