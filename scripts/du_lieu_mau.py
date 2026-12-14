"""Bộ dữ liệu minh họa cho kỳ kiểm thử tháng 12/2026, chạy riêng qua Odoo shell.

Chỉ dùng trên CSDL trống của dự án. Tập lệnh không được nạp khi cài module.
Đặt demo_target bằng đúng tên database trong phiên shell để cho phép ghi.
Thư mục tạm chứa mật khẩu ngẫu nhiên chỉ được tạo khi kiểm tra đã đạt.
"""
from base64 import b64encode
from datetime import date, datetime, timedelta
from io import BytesIO
from pathlib import Path
from secrets import token_urlsafe
from tempfile import mkdtemp
from unittest.mock import patch
from contextlib import contextmanager

from odoo import fields
from odoo.addons.quanly_datn.models.rubric import COUNCIL
from openpyxl import load_workbook
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from PyPDF2 import PdfReader


TEACHERS = [
    'Trần Hải Đăng', 'Nguyễn Thu Phương', 'Lê Minh Quân', 'Võ Hoài An',
    'Phan Nhật Huy', 'Đặng Thanh Hà', 'Bùi Quốc Bảo', 'Huỳnh Khánh Linh',
    'Đỗ Đức Tín', 'Lương Ngọc Mai',
]
STUDENTS = [
    ['Nguyễn Hoàng Nam', 'Trần Khánh Vy', 'Lê Thanh Tùng', 'Võ Thảo Nguyên',
     'Đặng Anh Tuấn', 'Huỳnh Minh Thư', 'Phan Đức Long', 'Đỗ Hồng Nhung',
     'Bùi Quốc Khánh', 'Ngô Gia Hân'],
    ['Lê Phước Thành', 'Nguyễn Hải Yến', 'Trần Anh Dũng', 'Hoàng Thùy Linh',
     'Phạm Minh Khoa', 'Đỗ Ngọc Hân', 'Nguyễn Nhật Minh', 'Võ Tường Vi',
     'Trần Đình Phúc', 'Phan Bảo Trân'],
    ['Nguyễn Minh Anh', 'Phạm Tuấn Kiệt', 'Trần Ngọc Diệp', 'Vũ Hải Sơn',
     'Lê Thị Hồng Nhung', 'Đỗ Quang Hưng', 'Mai Ngọc Châu', 'Huỳnh Thanh Phong',
     'Hồ Kim Chi', 'Nguyễn Gia Bảo'],
]
# Mã lớp, năm nhập học, mã học phần mô phỏng, học kỳ, năm học, lịch theo giờ Việt Nam.
BATCHES = [
    ('22T1', 2022, '1022133.2510.01', 'he', '2025-2026', '2026-07-27', '2026-08-07'),
    ('22T2', 2022, '1022133.2610.02', '1', '2026-2027', '2026-09-21', '2026-10-02'),
    ('23T1', 2023, '1022133.2620.01', '2', '2026-2027', '2026-12-07', '2026-12-28'),
]
# Tên, phạm vi và ba thực thể chính cho từng đồ án. Các thực thể 1 và 3
# cùng có quan hệ một-nhiều với thực thể 2.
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
GUIDES = [
    [6, 7, 8, 9, 10, 1, 2, 3, 4, 5, 8],
    [3, 4, 5, 6, 7, 8, 9, 10, 1, 2, 4],
    [1, 3, 4, 5, 6, 7, 8, 9, 10, 2, 3, 4, 5, 6, 7, 8, 9, 10],
]
TZ = timedelta(hours=7)
NOW = datetime.utcnow().replace(microsecond=0)
KEY = 'quanly_datn.sample.20261214'
ADMIN = env.ref('base.user_admin')
PASSWORDS = {}
ACCOUNTS = []


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def model(name, actor=ADMIN):
    return env['quanly.' + name].with_user(actor).with_context(tz='Asia/Ho_Chi_Minh')


def utc(day, hour=9, minute=0):
    return datetime.fromisoformat(day).replace(hour=hour, minute=minute) - TZ


@contextmanager
def event(at):
    # Replay deadlines and event times inside this private Odoo shell only.
    # Database audit columns continue to show the actual import time.
    require(at <= NOW, 'Thời điểm mô phỏng vượt quá hiện tại')
    with patch.object(fields.Datetime, 'now', staticmethod(lambda: at)), \
         patch.object(model('thongbao')._fields['ngay_tao'], 'default', lambda records: at), \
         patch.object(model('dangky')._fields['ngay_dang_ky'], 'default', lambda records: (at + TZ).date()):
        yield


def remember(login, name, note):
    PASSWORDS[login] = token_urlsafe(14)
    ACCOUNTS.append((login, name, note))
    return PASSWORDS[login]


def student_code(k, i):
    return f'{BATCHES[k][1] % 100:02}11505319{k + 1}{i:03}'


