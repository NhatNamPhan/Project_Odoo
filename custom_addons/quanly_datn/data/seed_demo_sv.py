# -*- coding: utf-8 -*-
"""Nạp danh sách sinh viên thật và dựng 3 đợt demo. Chạy trong Odoo shell."""
from base64 import b64encode
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from io import BytesIO
from unittest.mock import patch

from odoo import fields
from odoo.addons.quanly_datn.models.rubric import COUNCIL, REVIEW
from openpyxl import load_workbook
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas


PASSWORD = 'Datn@2026'
FAIL_CODE = '22115053122103'
TZ = timedelta(hours=7)
NOW = datetime.utcnow().replace(microsecond=0)
ADMIN = env.ref('base.user_admin')

SV_22T1 = [
    ('22115053122103', 'Trần Văn Bình'),
    ('22115053122105', 'Đoàn Cao Cường'),
    ('22115053122107', 'Nguyễn Văn Thế Đỉnh'),
    ('22115053122109', 'Đặng Ngọc Dũng'),
    ('22115053122112', 'Lê Ngọc Hải'),
    ('22115053122113', 'Trần Công Hiếu'),
    ('22115053122114', 'Nguyễn Thị Hiếu'),
    ('22115053122115', 'Phạm Thanh Hiếu'),
    ('22115053122117', 'Phạm Lê Văn Huy'),
    ('22115053122118', 'Nguyễn Vũ Khanh'),
    ('22115053122119', 'Đỗ Hùng Quốc Khánh'),
    ('22115053122121', 'Lê Nguyễn Thành Linh'),
    ('22115053122123', 'Đặng Thanh Mai'),
    ('22115053122124', 'Nguyễn Thị Bích Ngọc'),
    ('22115053122125', 'Phạm Thị Thu Nguyệt'),
    ('22115053122127', 'Phan Minh Nhật'),
    ('22115053122128', 'Lưu Ngọc Yến Như'),
    ('22115053122133', 'Võ Mạnh Quang'),
    ('22115053122135', 'Trần Đình Quý'),
    ('22115053122139', 'Nguyễn Lê Anh Thơ'),
    ('22115053122140', 'Trần Nguyễn Nhật Thông'),
    ('22115053122143', 'Phùng Văn Trọng'),
    ('22115053122146', 'Nguyễn Ngọc Tuấn'),
    ('22115053122148', 'Nguyễn Văn Viên'),
    ('22115053122149', 'Trần Đình Việt'),
    ('22115053122151', 'Trần Huỳnh Vũ'),
]
SV_22T2 = [
    ('22115053122202', 'Đỗ Thành Bảo'),
    ('22115053122203', 'Nguyễn Đức Chinh'),
    ('22115053122206', 'Lê Duy'),
    ('22115053122208', 'Nguyễn Văn Hải'),
    ('22115053122209', 'Đào Hoàng Minh Hằng'),
    ('22115053122210', 'Lê Hòa'),
    ('22115053122211', 'Trần Võ Đình Hoàng'),
    ('22115053122213', 'Nguyễn Anh Hoàng'),
    ('22115053122214', 'Nguyễn Xuân Hoàng'),
]
CATALOG = """
Quản lý mượn thiết bị phòng thực hành|Đặt trước thiết bị theo ca, bàn giao bằng mã QR và tổng hợp các lượt trả trễ theo phòng.|SinhVien LuotMuon ThietBi
Đặt lịch tư vấn học tập trực tuyến|Ghép sinh viên với cố vấn theo lịch trống, nhắc lịch và lưu nội dung buổi tư vấn.|SinhVien LichHen CoVan
Theo dõi bảo trì thang máy trong khuôn viên trường|Lập kế hoạch kiểm tra, phân công kỹ thuật viên và thống kê thời gian ngừng hoạt động.|ThangMay PhieuBaoTri KyThuatVien
Cổng đăng ký tham gia hoạt động tình nguyện|Giới hạn chỉ tiêu theo chương trình, xác nhận tham gia và tổng hợp số giờ tình nguyện.|SinhVien DangKy ChuongTrinh
Tra cứu và đặt chỗ tự học tại thư viện|Hiển thị sơ đồ chỗ ngồi theo tầng, giữ chỗ theo khung giờ và hủy chỗ quá hạn.|BanDoc DatCho ChoNgoi
Điều phối giao hàng cho cửa hàng nông sản|Phân chuyến theo khu vực, cập nhật trạng thái giao và đối soát phí vận chuyển.|TaiXe ChuyenGiao DonHang
Quản lý phản ánh hạ tầng đô thị trên bản đồ|Tiếp nhận vị trí hư hỏng, chuyển đơn vị phụ trách và theo dõi kết quả xử lý.|NguoiDan PhanAnh KhuVuc
Dự báo nhu cầu nguyên liệu cho căn tin|Tổng hợp định lượng nguyên liệu theo món, dự báo lượng dùng và so sánh sai số theo tuần.|MonAn DinhLuong NguyenLieu
Nền tảng kết nối sinh viên với doanh nghiệp thực tập|Lọc vị trí theo kỹ năng, quản lý hồ sơ ứng tuyển và đặt lịch phỏng vấn.|SinhVien UngTuyen ViTri
Ứng dụng ghi nhận lượng điện tiêu thụ tại ký túc xá|Nhập chỉ số theo phòng, kiểm tra mức tăng bất thường và lập bảng chi phí từng tháng.|Phong ChiSoDien KyGhi
Xây dựng kho học liệu mở theo học phần|Quản lý phiên bản tài liệu, phân loại theo môn và duyệt yêu cầu chia sẻ của tác giả.|TacGia HocLieu HocPhan
Hệ thống quản lý sân thể thao theo khung giờ|Kiểm tra lịch trống, giữ sân trong thời gian xác nhận và tổng hợp tỷ lệ sử dụng.|KhachHang PhieuDat San
Quản lý kho linh kiện cho xưởng điện tử|Ghi nhận nhập xuất theo lô, cảnh báo mức tồn tối thiểu và đối chiếu số lượng khi kiểm kê.|LinhKien BienDong Kho
Theo dõi lịch chăm sóc cây xanh trong trường|Lập lịch tưới, gán nhân viên theo tuyến và ghi nhận tình trạng từng cây.|NhanVien NhatKy CayXanh
Số hóa quy trình đăng ký cấp giấy xác nhận sinh viên|Chọn loại giấy, theo dõi tiến độ xử lý và hẹn ngày trả kết quả tại phòng đào tạo.|SinhVien YeuCau LoaiGiay
Quản lý đồ thất lạc trong khuôn viên trường|Đăng tin theo địa điểm, lọc mô tả tương đồng và ghi nhận quá trình trao trả.|NguoiDung TinDang DiaDiem
Hệ thống đặt vé tham quan bảo tàng theo đoàn|Phân bổ lượt tham quan, kiểm soát sức chứa phòng và xuất phiếu xác nhận cho trưởng đoàn.|DoanKhach DatVe SuatThamQuan
Sổ tay theo dõi tiến độ thực tập doanh nghiệp|Ghi nhật ký tuần, cho phép người hướng dẫn phản hồi và tổng hợp báo cáo cuối kỳ.|ThucTapSinh NhatKy TuanThucTap
Theo dõi phân loại rác tại các điểm thu gom|Ghi khối lượng theo nhóm vật liệu, so sánh các điểm thu gom và lập báo cáo tháng.|DiemThu LuotCan VatLieu
Gợi ý tuyến xe buýt đến trường theo giờ học|Tìm chuyến phù hợp với giờ vào lớp, tính thời gian chờ và hiển thị các điểm chuyển tuyến.|TuyenXe LuotDung TramXe
Cổng phản hồi chất lượng dịch vụ thư viện|Thu nhận ý kiến theo dịch vụ, ẩn danh khi thống kê và theo dõi thời gian phản hồi.|BanDoc DanhGia DichVu
Ứng dụng quản lý câu lạc bộ học thuật|Xét đơn tham gia, phân công nhóm phụ trách và thống kê số buổi sinh hoạt.|SinhVien ThanhVien CauLacBo
Hệ thống đặt lịch sử dụng phòng thí nghiệm|Kiểm soát xung đột lịch, ghi nhận mục đích sử dụng và lịch sử bàn giao phòng.|GiangVien DatPhong PhongThiNghiem
Quản lý đơn hàng cho hợp tác xã trồng rau|Theo dõi đơn theo mùa vụ, phân bổ số lượng thu hoạch và lập phiếu giao hàng.|KhachHang DonHang MuaVu
Ứng dụng ôn từ vựng tiếng Anh theo lịch lặp lại|Xếp lịch ôn theo độ chính xác, theo dõi tiến độ và gợi ý nhóm từ cần luyện thêm.|NguoiHoc LuotOn TuVung
Tìm kiếm học bổng theo điều kiện hồ sơ|Đối chiếu tiêu chí học bổng, lưu nguyện vọng và thông báo hồ sơ còn thiếu.|SinhVien HoSo HocBong
Quản lý suất ăn bán trú theo thực đơn tuần|Đăng ký suất ăn, ghi nhận thay đổi trước giờ chốt và tổng hợp nguyên liệu mỗi ngày.|HocSinh DangKyAn ThucDon
Hệ thống điều phối đặt xe nội bộ cho doanh nghiệp|Tiếp nhận yêu cầu công tác, chọn xe phù hợp và theo dõi chi phí từng chuyến.|NhanVien ChuyenDi Xe
Theo dõi chất lượng không khí tại phòng học|Tổng hợp dữ liệu cảm biến theo giờ, kiểm tra dữ liệu thiếu và trực quan hóa theo phòng.|CamBien MauDo Phong
Cổng đăng ký đề xuất sáng kiến của sinh viên|Nhận sáng kiến, phân công người đánh giá và gửi phản hồi theo từng vòng xét duyệt.|SinhVien SangKien LinhVuc
Nền tảng chia sẻ giáo trình đã qua sử dụng|Đăng thông tin giáo trình, đặt lịch trao đổi và xác nhận giao nhận tại trường.|NguoiDung RaoSach GiaoTrinh
Quản lý hàng chờ tại bộ phận một cửa|Nhận số thứ tự theo dịch vụ, điều phối quầy và thống kê thời gian chờ trung bình.|DichVu LuotPhucVu Quay
Đăng ký tham dự hội thảo khoa học bằng mã QR|Đăng ký theo phiên báo cáo, quét vé một lần và tổng hợp danh sách tham dự.|DaiBieu DangKy Phien
Quản lý mượn dụng cụ cho đội thể thao|Lập phiếu mượn, xác nhận tình trạng dụng cụ trước và sau buổi tập, theo dõi mất mát.|VanDongVien PhieuMuon DungCu
Bản đồ số các điểm tiếp cận cho xe lăn trong trường|Ghi nhận lối đi, đánh giá điều kiện tiếp cận và tìm đường giữa các tòa nhà.|NguoiDung DanhGia LoiDi
Phân loại yêu cầu hỗ trợ kỹ thuật của sinh viên|So sánh các phương pháp phân loại văn bản, chuyển yêu cầu theo nhóm và đo độ chính xác.|SinhVien YeuCau NhomHoTro
Xây dựng sổ tay du lịch Đà Nẵng theo ngân sách|Chọn địa điểm, ước tính chi phí và điều chỉnh lịch trình theo số ngày lưu trú.|LichTrinh DiemDung DiaDiem
Lập kế hoạch học nhóm theo lịch rảnh của sinh viên|Tìm khoảng thời gian chung, bình chọn địa điểm và nhắc lịch trước buổi học.|SinhVien BinhChon BuoiHoc
Quản lý đăng ký gian hàng tại hội chợ sinh viên|Tiếp nhận yêu cầu, xếp vị trí theo khu vực và kiểm tra trùng lịch sử dụng gian hàng.|CauLacBo DangKy GianHang
Theo dõi chi tiêu chung của nhóm sinh viên ở trọ|Ghi khoản chi theo người trả, chia theo thời gian ở thực tế và đối soát số dư cuối tháng.|ThanhVien KhoanChi NhomTro
""".strip().splitlines()
TOPICS = [text.split('|') for text in CATALOG]
MILESTONES = [
    ('ERD và tệp cơ sở dữ liệu',
     '<p>Nộp sơ đồ thực thể và liên kết đã được GVHD duyệt.</p>'),
    ('Bản chạy thử và kết quả kiểm thử',
     '<p>Trình bày luồng chính, dữ liệu kiểm thử và các lỗi còn tồn tại.</p>'),
    ('Quyển báo cáo cuối kỳ',
     '<p>Nộp PDF có mục lục, mô hình dữ liệu, kết quả triển khai và đánh giá.</p>'),
]
PASS_MARKS = (8, 16, 17, 9, 8, 8, 17)
FAIL_MARKS = (4, 8, 8, 4, 4, 4, 8)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def model(name, actor=ADMIN):
    return env['quanly.' + name].with_user(actor).with_context(tz='Asia/Ho_Chi_Minh')


