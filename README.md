# HỆ THỐNG QUẢN LÝ ĐỒ ÁN TỐT NGHIỆP - KHOA CÔNG NGHỆ SỐ

> **Đề tài tốt nghiệp:** Xây dựng hệ thống quản lý đồ án tốt nghiệp cho sinh viên Khoa Công nghệ số  
> **Trường:** Đại học Sư phạm Kỹ thuật - Đại học Đà Nẵng  
> **Sinh viên thực hiện:** Phan Hồ Nhật Nam  
> **Mã số sinh viên:** 22115053122323 - Lớp: 22T3  
> **Giảng viên hướng dẫn:** ThS. Nguyễn Thị Hà Quyên  
> **Công nghệ sử dụng:** Python, XML views, Odoo 18 và PostgreSQL 16. Giao diện sử dụng web client sẵn có của Odoo.

---

## 1. Quy trình từ phiên bản 18.0.6.0.0

Mở [Tổng quan](http://localhost:8069/odoo/quan-ly-do-an). Mỗi tài khoản thấy các việc phù hợp với phân công, sắp theo hạn gần nhất. Giờ trên Tổng quan và trong thông báo lịch bảo vệ là giờ Việt Nam. Đặt múi giờ tài khoản Odoo thành Asia/Ho_Chi_Minh để các trường ngày giờ trên form hiển thị cùng múi giờ.

### Mã đợt đồ án

Một học kỳ có một đợt chung. Đợt HK2 năm học 2026 - 2027 có mã `2627-2`. Kỳ hè dùng `H`. Năm học, học kỳ và mã đợt cố định sau khi lưu. Đợt dùng chung GVHD, ngân hàng đề tài, lịch, mốc báo cáo và hội đồng. Mỗi đăng ký mang mã **5505141 · Cử nhân · 10 tín chỉ** hoặc **5505323 · Kỹ sư · 12 tín chỉ**.

### Chuẩn bị và đăng ký

1. **Admin** mở **Tổ chức & người dùng → Năm học → Mới**, nhập năm bắt đầu. Hệ thống gợi ý năm kết thúc kế tiếp. Tại **Hồ sơ Giảng viên**, lưu hồ sơ rồi cấp quyền **Trưởng bộ môn** hoặc **Lãnh đạo khoa**. Người được cấp quyền vẫn có thể hướng dẫn, đề xuất và chấm khi được phân công.
2. **Trưởng bộ môn** bấm **Tạo đợt**, chọn năm học, học kỳ và ngày bắt đầu. Có thể bổ sung thời gian bảo vệ sau.
3. Tích chọn GVHD trong đợt. Tại tab **Sinh viên**, chọn **Nhập từ Excel** hoặc **Thêm sinh viên có sẵn**. Chọn **Tất cả**, **Cử nhân** hoặc **Kỹ sư** để xem danh sách tương ứng.
   - Khi thêm hồ sơ có sẵn, chọn học phần rồi tích các sinh viên cần thêm.
   - [Mẫu Excel](custom_addons/quanly_datn/static/templates/danh_sach_hoc_phan.xlsx) gồm MSSV, họ tên, ngày sinh, lớp, email và mã học phần. Nếu danh sách chỉ có một hệ và thiếu cột mã hoặc có ô mã trống, chọn **Cử nhân** hoặc **Kỹ sư** cho cả danh sách. Với cả hai hệ, chọn **Đọc mã từ Excel** và điền mã từng dòng hoặc tách thành hai file.
   - Tài khoản mới dùng MSSV và mật khẩu được cấp. Hồ sơ có sẵn giữ nguyên mật khẩu. Dòng trùng cùng học phần được bỏ qua. Nếu mã trong file khác hệ đã chọn, cùng MSSV có dữ liệu khác nhau hoặc đăng ký hai hệ, sửa lỗi và kiểm tra lại trước khi xác nhận.
4. Bấm **Tính lại** rồi **Áp dụng hạn mức** sau khi thay đổi danh sách. Với 108 sinh viên và 10 GVHD, mức bình quân là 10,8. Làm tròn xuống và cộng trừ 2 cho khoảng 8–12 đề tài. Mức tối thiểu không âm. Tối đa 12 sinh viên cho mỗi GVHD, gồm cả suất đang giữ. GVHD có thể dùng tên đề tài cũ của mình ở đợt khác. Khi lưu, đề tài vào ngân hàng ngay.
5. Đặt hạn và **Mở chọn đề tài** khi đủ đề tài khả dụng. Trưởng bộ môn có thể nhắc riêng GVHD dưới mức tối thiểu. Sinh viên chọn GVHD, sau đó chọn đề tài còn trống để nhận ngay hoặc chọn **Sinh viên tự đề xuất đề tài**. Đề xuất riêng giữ một suất trong lúc chờ duyệt hoặc chỉnh sửa. Trưởng bộ môn có thể đổi GVHD khi duyệt. Từ chối sẽ trả suất.
6. Qua hạn, server khóa đăng ký ngay. Tác vụ định kỳ mỗi phút phân ngẫu nhiên đề tài trống, giữ lại các đề xuất đang xét. Khi thiếu đề tài, bổ sung nguồn hoặc tăng hạn mức rồi bấm **Phân đề tài còn trống**. Có thể gia hạn khi còn ở bước đăng ký. Sau hạn và khi đã giao đủ, bấm **Bắt đầu thực hiện**.

### Báo cáo, bảo vệ và lưu chiểu

- Trưởng bộ môn tạo từng mốc tại **Tạo mốc báo cáo**. PL02, PL03, ERD, slide và quyển cuối đều dùng chung mốc. Chọn người duyệt, thời gian nhận, bản mềm, bản cứng, cho phép nộp trễ và bắt buộc để xét bảo vệ. Chỉ một mốc được đánh dấu là quyển cuối.
- Sinh viên có thể nộp nhiều tệp, lưu nháp, thu hồi khi đủ điều kiện và sửa theo phiên bản. Với bản cứng, sinh viên gửi bài trên hệ thống, đến Khoa nộp và ký tên. Admin in danh sách từ mốc và xác nhận nhận bản cứng từng bài hoặc theo nhóm. Mốc yêu cầu bản cứng chỉ được đánh giá đạt sau khi Admin xác nhận.
- Khi các mốc bắt buộc và quyển cuối đạt, sinh viên gửi yêu cầu. GVHD nhập điểm, nhận xét và quyết định bảo vệ. Sau khi đồng ý, không có vòng từ chối khác.
- **Trưởng bộ môn** vào **Hội đồng → Mới → Thành viên hội đồng**, bấm **Chọn giảng viên**, tích chọn nhiều người rồi xác nhận. Chọn một Chủ tịch, một Thư ký và các Ủy viên. Tổng số thành viên là 3 hoặc 5.
- Khi có người ngoài trường, tích **Mời đại diện doanh nghiệp** và chọn người đã có hoặc nhập thông tin người mới. Khách mời chiếm một vị trí Ủy viên trong tổng số 3 hoặc 5 người. Tài khoản mới được tạo khi lưu hội đồng. Bỏ tích trước khi lưu sẽ hủy lời mời. Xóa một thành viên đã lưu chỉ gỡ họ khỏi hội đồng này. **Admin** quản lý tài khoản từ lối tắt **Doanh nghiệp**. Khách xem lịch, tải báo cáo cuối đã duyệt và chấm phiếu hội đồng cho đề tài được phân công.
- Thêm đề tài vào hội đồng sau khi chọn đủ thành viên. GVHD của bất kỳ đề tài nào trong hội đồng đều không được tham gia hội đồng đó. Trong **Đề tài và phản biện**, chọn một giảng viên nội bộ của hội đồng cho từng đề tài hoặc bấm **Phân công GVPB tự động**. Hệ thống giữ các lựa chọn thủ công và ưu tiên người đang có ít đề tài nhất.
- Hạn mức phản biện mỗi người bằng số đề tài cần phản biện của hội đồng chia lấy phần nguyên cho số giảng viên nội bộ, cộng trừ mức chênh lệch (mặc định 2). Cận dưới tối thiểu bằng 0. Trưởng bộ môn điều chỉnh chênh lệch khi còn dự thảo. Trước khi chốt lịch, mỗi đề tài phải có GVPB và từng giảng viên phải nằm trong hạn mức.
- Lãnh đạo khoa duyệt hội đồng và chốt lịch. Khi mở chấm, mỗi thành viên xác nhận một phiếu hội đồng theo 7 tiêu chí. Nếu điểm giữa các thành viên chênh hơn 2, Chủ tịch hoặc Trưởng bộ môn mở lại phiếu để thống nhất. Thư ký ghi biên bản.
- **GVPB** chấm thêm một phiếu riêng trong **Tổng quan → Phản biện của tôi**. Phiếu có 6 tiêu chí với điểm tối đa lần lượt là 1, 2, 3, 1, 2 và 1. Điểm tổng kết bằng **(trung bình phiếu hội đồng + điểm GVHD + điểm GVPB) / 3**. Hệ thống chỉ làm tròn một chữ số thập phân sau phép tính cuối. Ví dụ 8, 9 và 7,5 cho kết quả 8,2.
- Các kết quả đã khóa trước nâng cấp giữ điểm quyển lịch sử. Đề tài chưa khóa trong hội đồng đã chốt lịch được phân GVPB theo vòng, bắt đầu từ mã giảng viên nhỏ nhất. Nếu hội đồng đang chấm, hệ thống tạo phiếu phản biện trống.
- Chủ tịch chốt kết quả, Lãnh đạo khoa công bố. Sinh viên đạt nộp lưu chiểu, GVHD duyệt nội dung, Admin xác nhận. Trưởng bộ môn chuyển đợt sang lưu chiểu. Lãnh đạo khoa kết thúc khi mọi hồ sơ đã được xử lý. Xuất Excel từ form đợt. Có thể in phiếu cá nhân và danh sách ký nhận từ menu In của bản ghi tương ứng.

Trong đợt đã kết thúc, Trưởng bộ môn mở tab **Sinh viên** để xem điểm tổng kết và xếp loại ở cột **Kết quả**. Bấm vào dòng sinh viên để xem ba điểm thành phần đã công bố cho đợt đó. Bấm **Đóng** để quay lại danh sách với bộ lọc hiện tại, hoặc chọn **Hồ sơ đăng ký** để xem chi tiết đăng ký.

### Cài đặt và kiểm thử

Dự án dùng Odoo 18, PostgreSQL 16 và một database `datn_db`. Schema `erd` hiển thị tài khoản đồ án theo sáu vai trò Admin, Lãnh đạo khoa, Trưởng bộ môn, Giảng viên, Sinh viên và Đại diện doanh nghiệp. Từ 18.0.4.2.0, học vị, trạng thái, vai trò hội đồng và xếp loại dùng nhãn tiếng Việt. Từ 18.0.4.4.0, `SINHVIEN` và `GIANGVIEN` trong `erd` dùng `maSV` và `maGV` làm khóa chính. Odoo vẫn dùng ID nội bộ trong `public`. Xem [sơ đồ và truy vấn kiểm tra](database/README.md). Phiên bản 18.0.4.3.0 cho phép đăng nhập ngay với mật khẩu được cấp. Khi nâng cấp, sao lưu database và filestore, dừng web, chạy cập nhật rồi khởi động lại.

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

Khoa Công nghệ số tổ chức một đợt đồ án mỗi học kỳ. Mỗi tài khoản thấy các tác vụ theo quyền được cấp.

* **Admin** quản lý năm học, tài khoản, phân quyền và xác nhận bản cứng.
* **Trưởng bộ môn** tạo đợt chung, nhập sinh viên, phân công GVHD, áp dụng hạn mức, mở chọn đề tài, xét đề xuất sinh viên, lập mốc báo cáo và hội đồng.
* **Lãnh đạo khoa** chốt lịch, xác nhận kết quả hội đồng và kết thúc đợt.
* **Giảng viên hướng dẫn** đưa đề tài vào ngân hàng, theo dõi tiến độ, chấm điểm và xét điều kiện bảo vệ.
* **Thành viên hội đồng** chấm khi bảo vệ và thống nhất điểm quyển báo cáo.
* **Sinh viên** chọn giảng viên, chọn hoặc đề xuất đề tài, nộp báo cáo và lưu chiểu.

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

Kiểm tra danh sách chung và hai bộ lọc **Cử nhân**, **Kỹ sư**. Import lại cùng file và đối chiếu số dòng bỏ qua. Thử đăng ký một đề tài bằng hai sinh viên khác nhau. Chỉ người đăng ký thành công trước được nhận đề tài. Xem thêm [kịch bản kiểm thử](DANH_SACH_TEST_CASE.md).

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