def create_people():
    major = model('chuyennganh').search([('ma_chuyen_nganh', '=', 'CNTT')])
    major.ensure_one()
    for label, year, *_ in BATCHES:
        model('lopsinhhoat').create({'ma_lop': label, 'ten_lop': label, 'nien_khoa': f'{year} - {year+4}',
                                     'chuyen_nganh_id': major.id})
    staff = {}
    roles = ['Admin Khoa, Chủ tịch HĐ 1', 'Admin Bộ môn, Thư ký HĐ 1', 'Ủy viên HĐ 1',
             'GVHD của SV 22T2 số 02', 'GVHD, có đề xuất cần sửa', 'Chủ tịch HĐ 2', 'Thư ký HĐ 2, duyệt lưu chiểu',
             'Ủy viên HĐ 2, duyệt bản chạy thử', 'Ủy viên HĐ 2, duyệt bài nộp lại', 'Ủy viên HĐ 2, còn 2 phiếu trống']
    for i, name in enumerate(TEACHERS, 1):
        code = f'GV{900+i}'
        staff[i] = model('giangvien').create({
            'ma_gv': code, 'ho_ten': name, 'chuyen_nganh_id': major.id,
            'hoc_ham_hoc_vi': 'tien_si' if i in (1, 2, 6, 9) else 'thac_si',
            'email': code.lower() + '@cntt.example.test', 'han_muc_huong_dan': 4,
            'mat_khau_ban_dau': remember(code, name, roles[i-1]),
        })
        staff[i].user_id.sudo().write({'tz': 'Asia/Ho_Chi_Minh', 'lang': ADMIN.lang})
        if i <= 2:
            staff[i].action_toggle_manager()
            require(staff[i].is_datn_admin, 'Thiếu quyền Admin kiêm giảng viên')
    return staff


SCENARIOS = [
    ['Đã công bố điểm, chờ SV nộp lưu chiểu', 'Đã nộp lưu chiểu, chờ GV907 duyệt',
     'GV908 đã duyệt lưu chiểu, chờ Admin xác nhận', 'Đã lưu chiểu', 'Đã lưu chiểu',
     'Đã khóa điểm, chờ công bố HĐ 2', 'Chờ GV906 xác nhận điểm quyển',
     'Chờ GV907 nhập và ghi nhận điểm quyển', 'Thiếu phiếu GV910 và điểm quyển', 'Cả 5 phiếu còn trống'],
    ['Chưa nộp ERD', 'Đã lưu nháp ERD', 'Chờ Admin nhận bản cứng ERD', 'Đã nhận bản cứng, chờ Admin duyệt',
     'GV907 yêu cầu sửa bản chạy thử', 'Chờ GV908 đánh giá bản chạy thử', 'Đã nộp lại lần 2, chờ GV909',
     'Đủ điều kiện gửi yêu cầu bảo vệ', 'Chờ GV901 xét bảo vệ', 'GV902 đã đồng ý bảo vệ'],
    ['Chưa chọn đề tài', 'Đã chọn, có thể đổi đề tài', 'Đề xuất riêng chờ Admin duyệt và chọn GVHD',
     'Đề xuất cần chỉnh sửa rồi gửi lại', 'Đề xuất đã được duyệt, GV910 hướng dẫn',
     'Đã chọn đề tài của GV903', 'Đã chọn đề tài của GV904', 'Chưa chọn, có thể tự đề xuất',
     'Chưa chọn, có thể thử phân tự động sau hạn', 'Chưa chọn đề tài'],
]


def enroll(k, batch):
    template = Path('/mnt/extra-addons/quanly_datn/static/templates/danh_sach_sinh_vien.xlsx')
    wb = load_workbook(template)
    sheet = wb.active
    label, year = BATCHES[k][:2]
    for i, name in enumerate(STUDENTS[k], 1):
        code = student_code(k, i)
        birthday = date(year - 18, (i*5 + k) % 12 + 1, (i*11 + k*3) % 28 + 1)
        row = [code, name, birthday.strftime('%d/%m/%Y'), label, code + '@sv.ute.udn.vn']
        for offset, value in enumerate(row, 2):
            sheet.cell(7+i, offset, value)
    stream = BytesIO()
    wb.save(stream)
    file = b64encode(stream.getvalue()).decode()
    filename = f'Danh_sach_{label}.xlsx'
    plan = batch.preview_students(file, filename)
    require(plan['counts']['moi'] == 10 and not plan['counts']['loi'], str(plan['counts']))
    result = batch.import_students(file, filename, '', plan['digest'], token_urlsafe(24))
    require(result['created'] == result['added'] == 10, 'Sai số lượng sinh viên sau import')
    roster = {}
    for i in range(1, 11):
        code = student_code(k, i)
        row = batch.dang_ky_ids.filtered(lambda item: item.sinh_vien_id.ma_sv == code)
        row.ensure_one()
        sv = row.sinh_vien_id
        require(sv.lop_sinh_hoat_id.ma_lop == label and sv.ngay_sinh.year == year-18, code)
        first_login = k == 2 and i in (1, 8, 9, 10)
        note = SCENARIOS[k][i-1] + (' · Đổi mật khẩu lần đầu' if first_login else '')
        sv.user_id.sudo().write({'password': remember(code, sv.ho_ten, note),
            'datn_initial_password': first_login, 'tz': 'Asia/Ho_Chi_Minh', 'lang': ADMIN.lang})
        roster[i] = row
    return roster