def utc(day, hour=9, minute=0):
    return datetime.fromisoformat(day).replace(hour=hour, minute=minute) - TZ


@contextmanager
def event(at):
    require(at <= NOW, 'Thời điểm mô phỏng vượt quá hiện tại: %s > %s' % (at, NOW))
    with patch.object(fields.Datetime, 'now', staticmethod(lambda: at)), \
            patch.object(model('thongbao')._fields['ngay_tao'], 'default', lambda records: at), \
            patch.object(model('dangky')._fields['ngay_dang_ky'], 'default', lambda records: (at + TZ).date()):
        yield


def birth(code):
    n = int(code[-5:])
    return date(2004, (n % 12) + 1, (n % 27) + 1)


def excel_file(rows):
    template = '/mnt/extra-addons/quanly_datn/static/templates/danh_sach_sinh_vien.xlsx'
    wb = load_workbook(template)
    sheet = wb.active
    for i, (code, name, classroom) in enumerate(rows, 1):
        values = [code, name, birth(code).strftime('%d/%m/%Y'), classroom, code + '@sv.ute.udn.vn']
        for offset, value in enumerate(values, 2):
            sheet.cell(7 + i, offset, value)
    stream = BytesIO()
    wb.save(stream)
    return b64encode(stream.getvalue()).decode()


