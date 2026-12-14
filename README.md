# HỆ THỐNG QUẢN LÝ ĐỒ ÁN TỐT NGHIỆP - KHOA CÔNG NGHỆ SỐ

> **Đề tài tốt nghiệp:** Xây dựng hệ thống quản lý đồ án tốt nghiệp cho sinh viên Khoa Công nghệ số  
> **Trường:** Đại học Sư phạm Kỹ thuật - Đại học Đà Nẵng  
> **Sinh viên thực hiện:** Phan Hồ Nhật Nam  
> **Mã số sinh viên:** 22115053122323 - Lớp: 22T3  
> **Giảng viên hướng dẫn:** ThS. Nguyễn Thị Hà Quyên  
> **Công nghệ sử dụng:** Python, XML views, Odoo 18 và PostgreSQL 16. Giao diện sử dụng web client sẵn có của Odoo.

---

## 1. Quy trình từ phiên bản 18.0.4.0.0

Mở [Tổng quan](http://localhost:8069/odoo/quan-ly-do-an). Mỗi tài khoản thấy các việc phù hợp với phân công, sắp theo hạn gần nhất. Giờ trên Tổng quan và trong thông báo lịch bảo vệ là giờ Việt Nam. Đặt múi giờ tài khoản Odoo thành Asia/Ho_Chi_Minh để các trường ngày giờ trên form hiển thị cùng múi giờ.

### Chuẩn bị và đăng ký

1. Admin quản lý chung nghiệp vụ Khoa và Bộ môn. Người quản trị hệ thống có thể cấp quyền Admin trên hồ sơ giảng viên đã lưu. Một giảng viên dùng cùng tài khoản khi hướng dẫn, chấm thi hoặc quản lý.
2. Bấm **Tạo đợt**, nhập năm học, học kỳ, mã học phần và ngày bắt đầu. Ví dụ hệ thống đặt tên **ĐATN HK1 2026 - 2027**. Hai ngày bảo vệ có thể điền sau.
3. Thêm GVHD và hạn mức tại tab **Giảng viên hướng dẫn**. Sau khi lưu, GVHD nhận thông báo. Tại Tổng quan, GVHD mở **Đề xuất đề tài cho ngân hàng**, nhập tên và mô tả. Admin duyệt hoặc phản hồi yêu cầu sửa.
4. Khai báo lớp trong danh mục. Tại tab **Sinh viên**, chọn **Nhập từ Excel** và [tải mẫu](custom_addons/quanly_datn/static/templates/danh_sach_sinh_vien.xlsx). Nhập từ dòng 8 theo thứ tự mã sinh viên, họ tên, ngày tháng năm sinh, lớp sinh hoạt, email sinh viên. Giữ mã dạng văn bản. Email trống được điền theo MSSV@sv.ute.udn.vn. Đặt mật khẩu ban đầu ít nhất 8 ký tự và kiểm tra trước khi xác nhận. Tài khoản mới đổi mật khẩu khi vào giao diện lần đầu. Tài khoản cũ giữ mật khẩu.
5. Đặt hạn và **Mở chọn đề tài**. Sinh viên chọn hoặc đổi đề tài GVHD còn trống trước hạn, theo chuyên ngành và hạn mức. Đề tài được giao ngay. Với đề xuất riêng của sinh viên, Admin chọn GVHD và duyệt trong cùng thao tác. Khi cần sửa, nhập lý do trước khi trả lại.
6. Qua hạn, server khóa đăng ký ngay. Tác vụ định kỳ mỗi phút phân ngẫu nhiên đề tài trống, giữ lại các đề xuất đang xét. Khi thiếu đề tài, bổ sung nguồn hoặc tăng hạn mức rồi bấm **Phân đề tài còn trống**. Có thể gia hạn khi còn ở bước đăng ký. Sau hạn và khi đã giao đủ, bấm **Bắt đầu thực hiện**.

### Báo cáo, bảo vệ và lưu chiểu

- Admin tạo từng mốc tại **Tạo mốc báo cáo**. PL02, PL03, ERD, slide và quyển cuối đều dùng chung mốc. Chọn người duyệt, thời gian nhận, bản mềm, bản cứng, cho phép nộp trễ và bắt buộc để xét bảo vệ. Chỉ một mốc được đánh dấu là quyển cuối.
- Sinh viên có thể nộp nhiều tệp, lưu nháp, thu hồi khi đủ điều kiện và sửa theo phiên bản. Với bản cứng, sinh viên gửi bài trên hệ thống, đến Khoa nộp và ký tên. Admin in danh sách từ mốc và xác nhận nhận bản cứng từng bài hoặc theo nhóm. Mốc yêu cầu bản cứng chỉ được đánh giá đạt sau khi Admin xác nhận.
- Khi các mốc bắt buộc và quyển cuối đạt, sinh viên gửi yêu cầu. GVHD nhập điểm, nhận xét và quyết định bảo vệ. Sau khi đồng ý, không có vòng từ chối khác.
- Admin lập hội đồng 3 hoặc 5 thành viên, gồm một Chủ tịch, một Thư ký và các Ủy viên. Tất cả cùng phản biện. Tránh trùng phòng, trùng lịch hoặc GVHD chấm chính sinh viên mình. Admin phân đề tài, có thể đặt giờ riêng trên đề tài, chốt lịch, chuyển đợt sang bảo vệ rồi tạo phiếu.
- Mỗi thành viên xác nhận phiếu cá nhân theo 7 tiêu chí. Khi chênh hơn 2 điểm, Chủ tịch hoặc Admin mở lại phiếu để thống nhất. Thư ký ghi biên bản và một điểm quyển chung. Chủ tịch xác nhận điểm quyển. Điểm tổng kết bằng **(GVHD + trung bình phiếu cá nhân + điểm quyển) / 3**, làm tròn một chữ số sau phép tính cuối.
- Chủ tịch chốt kết quả, Admin công bố. Sinh viên đạt nộp lưu chiểu, GVHD duyệt nội dung, Admin xác nhận. Admin chuyển đợt sang lưu chiểu và kết thúc khi mọi hồ sơ đã được xử lý. Xuất Excel từ form đợt. Có thể in phiếu cá nhân và danh sách ký nhận từ menu In của bản ghi tương ứng.

### Cài đặt và kiểm thử

Dự án dùng Odoo 18, PostgreSQL 16 và một database `datn_db`. Từ phiên bản 18.0.4.1.0, schema `erd` chỉ hiển thị tài khoản đồ án theo ba vai trò Quản trị viên, Giảng viên và Sinh viên. Xem [sơ đồ và truy vấn kiểm tra](database/README.md). Để nâng cấp từ 18.0.3.1.0 hoặc 18.0.4.0.0, sao lưu database và filestore, dừng web, chạy cập nhật rồi khởi động lại.

```powershell
docker compose stop web
docker compose run --rm --no-deps web odoo -d datn_db -u quanly_datn --stop-after-init --no-http
docker compose up -d web
```

Cài mới trên database trống dùng `-i quanly_datn --without-demo=all`. Kiểm thử trên database riêng có tên bắt đầu bằng `datn_v4_`. Xem [kịch bản hiện hành](DANH_SACH_TEST_CASE.md).

### Vị trí mã nguồn và tệp dùng khi chạy

- [Khai báo module](custom_addons/quanly_datn/__manifest__.py) liệt kê dữ liệu, phân quyền, giao diện và tài nguyên mà Odoo nạp.
- [Mã nghiệp vụ](custom_addons/quanly_datn/models/), [xử lý Excel](custom_addons/quanly_datn/services/), [điều hướng và xuất điểm](custom_addons/quanly_datn/controllers/) và [biểu mẫu in](custom_addons/quanly_datn/views/print_views.xml).
- [Các bước nâng cấp](custom_addons/quanly_datn/migrations/) được Odoo chọn theo phiên bản đã cài. Giữ các phiên bản cũ để có thể nâng cấp từ bản trước.
- [Thư mục dữ liệu](custom_addons/quanly_datn/data/) gồm XML phục vụ cài đặt và các tập lệnh kiểm thử chạy riêng theo [hướng dẫn](DANH_SACH_TEST_CASE.md).

<details>
<summary>Tài liệu phiên bản cũ đến 18.0.3.1.0, gồm luồng PL08 và biểu mẫu Excel cũ</summary>

## 1. GIỚI THIỆU HỆ THỐNG

Hệ thống cho phép số hóa toàn diện quy trình quản lý đồ án tốt nghiệp tại Khoa Công nghệ số:
* **Ban Chủ nhiệm Khoa & Bộ môn:** Khoa nhập danh sách, chỉ định Trưởng bộ môn, duyệt đề xuất và giao đề tài. Trưởng bộ môn phân GVHD trước khi chọn đề tài, duyệt hồ sơ và phân công phản biện.
* **Giảng viên hướng dẫn:** Theo dõi tiến độ định kỳ, xem và nhận xét báo cáo của sinh viên, chấm điểm và xác nhận điều kiện bảo vệ.
* **Hội đồng chấm thi:** Xem báo cáo đề tài được phân công, nhập và xác nhận phiếu của mình; hệ thống tự tính điểm trung bình và tổng kết.
* **Sinh viên:** Xem đợt có tên trong danh sách, chọn hoặc đề xuất đề tài, nộp báo cáo định kỳ, trao đổi với GVHD và nộp báo cáo đã chỉnh sửa để lưu chiểu.

Trưởng bộ môn phân công phản biện thủ công. PL02 và PL03 được đính kèm. PL08 và PL09 được nhập trực tuyến. Chưa có chức năng xuất biểu mẫu PDF QWeb.

---

## 2. KIẾN TRÚC THƯ MỤC DỰ ÁN

```text
Project_Odoo/
├── .gitignore                      # Cấu hình bỏ qua file không cần thiết trên Git
├── README.md                       # Hướng dẫn chi tiết dự án
├── docker-compose.yml              # Dựng nhanh môi trường Odoo 18 + PostgreSQL 16
├── requirements.txt                # Thư viện Python phụ thuộc
├── config/
│   └── odoo.conf                   # Cấu hình kết nối Odoo & CSDL
├── database/
│   └── database_schema_postgres.sql # Cài ERD độc lập bằng psql
└── custom_addons/
    └── quanly_datn/                # Module Odoo chính của hệ thống
        ├── __init__.py
        ├── __manifest__.py         # Khai báo metadata và danh sách file XML nạp
        ├── models/                 # Định nghĩa các Model nghiệp vụ theo ERD
        │   ├── __init__.py
        │   ├── to_chuc.py          # Chuyên ngành, Lớp sinh hoạt
        │   ├── nguoi_dung.py       # Kế thừa Người dùng: Sinh viên, Giảng viên
        │   ├── dot_do_an.py        # Đợt đồ án, Đăng ký, Ngân hàng đề tài
        │   ├── rubric.py           # Tiêu chí PL08 và PL09 theo thang điểm 10
        │   ├── de_tai.py           # Đề tài, Hình ảnh demo lưu chiểu
        │   ├── bao_cao.py          # Đợt báo cáo, Nộp báo cáo định kỳ
        │   ├── hoi_dong.py         # Hội đồng, Hội đồng giảng viên, Phiếu chấm điểm
        │   ├── tuong_tac.py        # Tin nhắn trao đổi, Thông báo
        │   └── workspace.py        # Tổng quan công việc theo vai trò
        ├── security/
        │   ├── security_groups.xml # Nhóm quyền: Sinh viên, Giảng viên, BCN Khoa
        │   └── ir.model.access.csv # Bảng phân quyền CRUD chi tiết
        ├── views/                  # Giao diện XML (Form, List, Search, Calendar)
        │   ├── menu_views.xml      # Hệ thống Menu điều hướng
        │   ├── to_chuc_views.xml
        │   ├── dot_do_an_views.xml
        │   ├── de_tai_views.xml
        │   ├── bao_cao_views.xml
        │   └── hoi_dong_views.xml
        ├── services/               # Đọc/kiểm tra Excel trong bộ nhớ, không tạo bảng
        └── static/                 # Biểu tượng và giao diện Owl Tổng quan
```

---

### Ánh xạ ERD v11 khi triển khai bằng Odoo

Từ `18.0.3.1.0`, mở **datn_db → Schemas → erd → Tables** trong pgAdmin để xem 20 bảng và 138 cột đúng tên ERD v11. Ví dụ dùng `SELECT * FROM erd."DANGKY";`. Xem [cấu trúc và cách kiểm tra](database/README.md) và [SQL gốc](custom_addons/quanly_datn/sql/erd.sql).

Odoo chỉ cài `base`, `web` và `quanly_datn`. Thao tác trên Odoo ghi vào `public`, sau đó PostgreSQL đồng bộ sang `erd` trong cùng giao dịch. 18 bảng nguồn của module trong `public` giữ các cột kỹ thuật và nghiệp vụ bổ sung. Xem trước Excel và lựa chọn chưa xác nhận nằm trong bộ nhớ.

Từ `18.0.2.2.0`, menu ứng dụng chỉ hiển thị **Quản lý đồ án**. Các mục Apps, Settings và Tests của base được ẩn; tài khoản vẫn đổi mật khẩu và đăng xuất qua menu cá nhân. Cấu hình `skip_auto_install = True` ngăn tự cài thêm module. `base`/`web` là lõi đăng nhập, ORM và giao diện, phải giữ để chạy module dự án.
Từ `18.0.2.3.0`, Tổng quan dùng đường dẫn cố định `/odoo/quan-ly-do-an`. Sau khi dựng lại database, URL dạng `/odoo/action-160` có thể trỏ đến ID không còn tồn tại; hệ thống đưa tài khoản ĐATN về Tổng quan và bỏ các bản ghi/breadcrumb cũ. Các tác vụ hợp lệ và kiểm tra đăng nhập/phân quyền của Odoo vẫn được giữ. `data/check_navigation_http.py` kiểm tra URL cũ, đăng nhập qua form và điều hướng cho từng vai trò trên database thử.
Đây là bản dựng database mới; không nâng cấp trực tiếp database cũ có bảng `quanly_*`.


Bảng dưới đây liệt kê các nguồn của Odoo trong schema `public`.

| Thực thể ERD | Bảng triển khai |
| --- | --- |
| VAITRO | `res_groups`; vai trò nghiệp vụ chính ở `res_users.datn_role` |
| NGUOIDUNG | `res_users` và thông tin liên hệ ở `res_partner` |
| CHUYENNGANH | `chuyennganh` |
| LOPSINHHOAT | `lopsinhhoat` |
| SINHVIEN | `sinhvien` |
| GIANGVIEN | `giangvien` |
| DOTDOAN | `dotdoan` |
| DOTBAOCAO | `dotbaocao` |
| DANGKY | `dangky` |
| NGANHANGDETAI | `nganhangdetai` |
| DETAI | `detai` |
| BAOCAO | `baocao` |
| HINHANHDETAI | `hinhanhdetai` |
| HOIDONG | `hoidong` |
| HOIDONGGIANGVIEN | `hoidonggiangvien` |
| PHIEUCHAMDIEM | `phieuchamdiem` |
| TINNHAN | `tinnhan` |
| THONGBAO | `thongbao` |
| TEPTHONGBAO | `tepthongbao` |
| NGUOINHANTHONGBAO | `nguoinhanthongbao` |

Từ `18.0.1.12.0`, tài khoản liên kết của SV/GV và nguồn ngân hàng của đề tài chính thức là khóa ngoại bắt buộc, có `ON DELETE RESTRICT`. Tài khoản ĐATN phải có email; khóa email chuẩn hóa chữ thường và khoảng trắng được ràng buộc duy nhất ở PostgreSQL. Thông tin liên hệ trên hồ sơ là bản đồng bộ với tài khoản. Vai trò chính ưu tiên BCN, rồi Giảng viên, rồi Sinh viên; BCN vẫn kế thừa nhóm Giảng viên của Odoo, còn Sinh viên không được kiêm nhóm cán bộ. Tài khoản hệ thống OdooBot không đại diện người dùng nghiệp vụ.

Tệp tải lên nằm trong `ir_attachment`/filestore. URL báo cáo được tính tự động từ bản ghi và tệp, không nhập tay; quyền tải vẫn theo quyền đọc bản ghi. Ảnh và tệp thông báo phải có tệp hoặc URL; khi tải tệp, hệ thống tự tạo URL. Đây là điều chỉnh lưu trữ theo Odoo, nên trường URL tính toán không dùng `NOT NULL` như cột nhập tay trong lược đồ tham chiếu. `de_tai_chon_id` lưu lựa chọn trước khi giao đề tài; `diem_gvhd_da_nhap` phân biệt điểm 0 đã nhập với chưa nhập.

Migration `18.0.1.12.0` đồng bộ liên hệ cũ, nối nguồn ngân hàng còn thiếu và tạo URL cho báo cáo. Nếu không tìm được một nguồn duy nhất phù hợp, migration đưa bản sao thông tin đề tài cũ vào nguồn Khoa, ghi rõ là dữ liệu chuyển đổi không xác định người đề xuất ban đầu. Migration không đổi điểm, trạng thái bảo vệ, giảng viên hướng dẫn, tên đăng nhập hoặc mật khẩu.

Từ `18.0.1.13.0`, mã nội bộ được cấp khi lưu: đợt `DOT-YYYY-0001`, đề tài chính thức `DT-YYYY-0001`, hội đồng `HD-YYYY-0001`. Mỗi loại có bộ đếm theo năm, dùng PostgreSQL sequence của Odoo. New chỉ hiện **Tự động khi lưu**, không tiêu thụ số. Giao diện và server đều chặn nhập/đổi mã; nhân bản cấp mã mới. Bộ đếm không reset khi nâng cấp; migration giữ nguyên mã cũ và nối tiếp nếu đã có mã theo định dạng mới. Số có thể có khoảng trống khi hủy giao dịch, không được tái sử dụng bằng cách đặt lại bộ đếm.

Mã sinh viên, mã giảng viên, mã lớp và mã chuyên ngành dùng mã trường cấp: nhập lúc tạo, khóa sau khi lưu. Từ `18.0.1.23.0`, ngày bắt đầu và mã học phần của đợt lấy từ Excel, chỉ đọc trên giao diện; các lần import tiếp theo phải khớp thông tin đã có. MSSV/mã GV tiếp tục làm tên đăng nhập.

## 3. HƯỚNG DẪN CÀI ĐẶT & CHẠY HỆ THỐNG

### Yêu cầu tiên quyết:
* Đã cài đặt **Docker** và **Docker Compose**.
* Hoặc đã cài đặt **Python 3.12**, **Odoo 18** và **PostgreSQL 16** cục bộ.

### Chạy bằng Docker (Khuyên dùng):
1. **Khởi động dịch vụ:**
   ```bash
   docker compose up -d
   ```
2. **Kiểm tra trạng thái:**
   ```bash
   docker compose ps
   ```
3. **Truy cập hệ thống:**
   * Mở trình duyệt truy cập: `http://localhost:8069`
   * Tạo database mới với thông tin:
     * Master Password: `admin_secret_datn_2026`
     * Database Name: `datn_db`
     * Email: `admin@ute.udn.vn`
     * Password: `admin`
4. **Cài đặt module:**
   * Đăng nhập với quyền Admin.
   * Kích hoạt chế độ **Developer Mode** (Settings ➔ Activate Developer Mode).
   * Vào menu **Apps** ➔ Nhấn **Update Apps List**.
   * Tìm kiếm module **Quản Lý Đồ Án Tốt Nghiệp** (`quanly_datn`) ➔ Nhấn **Activate**.

---

## 4. KIỂM TRA NGHIỆP VỤ

Sinh viên nhập mã sinh viên, giảng viên nhập mã giảng viên; Admin dùng tên đăng nhập hiện tại. Khi mở địa chỉ gốc, các vai trò vào **Tổng quan → Công việc của tôi** của module Quản Lý Đồ Án. Màn hình có số lượng cần xử lý, việc cần làm, đợt liên quan và 12 thông báo gần nhất theo quyền; tự làm mới mỗi 30 giây khi đang mở. Đường dẫn trực tiếp vẫn mở đúng bản ghi hoặc ứng dụng được yêu cầu.

Đăng ký lớp học phần thực hiện trên cổng của trường. Sau khi chốt danh sách, BCN tạo đợt, bấm **Thêm sinh viên tham gia** và chọn các sinh viên đã đăng ký học phần. Chỉ sinh viên có tên trong danh sách Khoa đã thêm mới thấy đợt trong **Đợt đồ án của tôi**. Tạo hồ sơ ở **Tổ Chức & Người Dùng → Sinh viên / Giảng viên** để Odoo tạo tài khoản theo mã hồ sơ. Email dùng để liên hệ. Cơ sở dữ liệu demo có thể cấu hình mật khẩu tạm chung cho sinh viên qua tham số quản trị `quanly_datn.student_initial_password`. Khi tham số để trống, Odoo tạo mật khẩu ngẫu nhiên và quản trị viên đặt lại trước khi bàn giao. Có thể dùng hồ sơ đã có khi sinh viên tham gia đợt khác.

Từ `18.0.1.23.0`, bước tạo đợt và tiếp nhận danh sách học phần từ Excel thực hiện như sau:

1. Tạo đợt, nhập **Năm học** theo dạng `2026 - 2027` và chọn học kỳ. Tên tự thành **ĐATN HK1 2026 - 2027** hoặc học kỳ tương ứng, không nhập tay. Lưu đợt rồi bấm **Import sinh viên từ Excel**. Tên các đợt đã có trước nâng cấp được giữ nguyên.
2. Dùng file `.xlsx`/`.xls` có năm cột **Mã sinh viên, Họ tên, Email, Ngày bắt đầu, Mã học phần**. Email theo `MSSV@sv.ute.udn.vn`, ô email trống được tự điền. Ngày nhận kiểu Date của Excel, `dd/mm/yyyy`, `dd-mm-yyyy` hoặc `yyyy-mm-dd`; các dòng phải có cùng ngày bắt đầu và mã học phần. Có **Tải file mẫu** ngay trong cửa sổ; mẫu không có sinh viên mẫu, nhập từ dòng 8. Mã sinh viên/mã học phần giữ dạng Text để bảo toàn số 0 đầu. Mỗi file tối đa 500 sinh viên và 5 MB; nếu có nhiều sheet danh sách, nhập tên sheet cần dùng.
3. Tải file, chọn mật khẩu ban đầu cho tài khoản mới (mặc định theo cấu hình, hoặc `123456` khi chưa cấu hình), rồi **Kiểm tra dữ liệu**. Xem từng dòng: tạo mới, dùng tài khoản hiện có, đã có trong đợt hoặc cần sửa. Bước này chưa tạo hồ sơ/tài khoản.
4. Bấm **Xác nhận import** khi không còn lỗi. Hệ thống ghi ngày bắt đầu/mã học phần vào đợt, tạo hồ sơ/tài khoản mới với tên đăng nhập là MSSV, vai trò Sinh viên và thêm vào danh sách. Hồ sơ đã có được đối chiếu họ tên/email; lớp hiện tại và mật khẩu được giữ nguyên nếu không có cột lớp trong file. Sinh viên đã thuộc đợt được bỏ qua, nên import lại không tạo trùng.
5. Xem kết quả và bấm **Mở danh sách sinh viên**. Sinh viên mới đăng nhập bằng MSSV và mật khẩu vừa chọn, thấy đúng đợt được thêm. Lớp sinh hoạt và chuyên ngành là thông tin tùy chọn, có thể bổ sung sau; bước tiếp nhận không tạo lớp/chuyên ngành giả. File vẫn có thể bổ sung cột Lớp sinh hoạt hoặc Số điện thoại khi đã có thông tin.

Nếu có lỗi dữ liệu, không import một phần danh sách. Sửa đúng dòng được báo rồi tải lại. Nếu cung cấp cột lớp, lớp phải tồn tại trong danh mục. Nếu việc tạo tài khoản hoặc thêm danh sách gặp lỗi, toàn bộ lần import được hoàn tác, gồm cả ngày bắt đầu/mã học phần. SV/GV không có quyền import. Không cho import khi đợt đã bắt đầu thực hiện.

Từ `18.0.1.21.0`, bộ đọc cũng nhận file `.xlsx` hợp lệ không có thẻ kích thước sheet; giới hạn dòng/cột được kiểm tra trong lúc đọc để giữ cùng giới hạn nhập liệu.

### Phân công và giao đề tài từ phiên bản 18.0.3.0.0

1. Khoa tạo hồ sơ giảng viên, nhập mật khẩu ban đầu cho tài khoản mới hoặc liên kết tài khoản đã có. Khoa chọn **Trưởng bộ môn** trên đợt và nhập danh sách sinh viên từ Excel.
2. Trưởng bộ môn vào **Đợt Đồ Án → Phân công và hồ sơ**, mở từng dòng, chọn GVHD rồi lưu. Kiểm tra hạn mức theo đợt và chuyên ngành nếu sinh viên đã có lớp.
3. GVHD gửi đề xuất, Khoa duyệt ngân hàng và **Mở chọn đề tài**. SV vào **Đợt đồ án của tôi**, chọn đề tài do GVHD của mình đề xuất hoặc tự đề xuất và chờ Khoa duyệt.
4. Trong tuần đầu, SV tải đề cương PL02 lên hồ sơ. GVHD tải nhiệm vụ PL03 lên và bấm **Gửi Bộ môn duyệt**. Trưởng bộ môn chọn **Bộ môn duyệt hồ sơ** hoặc **Trả lại hồ sơ**. Khoa mở **Sinh viên tham gia** và **Giao đề tài**. Đề tài đã giao được tạo tự động. Nếu có nhiều sinh viên chọn cùng một đề tài, người chưa được giao cần chọn lại.
5. Sau khi giao đủ, Khoa bấm **Bắt đầu thực hiện**. Bấm **Tạo mốc tuần 7, 14, 15** nếu đã có ngày bắt đầu và chưa cấu hình mốc. Kiểm tra hạn trên lịch đào tạo rồi điều chỉnh khi cần. Nếu tạo thủ công, nhớ đánh dấu mốc bản cuối.

Từ `18.0.1.17.0`, báo cáo có luồng **Bản nháp → Nộp báo cáo → GVHD đánh giá → Sửa và nộp lại**:

1. BCN tạo mốc ở **Cấu hình đợt báo cáo**; thông báo kế hoạch gửi cho người có trong đợt. Có thể cấu hình giờ mở, hạn có giờ và giờ ngừng nhận. Sau hạn vẫn nhận và đánh dấu trễ nếu chưa đến giờ ngừng nhận; để trống giờ ngừng nhận thì tiếp tục nhận bài trễ.
2. SV mở **Tổng quan → Việc cần làm → Chuẩn bị báo cáo**, hoặc **Các mốc báo cáo của tôi**. Form điền sẵn đề tài/mốc. Tải tệp và **Lưu nháp**: được sửa tệp, chưa có ngày/số lần nộp, GVHD và sinh viên khác không thấy bản nháp. Mỗi đề tài/mốc có tối đa một bản nháp.
3. Bấm **Nộp báo cáo**: kiểm tra tệp và khung giờ nhận, cấp phiên bản/ngày nộp, chuyển chờ GVHD và gửi thông báo riêng tới đúng GVHD. Tệp đã nộp không ghi đè. Không tạo bản nháp tiếp khi bài đang chờ duyệt hoặc đã đạt.
4. Nếu còn trước hạn và GVHD chưa bắt đầu xử lý, SV có thể **Thu hồi để sửa**. Lần nộp cũ giữ nguyên tệp/ngày/phiên bản, chuyển Đã thu hồi; hệ thống mở bản nháp sao từ tệp đó và báo GVHD. Nộp lại sẽ tăng phiên bản.
5. GVHD vào **Tổng quan → Bài chờ nhận xét**, bấm **Nhận xét**, nhập phản hồi rồi **Đạt yêu cầu / Yêu cầu sửa và nộp lại / Không đạt**. Mở Nhận xét hoặc lưu phản hồi sẽ khóa thu hồi. Kết quả/điều chỉnh phản hồi trên bài đã đánh giá gửi riêng tới SV; thông báo mang tên người thực hiện và có **Mở công việc liên quan**.
6. Khi cần sửa, SV mở bài mới nhất → **Sửa và nộp lại** → tải tệp đã sửa → **Lưu nháp / Nộp báo cáo**. Giữ nguyên tệp và phản hồi của các bản trước; có nút **Xem bản mới nhất** khi mở lịch sử.

Bản nháp và bài thu hồi không được tính là báo cáo đạt để xét bảo vệ. Bài đã dùng xác nhận bảo vệ khóa nhận xét/đánh giá. Nâng cấp giữ nguyên trạng thái, tệp, ngày nộp và phiên bản của bài cũ; chỉ bài mới bắt đầu ở bản nháp. Thông báo sự kiện báo cáo không đồng bộ ra cả đợt, tránh lộ phản hồi riêng. Đợt chỉ chuyển sang bảo vệ sau khi GVHD đã xét tất cả đề tài và báo cáo của các đề tài được bảo vệ đều đạt.

Từ `18.0.1.18.0`, nhập nhận xét trên form giữ đúng nhận diện bài mới nhất và quyền duyệt, kể cả khi Odoo đang dùng bản ghi tạm để xử lý thay đổi. Các nút **Đạt yêu cầu / Yêu cầu sửa và nộp lại / Không đạt** mở lại đúng bài vừa xét và hiển thị kết quả đã lưu, không đóng form để quay về màn hình trước.
### Phản biện, bảo vệ và công bố

1. Tuần 14, Trưởng bộ môn vào **Đề Tài & Tiến Độ → Đề tài tốt nghiệp** và phân GVPB khác GVHD. Tuần 15, sinh viên nộp sản phẩm và báo cáo hoàn thiện. Cần bản mới nhất đã đạt ở từng mốc, kể cả bản cuối.
2. SV gửi yêu cầu bảo vệ. GVHD ghi nhận xét, nhập điểm và bấm **Đồng ý và chuyển phản biện**. Với điểm 0, dùng **Xác nhận điểm GVHD**. Khi trả bài để sửa trong lúc chờ GVHD, đề tài trở về **Đang thực hiện**.
3. Tuần 16, GVPB mở **Tổng quan → Chờ phản biện**, nhập PL08, nhận xét, kết luận và xác nhận. Bổ sung sẽ trả bản cuối về cho SV, sau đó cần duyệt lại. Chỉ đề tài được đồng ý mới chờ bảo vệ.
4. Khoa lập hội đồng 3 hoặc 5 thành viên có Chủ tịch, Thư ký và đúng GVPB của từng đề tài. Bấm **Chọn đề tài bảo vệ → Chốt lịch**, chuyển đợt sang **Bắt đầu bảo vệ** rồi mở hội đồng và **Bắt đầu chấm / Tạo phiếu**.
5. Mỗi thành viên mở **Hội Đồng & Chấm Điểm → Phiếu chấm điểm**. Chọn đủ 7 tiêu chí PL09, lưu và xác nhận. Nếu chênh hơn 2 điểm, Chủ tịch hoặc BCN mở lại phiếu để thống nhất. Hệ thống cộng điểm GVHD, điểm PL08 và tất cả điểm PL09 rồi chia cho số thành viên cộng 2, làm tròn 1 chữ số thập phân. Khi đủ điểm và hết chênh lệch vượt ngưỡng, đề tài tự khóa điểm.
6. Cuối ngày bảo vệ, chọn **Hoàn thành và công bố điểm** trên hội đồng. Sinh viên xem kết quả trên đề tài, tải báo cáo đã chỉnh sửa lên. Khoa xác nhận lưu chiểu rồi kết thúc đợt. Mã nguồn và ảnh là thông tin bổ sung.

Khi sinh viên hủy học phần, BCN mở đợt → **Sinh viên tham gia → Hủy tham gia đợt**. Thao tác này chỉ dọn dữ liệu trong đợt đó và giữ tài khoản. Nếu xóa toàn bộ hồ sơ tại **Sinh viên → Actions → Delete**, các đăng ký và đề tài chưa có điểm được dọn trước, tài khoản sinh viên bị vô hiệu hóa. Đề tài do giảng viên đề xuất được trả về ngân hàng. Đề tài đã có điểm (kể cả điểm 0), đã chốt lịch bảo vệ hoặc thuộc đợt kết thúc được giữ để bảo toàn hồ sơ học tập; xóa cả nhóm sẽ bị chặn toàn bộ nếu có một hồ sơ không đủ điều kiện.

</details>

## 2. QUY CHUẨN COMMIT GIT

* `feat:` Tính năng mới (vd: `feat: them model BAOCAO va logic tinh nopTre`)
* `fix:` Sửa lỗi (vd: `fix: sua loi tinh diem trung binh tren phieu cham diem`)
* `docs:` Cập nhật tài liệu (vd: `docs: cap nhat README`)
* `style:` Chỉnh sửa giao diện XML/CSS
* `refactor:` Tối ưu cấu trúc mã nguồn