def setup_batch(k, staff):
    label, _, course, term, year, start, end = BATCHES[k]
    init = utc(start)
    attrs = {'ma_hoc_phan':course, 'hoc_ky':term, 'nien_khoa':year, 'ngay_bat_dau':start,
             'han_dang_ky':utc(end,23,59)}
    if k == 0:
        attrs.update(ten_hoc_phan='Đồ án tốt nghiệp · Bảo vệ bổ sung', ngay_bat_dau_bao_ve='2026-12-11',
                     ngay_ket_thuc_bao_ve='2026-12-12')
    elif k == 1:
        attrs.update(ngay_bat_dau_bao_ve='2027-01-15', ngay_ket_thuc_bao_ve='2027-01-16')
    with event(init):
        batch = model('dotdoan').create(attrs)
        model('giangviendotdoan').create([{'dot_do_an_id':batch.id,'giang_vien_id':gv.id,'han_muc':4}
                                           for gv in staff.values()])
        roster = enroll(k, batch)
    bank = TOPICS[(0,11,22)[k]:][:len(GUIDES[k])]
    proposals = {}
    for idx, (title, description, entities) in enumerate(bank, 1):
        gv = staff[GUIDES[k][idx-1]]
        author = gv.user_id
        if (k < 2 and idx == 10) or (k == 2 and idx >= 16):
            continue
        with event(init + timedelta(days=1,minutes=idx*9)):
            proposal = model('nganhangdetai', author).create({
                'dot_do_an_id':batch.id, 'ten_de_tai':title, 'mo_ta':description,
            }).with_user(ADMIN)
        proposals[idx] = proposal
        with event(init + timedelta(days=2,minutes=idx*9)):
            if k == 2 and idx == 13:
                proposal.feedback = 'Bổ sung tiêu chí đánh giá khả năng tiếp cận và phạm vi các tòa nhà khảo sát.'
                proposal.action_request_edit()
            elif k != 2 or idx < 13:
                proposal.action_duyet()
    with event(init + timedelta(days=3)):
        batch.action_mo_dang_ky()
    picks = {2:1, 6:2, 7:3} if k==2 else {i:i for i in range(1,10)}
    for i, idx in picks.items():
        with event(init + timedelta(days=3,hours=2,minutes=i*14)):
            proposals[idx].with_user(roster[i].sinh_vien_id.user_id).action_chon_de_tai()
    for idx, i in ({10:10} if k!=2 else {16:3,17:4,18:5}).items():
        title, description, _ = bank[idx-1]
        gv = staff[GUIDES[k][idx-1]]
        with event(init + timedelta(days=4,minutes=i*11)):
            proposal = model('nganhangdetai',roster[i].sinh_vien_id.user_id).create({
                'dot_do_an_id':batch.id,'ten_de_tai':title, 'mo_ta':description,'wish_id':gv.id,
            }).with_user(ADMIN)
        with event(init + timedelta(days=4,hours=5,minutes=i*7)):
            if k==2 and i==4:
                proposal.feedback = 'Làm rõ cách phân khu, thời gian giữ chỗ và cách xử lý hai đơn trùng vị trí.'
                proposal.action_request_edit()
            elif k!=2 or i==5:
                proposal.guide_id = gv
                proposal.action_duyet()
    if k!=2:
        with event(utc(end) + timedelta(days=3)):
            batch.action_bat_dau_thuc_hien()
    else:
        with event(init + timedelta(days=4,hours=7)):
            model('thongbao').create({'dot_do_an_id':batch.id, 'tieu_de':'Hướng dẫn chọn đề tài học kỳ 2',
              'noi_dung':'<p>Chọn một đề tài còn trống hoặc gửi đề xuất riêng trước 23:59 ngày 28/12/2026. '
                          'Nếu cần sửa đề xuất, xem phản hồi của Admin và gửi lại trước hạn.</p>'})
    print('Đã tạo', batch.ten_dot, label, len(batch.ngan_hang_de_tai_ids), 'đề xuất', flush=True)
    return batch, roster, bank


def init_fonts():
    for name, suffix in [('Body',''),('Bold','-Bold')]:
        pdfmetrics.registerFont(TTFont(name,'/usr/share/fonts/truetype/dejavu/DejaVuSans'+suffix+'.ttf'))