def enroll(batch, rows, tbm, expected_new):
    payload = excel_file(rows)
    plan = batch.with_user(tbm.user_id).preview_students(payload, 'danh-sach.xlsx', course='5505323')
    require(not plan['counts']['loi'], str(plan['counts']))
    result = batch.with_user(tbm.user_id).import_students(
        payload, 'danh-sach.xlsx', '', plan['digest'], PASSWORD, '5505323')
    require(result['created'] == expected_new and result['added'] == len(rows), result)
    roster = {}
    for i, (code, _name, classroom) in enumerate(rows, 1):
        row = batch.dang_ky_ids.filtered(lambda item, c=code: item.sinh_vien_id.ma_sv == c)
        row.ensure_one()
        sv = row.sinh_vien_id
        require(sv.lop_sinh_hoat_id.ma_lop == classroom, code)
        sv.user_id.sudo().write({'tz': 'Asia/Ho_Chi_Minh', 'lang': ADMIN.lang})
        roster[i] = row
    return roster


def init_fonts():
    for name, suffix in [('Body', ''), ('Bold', '-Bold')]:
        pdfmetrics.registerFont(TTFont(name, '/usr/share/fonts/truetype/dejavu/DejaVuSans' + suffix + '.ttf'))


def report_pdf(topic, spec, stage, when, version=1):
    title, summary, entities = spec
    a, b, c = entities.split()
    stream = BytesIO()
    doc = Canvas(stream, pagesize=(595, 842), pageCompression=1)
    sv, gv = topic.sinh_vien_id, topic.giang_vien_huong_dan_id
    labels = ['Sơ đồ thực thể - liên kết', 'Báo cáo chạy thử', 'Tóm tắt quyển báo cáo', 'Bản chỉnh sửa sau bảo vệ']
    ink, teal, grey = '#132E45', '#00695D', '#465D72'

    def line(x, y, text, size=11, weight='Body', color=ink):
        doc.setFillColor(HexColor(color))
        doc.setFont(weight, size)
        doc.drawString(x, y, text)

    def block(y, text):
        for part in simpleSplit(text, 'Body', 11, 504):
            line(44, y, part, 11, 'Body', grey)
            y -= 18
        return y

    doc.setFillColor(HexColor(teal))
    doc.rect(0, 837, 595, 5, fill=1, stroke=0)
    line(44, 792, 'KHOA CÔNG NGHỆ SỐ    /    ĐỒ ÁN TỐT NGHIỆP', 10, 'Bold', teal)
    line(44, 752, labels[stage], 23, 'Bold')
    y = 716
    for part in simpleSplit(title, 'Bold', 15, 505):
        line(44, y, part, 15, 'Bold', teal)
        y -= 22
    line(44, 640, sv.ho_ten, 12, 'Bold')
    line(44, 619, sv.ma_sv + '    /    ' + sv.lop_sinh_hoat_id.ma_lop, 10)
    line(44, 599, 'GVHD     ' + gv.ho_ten, 10)
    line(44, 550, 'Phạm vi thực hiện', 13, 'Bold', teal)
    block(526, summary)
    line(44, 460, 'Mô hình dữ liệu: %s 1:N %s N:1 %s' % (a, b, c), 13, 'Bold', teal)
    line(44, 220, ['Kiểm tra ràng buộc', 'Kết quả kiểm thử', 'Kết quả và giới hạn', 'Nội dung đã chỉnh sửa'][stage], 13, 'Bold', teal)
    block(193, 'Tài liệu mô phỏng phục vụ demo đồ án. Đối chiếu dữ liệu trước và sau thao tác.')
    doc.showPage()
    doc.save()
    return b64encode(stream.getvalue())


def submit(topic, spec, stage, period, at):
    sv, guide = topic.sinh_vien_id, topic.giang_vien_huong_dan_id
    pdf = report_pdf(topic, spec, stage, at)
    prefix = ['ERD', 'Chay-thu', 'Quyen-bao-cao'][stage]
    name = '%s-%s-v1.pdf' % (prefix, sv.ma_sv)
    with event(at):
        draft = model('baocao', sv.user_id).create({
            'de_tai_id': topic.id, 'dot_bao_cao_id': period.id,
            'ten_tep': name, 'file_bao_cao': pdf,
        })
        if stage == 0:
            a, b, c = spec[2].split()
            sql = '-- PostgreSQL minh họa / %s\nCREATE TABLE "%s" (id INTEGER PRIMARY KEY);\nCREATE TABLE "%s" (id INTEGER PRIMARY KEY);\nCREATE TABLE "%s" (id INTEGER PRIMARY KEY, "id%s" INTEGER, "id%s" INTEGER);\n' % (sv.ma_sv, a, c, b, a, c)
            files = env['ir.attachment'].with_user(sv.user_id).create([
                {'res_model': draft._name, 'res_id': draft.id, 'name': n, 'datas': content}
                for n, content in [(name, pdf), ('ERD-%s.sql' % sv.ma_sv, b64encode(sql.encode()))]
            ])
            draft.write({'file_bao_cao': False, 'tep_ids': [(6, 0, files.ids)]})
        draft.action_nop_bao_cao()
    reviewer = draft.with_user(ADMIN if stage == 0 else guide.user_id)
    if stage == 0:
        with event(at + timedelta(hours=1)):
            reviewer.action_receive()
    with event(at + timedelta(hours=2)):
        reviewer.write({'phan_hoi_gvhd': 'Đủ yêu cầu, được nghiệm thu mốc này.'})
        reviewer.action_dat()
    return draft