def report_pdf(topic, spec, stage, when, version=1):
    title, summary, entities = spec
    a,b,c = entities.split()
    stream = BytesIO()
    doc = Canvas(stream, pagesize=(595,842), pageCompression=1)
    sv, gv = topic.sinh_vien_id, topic.giang_vien_huong_dan_id
    labels = ['Sơ đồ thực thể - liên kết', 'Báo cáo chạy thử', 'Tóm tắt quyển báo cáo', 'Bản chỉnh sửa sau bảo vệ']
    doc.setTitle(labels[stage] + ' | ' + sv.ma_sv)
    doc.setAuthor('Dữ liệu minh họa ĐATN')
    ink, teal, grey = '#132E45', '#00695D', '#465D72'

    def rect(x,y,w,h,color):
        doc.setFillColor(HexColor(color))
        doc.rect(x,y,w,h,fill=1,stroke=0)

    def line(x,y,text,size=11,weight='Body',color=ink):
        require(x + pdfmetrics.stringWidth(text, weight, size) < 582, text)
        doc.setFillColor(HexColor(color))
        doc.setFont(weight,size)
        doc.drawString(x,y,text)

    def block(y,text):
        for part in simpleSplit(text,'Body',11,504):
            line(44,y,part,11,'Body',grey)
            y-=18
        return y

    rect(0,837,595,5,teal)
    line(44,792,'KHOA CÔNG NGHỆ SỐ    /    ĐỒ ÁN TỐT NGHIỆP',10,'Bold',teal)
    line(458,792,'BẢN MẪU   %02d' % version,10,'Bold',grey)
    line(44,752,labels[stage],23,'Bold')
    y = 716
    for part in simpleSplit(title,'Bold',15,505):
        line(44,y,part,15,'Bold',teal)
        y-=22
    rect(44,583,507,80,'#EEF5F7')
    line(58,640,sv.ho_ten,12,'Bold')
    line(58,619,sv.ma_sv + '    /    ' + sv.lop_sinh_hoat_id.ma_lop,10)
    line(58,599,'GVHD     '+gv.ho_ten,10)
    line(362,640,topic.ma_de_tai,11,'Bold')
    line(362,619,(when+TZ).strftime('%d/%m/%Y'),10)
    line(362,599,topic.dot_do_an_id.ten_dot,10)
    line(44,550,'01     Phạm vi thực hiện',13,'Bold',teal)
    block(526,summary)
    line(44,460,'02     Mô hình dữ liệu cốt lõi',13,'Bold',teal)
    for col,(name, attrs) in enumerate([(a,['PK   id','       ten']), (b,['PK   id','FK   id'+a, 'FK   id'+c, '       ngayTao']), (c,['PK   id','       ten'])]):
        x = [44,222,400][col]
        rect(x,313,151,125,'#F0F5F8')
        rect(x,409,151,29,ink)
        line(x+9,419,name,10,'Bold','#FFFFFF')
        for j,attr in enumerate(attrs):
            line(x+9,389-18*j,attr,9)
    for x, cardinality in [(195,'1:N'),(373,'N:1')]:
        rect(x,368,27,1,teal)
        line(x+5,375,cardinality,8,'Bold',teal)
    block(288,f'Mỗi bản ghi {b} liên kết với một {a} và một {c}. Hai khóa ngoại phải tham chiếu tới dữ liệu đã tồn tại.')
    line(44,220,'03     '+['Kiểm tra ràng buộc','Kết quả kiểm thử','Kết quả và giới hạn','Nội dung đã chỉnh sửa'][stage],13,'Bold',teal)
    body = [
        f'Từ chối tạo {b} nếu thiếu id{a} hoặc id{c}. Khi có dữ liệu liên quan, chặn xóa bản ghi gốc và hiển thị lý do.',
        f'Kiểm tra việc lưu, tra cứu và lọc {b} theo ngày tạo. '+('Lần chạy đầu dùng bộ dữ liệu hợp lệ. Cần kiểm tra thêm dữ liệu trùng và trường hợp thiếu khóa ngoại.' if version==1 and sv.ma_sv in (student_code(1,5),student_code(1,7)) else 'Đã kiểm tra trùng mã và thiếu khóa ngoại. Hệ thống từ chối lưu và giữ nguyên dữ liệu cũ.'),
        f'Đã triển khai luồng chính với ba bảng {a}, {b} và {c}. Kết quả được đối chiếu trên dữ liệu mô phỏng. Cần đo thêm thời gian truy vấn khi số bản ghi tăng.',
        f'Đã làm rõ ràng buộc của {b}, bổ sung tình huống thiếu khóa ngoại và ghi chú giới hạn của bộ dữ liệu mô phỏng theo góp ý của hội đồng.',
    ][stage]
    require(block(193,body)>90, 'Vượt trang PDF')
    rect(44,80,507,1,'#B8C9CE')
    line(44,57,'Tài liệu mô phỏng dùng để kiểm thử. Không có giá trị xác nhận.',9,'Body',grey)
    line(521,57,'1 / 1',9,'Bold',teal)
    doc.showPage()
    doc.save()
    stream.seek(0)
    require(len(PdfReader(stream).pages)==1, 'Lỗi tệp PDF')
    return b64encode(stream.getvalue())


MILESTONES = [
    ('ERD và tệp cơ sở dữ liệu',
     '<p>Nộp sơ đồ thực thể và liên kết đã được GVHD duyệt. Tên thực thể và thuộc tính dùng chữ không dấu.</p>'
     '<ol><li>Tải bản quét PDF và tệp xuất cơ sở dữ liệu SQL lên hệ thống.</li>'
     '<li>Đề tài tiếng Anh nộp kèm bản tiếng Việt tương ứng.</li>'
     '<li>Nộp bản cứng đã ký tại văn phòng Khoa và ký tên vào danh sách.</li></ol>'),
    ('Bản chạy thử và kết quả kiểm thử',
     '<p>Trình bày luồng chính, dữ liệu kiểm thử, kết quả thực tế và các lỗi còn tồn tại. '
     'Minh họa ít nhất một trường hợp nhập sai. Đính kèm báo cáo PDF.</p>'),
    ('Quyển báo cáo cuối kỳ',
     '<p>Nộp một bản PDF có mục lục, mô hình dữ liệu, kết quả triển khai, đánh giá và tài liệu tham khảo. '
     'Sau khi các mốc bắt buộc đạt, gửi yêu cầu xét bảo vệ tới GVHD.</p>'),
]
TIMES = [
    [('2026-08-24','2026-09-25'), ('2026-10-05','2026-10-30'), ('2026-11-16','2026-12-02')],
    [('2026-10-19','2026-12-18'), ('2026-11-09','2026-12-23'), ('2026-12-07','2027-01-04')],
]
GUIDE_GRADES = [8.5, 9.0, 7.8, 8.2, 8.7, 9.1, 8.4, 8.8, 7.9, 8.6]