def assign_topics(batch, roster, bank, guides, tbm, start):
    proposals = {}
    for idx, (title, description, _entities) in enumerate(bank, 1):
        gv = guides[idx - 1]
        with event(start + timedelta(days=1, minutes=idx * 7)):
            proposal = model('nganhangdetai', gv.user_id).create({
                'dot_do_an_id': batch.id, 'ten_de_tai': title, 'mo_ta': description,
            }).with_user(tbm.user_id)
        require(proposal.trang_thai == 'da_duyet', 'Đề tài GV phải vào ngân hàng ngay')
        proposals[idx] = proposal
    with event(start + timedelta(days=3)):
        batch.with_user(tbm.user_id).action_mo_dang_ky()
    for i, row in roster.items():
        with event(start + timedelta(days=3, hours=2, minutes=i * 9)):
            proposals[i].with_user(row.sinh_vien_id.user_id).action_chon_de_tai()
    return proposals


def make_reports(batch, roster, bank, times, tbm):
    with event(utc(times[0][0], 14)):
        periods = []
        for stage, (label, detail) in enumerate(MILESTONES):
            start, due = times[stage]
            periods.append(model('dotbaocao', tbm.user_id).create({
                'dot_do_an_id': batch.id, 'ten_dot_bao_cao': label, 'noi_dung_yeu_cau': detail,
                'can_cung': stage == 0, 'nguoi_duyet': 'admin' if stage == 0 else 'gvhd',
                'ngay_mo': utc(start, 7), 'han_nop': due, 'han_nop_luc': utc(due, 23, 59),
                'ngay_dong': utc(due, 23, 59) + timedelta(days=3), 'nop_muon': True,
                'la_ban_cuoi': stage == 2, 'thu_tu': stage + 1,
            }))
    topics = {}
    for i, row in roster.items():
        topic = row.de_tai_ids
        topic.ensure_one()
        topics[i] = topic
        for stage, period in enumerate(periods):
            submit(topic, bank[i - 1], stage, period, utc(times[stage][1], 8 + i % 5, i * 3 % 60))
        sv, gv = topic.sinh_vien_id.user_id, topic.giang_vien_huong_dan_id.user_id
        with event(utc(times[2][1], 15, i % 60)):
            topic.with_user(sv).action_gui_xac_nhan_bao_ve()
        with event(utc(times[2][1], 16, i % 60)):
            guided = topic.with_user(gv)
            score = 3.8 if topic.sinh_vien_id.ma_sv == FAIL_CODE else 8.0 + (i % 10) / 10
            guided.write({
                'diem_gvhd': score,
                'nhan_xet_tong_ket': 'Đủ điều kiện bảo vệ.' if score >= 5 else 'Sản phẩm còn thiếu, điểm hướng dẫn dưới trung bình.',
            })
            guided.action_xac_nhan_bao_ve()
    return topics