def submit(topic, spec, stage, period, at, result, previous=None):
    sv, guide = topic.sinh_vien_id, topic.giang_vien_huong_dan_id
    rev = 2 if previous else 1
    pdf = report_pdf(topic, spec, stage, at, rev)
    prefix = ['ERD','Chay_thu','Quyen_bao_cao'][stage]
    name = f'{prefix}_{sv.ma_sv}_v{rev}.pdf'
    vals = {'de_tai_id': topic.id, 'dot_bao_cao_id': period.id,
            'ten_tep': name, 'file_bao_cao':pdf, 'ban_truoc_id':previous.id if previous else False}
    with event(at):
        draft = model('baocao',sv.user_id).create(vals)
        if stage==0:
            a,b,c = spec[2].split()
            sql = f"""-- PostgreSQL / ERD minh họa / {sv.ma_sv}
CREATE TABLE "{a}" (id INTEGER PRIMARY KEY, ten VARCHAR(120) NOT NULL);
CREATE TABLE "{c}" (id INTEGER PRIMARY KEY, ten VARCHAR(120) NOT NULL);
CREATE TABLE "{b}" (
  id INTEGER PRIMARY KEY,
  "id{a}" INTEGER NOT NULL REFERENCES "{a}"(id),
  "id{c}" INTEGER NOT NULL REFERENCES "{c}"(id),
  "ngayTao" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""
            files = env['ir.attachment'].with_user(sv.user_id).create([
                {'res_model':draft._name,'res_id':draft.id,'name':n,'datas':content}
                for n,content in [(name,pdf),(f'ERD_{sv.ma_sv}.sql',b64encode(sql.encode()))]])
            draft.write({'file_bao_cao':False,'tep_ids':[(6,0,files.ids)]})
        if result=='draft':
            return draft
        draft.action_nop_bao_cao()
    reviewer = draft.with_user(ADMIN if stage==0 else guide.user_id)
    if result=='pending':
        return draft
    if stage==0:
        with event(at+timedelta(hours=1)):
            reviewer.action_receive()
        if result=='received':
            return draft
    with event(at+timedelta(hours=2)):
        if result=='revise':
            reviewer.write({'phan_hoi_gvhd': 'Bổ sung kết quả khi trùng mã và thiếu khóa ngoại trong bảng '
                            + spec[2].split()[1] + '. Đối chiếu dữ liệu trước và sau thao tác.'})
            reviewer.action_can_sua()
        else:
            reviewer.write({'phan_hoi_gvhd': [
                'Đủ bản cứng và bản mềm. Sơ đồ khớp với các khóa ngoại trong tệp SQL.',
                'Đã kiểm tra luồng chính. Bổ sung giới hạn dữ liệu vào phần kết luận.',
                'Bố cục rõ ràng, kết quả bám sát yêu cầu đã đăng ký.',
            ][stage]})
            reviewer.action_dat()
    return draft


def progress(k,batch,roster,bank):
    with event(utc(['2026-08-10','2026-10-05'][k],14)):
        periods = []
        for stage,(label,detail) in enumerate(MILESTONES):
            start,due = TIMES[k][stage]
            periods.append(model('dotbaocao').create({
                'dot_do_an_id':batch.id,'ten_dot_bao_cao':label,'noi_dung_yeu_cau':detail,
                'can_cung':stage==0, 'nguoi_duyet':'admin' if stage==0 else 'gvhd',
                'ngay_mo':utc(start,7), 'han_nop':due,'han_nop_luc':utc(due,23,59),
                'ngay_dong':utc(due,23,59)+timedelta(days=3), 'nop_muon':True,
                'la_ban_cuoi':stage==2, 'thu_tu':stage+1,
            }))
    topics = {i:row.de_tai_ids for i,row in roster.items()}
    for stage, period in enumerate(periods):
        for i,t in topics.items():
            t.ensure_one()
            status='done'
            if k==1:
                if i < [2,5,8][stage]:
                    continue
                status=[{2:'draft',3:'pending',4:'received'}, {5:'revise',6:'pending',7:'revise'}, {}][stage].get(i,'done')
            day = [['2026-09-22','2026-10-27','2026-11-30'],
                   ['2026-11-05','2026-12-03','2026-12-10']][k][stage]
            if k==1 and stage==0 and i in (2,3,4):
                day='2026-12-11'
            if k==1 and stage==1 and i in (5,6):
                day='2026-12-11'
            at = utc(day,8+i%5,i*4)
            if k==0 and stage==1 and i==3:
                at = utc('2026-10-31',10,35)
            submitted = submit(t,bank[i-1],stage,period,at,status)
            if k==1 and i==7 and stage==1:
                submit(t,bank[i-1],stage,period,utc('2026-12-11',15),'pending',submitted)
    for i,t in topics.items():
        sv = t.sinh_vien_id.user_id
        gv = t.giang_vien_huong_dan_id.user_id
        if k==1 and i in (1,5,7):
            ask, reply = {
                1: ('Em có thể gửi tệp SQL xuất từ PostgreSQL kèm bản PDF không ạ?', 'Được em. Nhớ kiểm tra đủ khóa ngoại và mang bản in lên Khoa.'),
                5: ('Em cần nộp lại những phần nào của bản chạy thử ạ?', 'Em bổ sung hai ca dữ liệu sai, chụp kết quả và gửi phiên bản thứ hai.'),
                7: ('Em đã gửi lại bản có hai ca kiểm thử bổ sung.', 'Thầy đã nhận được bản mới, em tiếp tục hoàn thiện phần kết luận nhé.'),
            }[i]
            for n,(person,text) in enumerate([(sv,ask),(gv,reply)]):
                model('tinnhan',person).create({'de_tai_id':t.id,'noi_dung':text, 'ngay_gui':utc('2026-12-11',16+n,i*3)})
        if k==1 and i<9:
            continue
        with event(utc(['2026-12-03','2026-12-11'][k],9,i*3)):
            t.with_user(sv).action_gui_xac_nhan_bao_ve()
        if k==1 and i==9:
            continue
        with event(utc(['2026-12-04','2026-12-11'][k],14,i*4)):
            guided = t.with_user(gv)
            guided.write({'diem_gvhd':GUIDE_GRADES[i-1],
                          'nhan_xet_tong_ket': 'Hoàn thành phạm vi đăng ký, có kiểm thử và trình bày được quan hệ dữ liệu của bảng '
                          + bank[i-1][2].split()[1] + '. Đủ điều kiện bảo vệ.'})
            guided.action_xac_nhan_bao_ve()
    print('Đã xử lý báo cáo',batch.ten_dot,flush=True)
    return topics


MARKS = [
    (8,16,17,9,8,8,17), (9,18,18,9,9,9,18), (7,16,15,8,8,8,16),
    (8,17,17,8,8,8,16), (9,17,18,9,9,8,17), (9,18,18,9,9,9,18),
    (8,17,17,9,8,8,17), (9,17,18,9,9,9,17), (8,16,16,8,8,8,15),
]
BOOK = [8.0, 8.8, 7.5, 8.1, 8.5, 8.9, 8.2, 8.6, 7.9, 8.5]


def defense(batch,topics,staff,bank):
    committees = []
    with event(utc('2026-12-07')):
        for day,room,members,students in [
                ('2026-12-11','A203',[1,2,3],range(1,6)),
                ('2026-12-12','A205',[6,7,8,9,10],range(6,11))]:
            start=utc(day,8)
            entries = [(0,0,{'giang_vien_id':staff[n].id,'vai_tro':role})
                       for n,role in zip(members,['chu_tich','thu_ky']+['uy_vien']*(len(members)-2))]
            council = model('hoidong').create({
                'dot_do_an_id':batch.id,'ten_hoi_dong':f'Hội đồng {len(committees)+1} · Công nghệ thông tin',
                'thoi_gian_bao_ve':start,'ket_thuc':utc(day,11,15),'dia_diem':'Phòng '+room,
                'thanh_vien_ids':entries,
            })
            council.add_topics([topics[i].id for i in students])
            for slot,i in enumerate(students):
                topics[i].write({'defense_slot':start + timedelta(minutes=35*slot)})
            council.action_chot_lich()
            committees.append((council,members,students,start))
    with event(utc('2026-12-11',7,45)):
        batch.action_bat_dau_bao_ve()
    for council, members, students, start in committees:
        chair, secretary = [staff[n].user_id for n in members[:2]]
        with event(start):
            council.action_bat_dau_cham()
        for i in students:
            topic=topics[i]
            for j,member in enumerate(members):
                if i==10 or (i==9 and member==10):
                    continue
                gv=staff[member]
                sheet=topic.phieu_cham_diem_ids.filtered(lambda p: p.giang_vien_id==gv).with_user(gv.user_id)
                marks=list(MARKS[i-1])
                marks[1] += [-1,1,0,1,-1][j]
                marks[6] += [0,1,-1,-1,1][j]
                with event(topic.defense_slot+timedelta(minutes=20+j)):
                    note = ['Giải thích rõ lựa chọn mô hình cho bảng '+bank[i-1][2].split()[1]+'.',
                            'Bố cục hợp lý. Cần bổ sung minh họa về kiểm tra ràng buộc.',
                            'Bản chạy thử bám sát phạm vi đã đăng ký.',
                            'Câu trả lời đầy đủ, nên nêu cụ thể giới hạn số bản ghi.',
                            'Đề nghị bổ sung số liệu kiểm thử vào phụ lục.'][j]
                    sheet.write(dict(zip(COUNCIL,map(str,marks)),nhan_xet=note))
                    sheet.action_xac_nhan_diem()
            if i<=7:
                with event(topic.defense_slot+timedelta(minutes=28)):
                    book=topic.with_user(secretary)
                    book.write({'diem_quyen':BOOK[i-1],'bien_ban':'Hội đồng thống nhất điểm quyển. '
                                'Bổ sung trường hợp thiếu khóa ngoại của bảng '+bank[i-1][2].split()[1]+
                                ' và giới hạn của bộ dữ liệu trước khi lưu chiểu.'})
                    book.action_record_book()
                    if i<=6:
                        topic.with_user(chair).action_confirm_book()
        if len(members)==3:
            with event(start+timedelta(hours=3,minutes=5)):
                council.with_user(chair).action_chair_complete()
                council.action_hoan_thanh()
    for i in (2,3,4,5):
        topic = topics[i]
        sv = topic.sinh_vien_id
        at=utc('2026-12-11',15,i*7)
        with event(at):
            topic.with_user(sv.user_id).write({
                'ten_luu_chieu':f'Luu_chieu_{sv.ma_sv}.pdf',
                'bao_cao_luu_chieu':report_pdf(topic, bank[i-1],3,at,2),
            })
        if i>=3:
            with event(at+timedelta(minutes=45)):
                topic.with_user(topic.giang_vien_huong_dan_id.user_id).action_review_archive()
        if i>=4:
            with event(at+timedelta(minutes=75)):
                topic.action_luu_chieu()
    print('Đã tạo hội đồng và các hồ sơ lưu chiểu',flush=True)


def verify():
    from decimal import Decimal, ROUND_HALF_UP
    env.flush_all()
    env.cr.execute('SET CONSTRAINTS ALL IMMEDIATE')
    expect = {
        'giangvien':10,'sinhvien':30,'lopsinhhoat':3,'dotdoan':3,
        'giangviendotdoan':30,'dangky':30,'nganhangdetai':40,'detai':24,
        'dotbaocao':6,'baocao':49,'hoidong':2,'hoidonggiangvien':8,'phieuchamdiem':40,
        'tinnhan':6,
    }
    for name,n in expect.items():
        env.cr.execute(f'SELECT count(*) FROM erd."{name.upper()}"')
        mirrored=env.cr.fetchone()[0]
        actual=model(name).sudo().search_count([])
        require(actual==mirrored==n, f'{name} / Odoo {actual}, ERD {mirrored}, dự kiến {n}')
    users=env['res.users'].sudo().search([('login','in',list(PASSWORDS))])
    require(len(users)==40 and len(set(PASSWORDS.values()))==40, 'Lỗi tài khoản')
    require(len(users.filtered('datn_initial_password'))==4, 'Sai cấu hình đổi mật khẩu')
    for user in users:
        require(user.datn_role and not user.has_group('base.group_system'),user.login)
    require(len(users.filtered(lambda u:u.datn_role=='bcn'))==2,'Sai số lượng Admin mẫu')
    for role in ['admin','giang_vien','sinh_vien']:
        env.cr.execute('SELECT count(*) FROM erd."NGUOIDUNG" WHERE "idVaiTro"=%s', [role])
        require(env.cr.fetchone()[0]=={'admin':3,'giang_vien':8,'sinh_vien':30}[role],role)
    topics=model('detai').search([])
    for topic in topics:
        p=topic.ngan_hang_de_tai_id
        require(p.trang_thai=='da_chon' and topic.giang_vien_huong_dan_id==
                (p.giang_vien_de_xuat_id or p.guide_id), topic.ma_de_tai)
        if topic.da_khoa_diem:
            grades=topic.phieu_cham_diem_ids.mapped('diem_cham')
            mean=sum(Decimal(str(x)) for x in grades)/len(grades)
            total=(mean+Decimal(str(topic.diem_gvhd))+Decimal(str(topic.diem_quyen)))/3
            require(total.quantize(Decimal('0.1'),rounding=ROUND_HALF_UP)==Decimal(str(topic.diem_tong_ket)),
                    'Điểm tổng kết '+topic.ma_de_tai)
    require(len(topics.filtered('da_khoa_diem'))==6, 'Sai số đề tài khóa điểm')
    require(model('phieuchamdiem').search_count([('trang_thai','=','chua_cham')])==6, 'Phiếu chờ chấm')
    for hd in model('hoidong').search([]):
        hd._check_schedule()
    require(model('baocao').search_count([('phien_ban','=',2)])==1, 'Thiếu phiên bản thứ hai')
    require(model('baocao').search_count([('nop_tre','=',True)])==1, 'Sai bài nộp trễ')
    for report in model('baocao').search([]):
        if report.can_cung:
            require(len(report.tep_ids)==2 and all(f.file_size and not f.public for f in report.tep_ids),report.id)
        else:
            require(report.file_bao_cao and report.ten_tep.endswith('.pdf'),report.id)
    for actor in users.filtered(lambda u: u.login in ('GV901','GV907','GV910',student_code(0,1),
                                                      student_code(1,5),student_code(2,1))):
        panel=model('workspace',actor).get_overview()
        require(panel['role']==actor.datn_role,actor.login)
    env.cr.execute('SET CONSTRAINTS ALL DEFERRED')
    print('PASS 40 tài khoản, 40 đề xuất, 24 đề tài, 49 bài, 40 phiếu, điểm và đồng bộ ERD',flush=True)


def account_sheet():
    lines = ['# Tài khoản thử nghiệm ĐATN', '',
        '[Mở trang đăng nhập](http://localhost:8069/web/login?db=datn_db) · [Tổng quan](http://localhost:8069/odoo/quan-ly-do-an)', '',
        'Dữ liệu giả lập ngày 14/12/2026. Chỉ dùng trong môi trường kiểm thử. Giữ tệp này trên máy, tránh chia sẻ hoặc đưa vào Git.',
        'Mỗi tài khoản có mật khẩu riêng. Các dòng ghi “Đổi mật khẩu lần đầu” bắt buộc đổi mật khẩu rồi đăng nhập lại. Các tài khoản đã có hoạt động mô phỏng có thể sử dụng ngay.',
        'Mật khẩu bên dưới là mật khẩu tại thời điểm nạp, sẽ không tự cập nhật sau khi đổi.', '',
        'Để thử nhanh, dùng GV901 ở cửa sổ thường và 23115053193002 ở cửa sổ riêng tư. Hạn chọn là 23:59 ngày 28/12/2026, giờ Việt Nam.']
    for group,header in enumerate(['Giảng viên và Admin', '22T1 · Hội đồng và lưu chiểu',
                                   '22T2 · Báo cáo và xét bảo vệ','23T1 · Chọn và đề xuất đề tài']):
        lines.extend(['','## '+header,'','| Tài khoản | Mật khẩu | Họ tên | Tình huống ban đầu |','|---|---|---|---|'])
        for login,name,note in ACCOUNTS[group*10:(group+1)*10]:
            lines.append(f'| `{login}` | `{PASSWORDS[login]}` | {name} | {note} |')
    return '\n'.join(lines)+'\n'


def seed():
    target = env.cr.dbname
    require(globals().get('demo_target')==target and target in ('datn_db','datn_v4_sample'),
            'Cần chỉ định đúng database thử nghiệm')
    require(env['ir.module.module'].search([('name','=','quanly_datn')]).latest_version=='18.0.4.1.0',
            'Bộ dữ liệu dành cho module 18.0.4.1.0')
    env.cr.execute('SELECT pg_advisory_xact_lock(hashtext(%s))',[KEY])
    params=env['ir.config_parameter'].sudo()
    if params.get_param(KEY):
        print('Đã có bộ mẫu. Không ghi đè tài khoản, mật khẩu hoặc tiến độ.')
        return
    require(utc('2026-12-12',12)<=NOW<utc('2026-12-28',23,59),'Cần cập nhật lịch kỳ mẫu cho ngày chạy')
    for table in ('giangvien','sinhvien','lopsinhhoat','dotdoan','detai','thongbao','hoidong'):
        require(not model(table).sudo().with_context(active_test=False).search_count([]), 'Đã có dữ liệu '+table)
    require(len(TOPICS)==len({row[0] for row in TOPICS})==40,'Đề tài trùng')
    init_fonts()
    staff=create_people()
    for k in range(3):
        batch,roster,bank=setup_batch(k,staff)
        if k<2:
            topics=progress(k,batch,roster,bank)
            if k==0:
                defense(batch,topics,staff,bank)
    # Leave recent notices unread so that the inbox shows pending work.
    with event(utc('2026-12-08',18)):
        for user in env['res.users'].sudo().search([('login','in',list(PASSWORDS)),('datn_initial_password','=',False)]):
            inbox = model('nguoinhanthongbao',user)
            inbox.search([('nguoi_nhan_id','=',user.id),('thong_bao_id.ngay_tao','<',utc('2026-12-07'))]).action_danh_dau_da_doc()
    verify()
    params.set_param(KEY,'18.0.4.1.0')
    folder=Path(mkdtemp(prefix='datn_demo_',dir='/tmp'))
    sheet=folder/'TAI_KHOAN.md'
    sheet.write_text(account_sheet(),encoding='utf-8')
    sheet.chmod(0o600)
    try:
        env.cr.commit()
    except Exception:
        sheet.unlink()
        folder.rmdir()
        raise
    print('COMMITTED',target,folder,flush=True)


if globals().get('demo_target'):
    seed()