def grade_topic(topic, members, staff, bank_row, start, fail=False):
    for j, code in enumerate(members):
        member = staff[code]
        sheet = topic.phieu_cham_diem_ids.filtered(
            lambda p: p.hoi_dong_giang_vien_id.user_id == member.user_id)
        marks = list(FAIL_MARKS if fail else PASS_MARKS)
        marks[1] += [-1, 1, 0][j % 3]
        if not fail:
            marks[2] -= int(topic.sinh_vien_id.ma_sv[-2:]) % 5
            marks[6] -= (j + int(topic.sinh_vien_id.ma_sv[-1])) % 4
        with event(start + timedelta(minutes=20 + j)):
            criteria = dict(zip(COUNCIL, map(str, marks)))
            note = 'Nhận xét hội đồng cho ' + bank_row[2].split()[1] + '.'
            if member._name == 'quanly.doanhnghiep':
                model('workspace', member.user_id).grade_guest(sheet.id, criteria, note)
            else:
                paper = sheet.with_user(member.user_id)
                paper.write(dict(criteria, nhan_xet=note))
                paper.action_xac_nhan_diem()
    secretary = staff[members[1]].user_id
    target = 3.9 if fail else round(7.1 + (int(topic.sinh_vien_id.ma_sv[-3:]) % 20) / 10, 1)
    with event(start + timedelta(minutes=28)):
        rec = topic.with_user(secretary)
        rec.write({'bien_ban':'Hội đồng đã nhận xét sản phẩm.'})
        sheet = topic.phieu_pb_ids.with_user(topic.gvpb_id.user_id)
        marks = [4, 8, 12, 4, 7, 4] if fail else [9,18,int(round(target*10))-63,9,18,9]
        sheet.write(dict(zip(REVIEW,map(str,marks))))
        sheet.action_confirm()


def make_council(batch, topics, members, students, day, room, staff, tbm, ldk, start_hour=8):
    start = utc(day, start_hour)
    end = utc(day, start_hour + 4)
    with event(start - timedelta(days=2)):
        entries = [(0, 0, {('doanh_nghiep_id' if staff[code]._name=='quanly.doanhnghiep' else 'giang_vien_id'): staff[code].id, 'vai_tro': role})
                   for code, role in zip(members, ['chu_tich', 'thu_ky'] + ['uy_vien'] * (len(members) - 2))]
        council = model('hoidong', tbm.user_id).create({
            'dot_do_an_id': batch.id,
            'ten_hoi_dong': 'Hội đồng · %s · %s' % (room, day),
            'thoi_gian_bao_ve': start, 'ket_thuc': end, 'dia_diem': 'Phòng ' + room,
            'thanh_vien_ids': entries,
        })
        council.add_topics([topics[i].id for i in students])
        for slot, i in enumerate(students):
            topics[i].write({'defense_slot': start + timedelta(minutes=25 * slot)})
        council.action_assign_reviewers()
        council.with_user(ldk.user_id).action_chot_lich()
    return council, start


def seed():
    require(not model('sinhvien').sudo().search_count([]), 'Database đã có sinh viên, không nạp đè.')
    tbm = model('giangvien').sudo().search([('ma_gv', '=', 'GV007')])
    ldk = model('giangvien').sudo().search([('ma_gv', '=', 'GV001')])
    tbm.ensure_one()
    ldk.ensure_one()
    staff = {gv.ma_gv: gv for gv in model('giangvien').sudo().search([])}
    require(len(staff) == 10, 'Cần đúng 10 giảng viên hiện có')
    init_fonts()
    major = model('chuyennganh').search([('ma_chuyen_nganh', '=', 'CNTT')])
    major.ensure_one()
    years = model('namhoc')
    y25 = years.search([('nam_bat_dau', '=', 2025)], limit=1) or years.create({'nam_bat_dau': 2025})
    y26 = years.search([('nam_bat_dau', '=', 2026)], limit=1) or years.create({'nam_bat_dau': 2026})
    for label in ('22T1', '22T2'):
        model('lopsinhhoat').create({
            'ma_lop': label, 'ten_lop': label, 'nien_khoa': '2022 - 2026', 'chuyen_nganh_id': major.id,
        })
    empty = model('dotdoan', tbm.user_id).search([('dang_ky_ids', '=', False)])
    empty.unlink()

    done_students = [(code, name, '22T1') for code, name in SV_22T1[:10]]
    defend_students = [(code, name, '22T1') for code, name in SV_22T1[10:]]
    prep_students = [(FAIL_CODE, 'Trần Văn Bình', '22T1')] + [(code, name, '22T2') for code, name in SV_22T2]
    done_guides = [staff['GV00%s' % ((i % 5) + 1)] for i in range(10)]
    defend_guides = [staff['GV00%s' % ((i % 4) + 4)] for i in range(16)]
    prep_guides = list(staff.values())

    with event(utc('2026-07-01')):
        done = model('dotdoan', tbm.user_id).create({
            'hoc_ky': 'he', 'nam_hoc_id': y25.id,
            'ngay_bat_dau': '2026-07-01', 'han_dang_ky': utc('2026-07-15', 23, 59),
            'ngay_bat_dau_bao_ve': '2026-11-10', 'ngay_ket_thuc_bao_ve': '2026-11-11',
        })
        model('giangviendotdoan', tbm.user_id).create([
            {'dot_do_an_id': done.id, 'giang_vien_id': gv.id, 'han_muc': 5} for gv in staff.values()
        ])
        done_roster = enroll(done, done_students, tbm, 10)
    done_bank = TOPICS[:10]
    assign_topics(done, done_roster, done_bank, done_guides, tbm, utc('2026-07-01'))
    with event(utc('2026-07-18')):
        done.with_user(tbm.user_id).action_bat_dau_thuc_hien()
    done_topics = make_reports(done, done_roster, done_bank, [
        ('2026-08-10', '2026-09-10'), ('2026-09-20', '2026-10-20'), ('2026-10-25', '2026-11-05'),
    ], tbm)
    council_done, start_done = make_council(
        done, done_topics, ['GV006', 'GV007', 'GV008'], range(1, 11),
        '2026-11-10', 'A203', staff, tbm, ldk)
    with event(utc('2026-11-10', 7, 30)):
        done.with_user(tbm.user_id).action_bat_dau_bao_ve()
        council_done.with_user(tbm.user_id).action_bat_dau_cham()
    for i in range(1, 11):
        grade_topic(done_topics[i], ['GV006', 'GV007', 'GV008'], staff, done_bank[i - 1],
                    done_topics[i].defense_slot, fail=done_topics[i].sinh_vien_id.ma_sv == FAIL_CODE)
    with event(utc('2026-11-10', 12, 10)):
        council_done.with_user(staff['GV006'].user_id).action_chair_complete()
        council_done.with_user(ldk.user_id).action_hoan_thanh()
    for i in range(1, 11):
        topic = done_topics[i]
        if topic.sinh_vien_id.ma_sv == FAIL_CODE:
            continue
        at = utc('2026-11-11', 9, i)
        with event(at):
            topic.with_user(topic.sinh_vien_id.user_id).write({
                'ten_luu_chieu': 'Luu-chieu-%s.pdf' % topic.sinh_vien_id.ma_sv,
                'bao_cao_luu_chieu': report_pdf(topic, done_bank[i - 1], 3, at, 2),
            })
        with event(at + timedelta(minutes=20)):
            topic.with_user(topic.giang_vien_huong_dan_id.user_id).action_review_archive()
        with event(at + timedelta(minutes=40)):
            topic.with_user(ADMIN).action_luu_chieu()
    with event(utc('2026-11-12', 10)):
        done.with_user(tbm.user_id).action_archive_phase()
        done.with_user(ldk.user_id).action_ket_thuc()
    print('Đã kết thúc', done.ten_dot, done.ma_dot, flush=True)

    with event(utc('2026-09-01')):
        defending = model('dotdoan', tbm.user_id).create({
            'hoc_ky': '1', 'nam_hoc_id': y26.id,
            'ngay_bat_dau': '2026-09-01', 'han_dang_ky': utc('2026-09-20', 23, 59),
            'ngay_bat_dau_bao_ve': '2026-12-14', 'ngay_ket_thuc_bao_ve': '2026-12-14',
        })
        model('giangviendotdoan', tbm.user_id).create([
            {'dot_do_an_id': defending.id, 'giang_vien_id': gv.id, 'han_muc': 5} for gv in staff.values()
        ])
        def_roster = enroll(defending, defend_students, tbm, 16)
    def_bank = TOPICS[10:26]
    assign_topics(defending, def_roster, def_bank, defend_guides, tbm, utc('2026-09-01'))
    with event(utc('2026-09-22')):
        defending.with_user(tbm.user_id).action_bat_dau_thuc_hien()
    def_topics = make_reports(defending, def_roster, def_bank, [
        ('2026-10-05', '2026-11-05'), ('2026-11-10', '2026-11-30'), ('2026-12-01', '2026-12-10'),
    ], tbm)
    c1, s1 = make_council(defending, def_topics, ['GV001', 'GV002', 'GV003'], range(1, 9),
                          '2026-12-14', 'A205', staff, tbm, ldk, 8)
    guest = model('doanhnghiep').create({
        'ma_dn':'DN001', 'ho_ten':'Nguyễn Minh An', 'don_vi':'Doanh nghiệp phần mềm mẫu',
        'email':'dn001@example.test', 'mat_khau':PASSWORD,
    })
    panel = dict(staff, DN001=guest)
    c2, s2 = make_council(defending, def_topics, ['GV008', 'GV009', 'DN001'], range(9, 17),
                          '2026-12-14', 'A206', panel, tbm, ldk, 13)
    with event(utc('2026-12-14', 7, 30)):
        defending.with_user(tbm.user_id).action_bat_dau_bao_ve()
        c1.with_user(tbm.user_id).action_bat_dau_cham()
        c2.with_user(tbm.user_id).action_bat_dau_cham()
    for i in range(1, 9):
        grade_topic(def_topics[i], ['GV001', 'GV002', 'GV003'], staff, def_bank[i - 1], def_topics[i].defense_slot)
    with event(utc('2026-12-14', 12, 5)):
        c1.with_user(staff['GV001'].user_id).action_chair_complete()
        c1.with_user(ldk.user_id).action_hoan_thanh()
    for i in range(9, 14):
        grade_topic(def_topics[i], ['GV008', 'GV009', 'DN001'], panel, def_bank[i - 1], def_topics[i].defense_slot)
    print('Đang bảo vệ', defending.ten_dot, defending.ma_dot, flush=True)

    with event(utc('2026-12-14', 9)):
        preparing = model('dotdoan', tbm.user_id).create({
            'hoc_ky': '2', 'nam_hoc_id': y26.id,
            'ngay_bat_dau': '2026-12-21', 'han_dang_ky': utc('2027-01-16', 23, 59),
        })
        model('giangviendotdoan', tbm.user_id).create([
            {'dot_do_an_id': preparing.id, 'giang_vien_id': gv.id, 'han_muc': 5} for gv in staff.values()
        ])
        prep_roster = enroll(preparing, prep_students, tbm, 9)
    for idx, gv in enumerate(prep_guides, 1):
        title, description, _entities = TOPICS[25 + idx]
        with event(utc('2026-12-14', 10, idx)):
            proposal = model('nganhangdetai', gv.user_id).create({
                'dot_do_an_id': preparing.id, 'ten_de_tai': title, 'mo_ta': description,
            }).with_user(tbm.user_id)
        require(proposal.trang_thai == 'da_duyet', 'Đề tài GV phải vào ngân hàng ngay')
    fail = model('sinhvien').sudo().search([('ma_sv', '=', FAIL_CODE)])
    fail.ensure_one()
    require(fail.ma_sv in preparing.dang_ky_ids.sinh_vien_id.mapped('ma_sv'), 'Chưa đưa SV rớt vào đợt mới')
    print('Chuẩn bị mở', preparing.ten_dot, preparing.ma_dot, 'SV rớt', fail.ho_ten, flush=True)
    env.cr.commit()
    print('COMMITTED 35 sinh viên, mật khẩu chung', PASSWORD, flush=True)
    print('Đăng nhập MSSV hoặc mã GV. SV điểm thấp:', FAIL_CODE, fail.ho_ten, flush=True)


if not globals().get('helpers_only'):
    seed()
