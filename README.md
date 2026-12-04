# HỆ THỐNG QUẢN LÝ ĐỒ ÁN TỐT NGHIỆP - KHOA CÔNG NGHỆ SỐ

> **Đề tài tốt nghiệp:** Xây dựng hệ thống quản lý đồ án tốt nghiệp cho sinh viên Khoa Công nghệ số  
> **Trường:** Đại học Sư phạm Kỹ thuật - Đại học Đà Nẵng  
> **Sinh viên thực hiện:** Phan Hồ Nhật Nam  
> **Mã số sinh viên:** 22115053122323 - Lớp: 22T3  
> **Giảng viên hướng dẫn:** ThS. Nguyễn Thị Hà Quyên  
> **Công nghệ sử dụng:** Python, XML views, Odoo 18 và PostgreSQL 16. Giao diện sử dụng web client sẵn có của Odoo.

---

## 1. GIỚI THIỆU HỆ THỐNG

Hệ thống cho phép số hóa toàn diện quy trình quản lý đồ án tốt nghiệp tại Khoa Công nghệ số:
* **Ban Chủ nhiệm Khoa & Bộ môn:** Tạo đợt từ danh sách học phần đã chốt ở trường, cấp tài khoản, duyệt đề xuất, giao đề tài và phân công GVHD, lập hội đồng và lịch bảo vệ.
* **Giảng viên hướng dẫn:** Theo dõi tiến độ định kỳ, xem và nhận xét báo cáo của sinh viên, chấm điểm và xác nhận điều kiện bảo vệ.
* **Hội đồng chấm thi:** Xem báo cáo đề tài được phân công, nhập và xác nhận phiếu của mình; hệ thống tự tính điểm trung bình và tổng kết.
* **Sinh viên:** Xem đợt có tên trong danh sách, chọn hoặc đề xuất đề tài, nộp báo cáo định kỳ, trao đổi với GVHD và nộp hình ảnh sản phẩm lưu chiểu.

Tự động phân công phản biện và xuất phiếu PDF QWeb chưa được triển khai.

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
│   └── database_schema_postgres.sql # Script SQL đặc tả CSDL tham chiếu (chuẩn 3NF)
└── custom_addons/
    └── quanly_datn/                # Module Odoo chính của hệ thống
        ├── __init__.py
        ├── __manifest__.py         # Khai báo metadata và danh sách file XML nạp
        ├── models/                 # Định nghĩa các Model nghiệp vụ theo ERD
        │   ├── __init__.py
        │   ├── to_chuc.py          # Chuyên ngành, Lớp sinh hoạt
        │   ├── nguoi_dung.py       # Kế thừa Người dùng: Sinh viên, Giảng viên
        │   ├── dot_do_an.py        # Đợt đồ án, Đăng ký, Ngân hàng đề tài
        │   ├── de_tai.py           # Đề tài, Hình ảnh demo lưu chiểu
        │   ├── bao_cao.py          # Đợt báo cáo, Nộp báo cáo định kỳ
        │   ├── hoi_dong.py         # Hội đồng, Hội đồng giảng viên, Phiếu chấm điểm
        │   └── tuong_tac.py        # Tin nhắn trao đổi, Thông báo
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
        ├── reports/                # Khung trống, chưa có báo cáo QWeb
        ├── wizard/                 # Hộp thoại thêm sinh viên từ danh sách học phần
        └── static/                 # Biểu tượng module
```

---

### Ánh xạ ERD v11 khi triển khai bằng Odoo

ERD trong PDF mô tả nghiệp vụ. Database chạy được tạo bởi ORM từ `custom_addons/quanly_datn/models/`; `database/database_schema_postgres.sql` là lược đồ logic tham chiếu, không được ứng dụng dùng làm migration. Các bảng Odoo dùng khóa `id` số nguyên và có thêm trường kiểm toán; mã sinh viên, mã giảng viên, mã đợt, mã đề tài vẫn là mã nghiệp vụ duy nhất.

| Thực thể ERD | Bảng triển khai |
| --- | --- |
| VAITRO | `res_groups`; vai trò nghiệp vụ chính ở `res_users.datn_role` |
| NGUOIDUNG | `res_users` và thông tin liên hệ ở `res_partner` |
| CHUYENNGANH | `quanly_chuyennganh` |
| LOPSINHHOAT | `quanly_lopsinhhoat` |
| SINHVIEN | `quanly_sinhvien` |
| GIANGVIEN | `quanly_giangvien` |
| DOTDOAN | `quanly_dotdoan` |
| DOTBAOCAO | `quanly_dotbaocao` |
| DANGKY | `quanly_dangky` |
| NGANHANGDETAI | `quanly_nganhangdetai` |
| DETAI | `quanly_detai` |
| BAOCAO | `quanly_baocao` |
| HINHANHDETAI | `quanly_hinhanhdetai` |
| HOIDONG | `quanly_hoidong` |
| HOIDONGGIANGVIEN | `quanly_hoidonggiangvien` |
| PHIEUCHAMDIEM | `quanly_phieuchamdiem` |
| TINNHAN | `quanly_tinnhan` |
| THONGBAO | `quanly_thongbao` |
| TEPTHONGBAO | `quanly_tepthongbao` |
| NGUOINHANTHONGBAO | `quanly_nguoinhanthongbao` |

Từ `18.0.1.12.0`, tài khoản liên kết của SV/GV và nguồn ngân hàng của đề tài chính thức là khóa ngoại bắt buộc, có `ON DELETE RESTRICT`. Tài khoản ĐATN phải có email; khóa email chuẩn hóa chữ thường và khoảng trắng được ràng buộc duy nhất ở PostgreSQL. Thông tin liên hệ trên hồ sơ là bản đồng bộ với tài khoản. Vai trò chính ưu tiên BCN, rồi Giảng viên, rồi Sinh viên; BCN vẫn kế thừa nhóm Giảng viên của Odoo, còn Sinh viên không được kiêm nhóm cán bộ. Tài khoản hệ thống OdooBot không đại diện người dùng nghiệp vụ.

Tệp tải lên nằm trong `ir_attachment`/filestore. URL báo cáo được tính tự động từ bản ghi và tệp, không nhập tay; quyền tải vẫn theo quyền đọc bản ghi. Ảnh và tệp thông báo phải có tệp hoặc URL; khi tải tệp, hệ thống tự tạo URL. Đây là điều chỉnh lưu trữ theo Odoo, nên trường URL tính toán không dùng `NOT NULL` như cột nhập tay trong lược đồ tham chiếu. `de_tai_chon_id` lưu lựa chọn trước khi giao đề tài; `diem_gvhd_da_nhap` phân biệt điểm 0 đã nhập với chưa nhập.

Migration `18.0.1.12.0` đồng bộ liên hệ cũ, nối nguồn ngân hàng còn thiếu và tạo URL cho báo cáo. Nếu không tìm được một nguồn duy nhất phù hợp, migration đưa bản sao thông tin đề tài cũ vào nguồn Khoa, ghi rõ là dữ liệu chuyển đổi không xác định người đề xuất ban đầu. Migration không đổi điểm, trạng thái bảo vệ, giảng viên hướng dẫn, tên đăng nhập hoặc mật khẩu.

Từ `18.0.1.13.0`, mã nội bộ được cấp khi lưu: đợt `DOT-YYYY-0001`, đề tài chính thức `DT-YYYY-0001`, hội đồng `HD-YYYY-0001`. Mỗi loại có bộ đếm theo năm, dùng PostgreSQL sequence của Odoo. New chỉ hiện **Tự động khi lưu**, không tiêu thụ số. Giao diện và server đều chặn nhập/đổi mã; nhân bản cấp mã mới. Bộ đếm không reset khi nâng cấp; migration giữ nguyên mã cũ và nối tiếp nếu đã có mã theo định dạng mới. Số có thể có khoảng trống khi hủy giao dịch, không được tái sử dụng bằng cách đặt lại bộ đếm.

Mã sinh viên, mã giảng viên, mã lớp, mã chuyên ngành và mã học phần dùng mã trường cấp: nhập lúc tạo, khóa sau khi lưu. MSSV/mã GV tiếp tục làm tên đăng nhập; tên, lịch, thông tin liên hệ và các dữ liệu khác vẫn sửa theo quyền nghiệp vụ.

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

Sinh viên nhập mã sinh viên, giảng viên nhập mã giảng viên; Admin dùng tên đăng nhập hiện tại. Khi mở địa chỉ gốc, sinh viên vào **Sinh viên tham gia**, còn BCN và giảng viên vào **Đề tài tốt nghiệp**. Đường dẫn trực tiếp vẫn mở đúng bản ghi hoặc ứng dụng được yêu cầu.

Đăng ký lớp học phần thực hiện trên cổng của trường. Sau khi chốt danh sách, BCN tạo đợt, bấm **Thêm sinh viên tham gia** và chọn các sinh viên đã đăng ký học phần. Chỉ sinh viên có tên trong danh sách Khoa đã thêm mới thấy đợt trong **Đợt đồ án của tôi**. Tạo hồ sơ ở **Tổ Chức & Người Dùng → Sinh viên / Giảng viên** để Odoo tạo tài khoản theo mã hồ sơ. Email dùng để liên hệ. Cơ sở dữ liệu demo có thể cấu hình mật khẩu tạm chung cho sinh viên qua tham số quản trị `quanly_datn.student_initial_password`. Khi tham số để trống, Odoo tạo mật khẩu ngẫu nhiên và quản trị viên đặt lại trước khi bàn giao. Có thể dùng hồ sơ đã có khi sinh viên tham gia đợt khác.

Giảng viên gửi đề xuất ở **Ngân hàng đề tài**, BCN duyệt rồi bấm **Mở chọn đề tài**. Sinh viên mở **Đợt đồ án của tôi** và chọn giữa hai nhánh. Với đề tài có sẵn, mở ngân hàng và bấm **Chọn đề tài** trên đề tài đã duyệt đúng chuyên ngành. Chính giảng viên đề xuất sẽ hướng dẫn. Với đề xuất riêng, bấm **Tự đề xuất đề tài**; lựa chọn chuyển sang **Chờ duyệt đề xuất** và tự thành **Chờ giao đề tài** sau khi BCN duyệt. BCN mở **Giao đề tài**, chọn GVHD đúng chuyên ngành nếu là đề xuất của sinh viên rồi lưu; mã đề tài được cấp tự động. Nếu nhiều sinh viên chọn cùng một đề tài chung, BCN chọn một người nhận; những sinh viên còn lại sẽ thấy **Cần chọn lại**. Bấm **Bắt đầu thực hiện** sau khi giao đủ đề tài.
GVHD duyệt báo cáo bằng **Đạt yêu cầu / Yêu cầu sửa và nộp lại / Không đạt**; sinh viên tạo bài nộp mới khi cần sửa.
Từ `18.0.1.15.0`, GVHD có thể bấm **Xem bài nộp** ngay tại mốc báo cáo rồi **Nhận xét**, hoặc **Nhập nhận xét** trên bài đang mở trong hộp thoại. Thao tác mở form bài nộp ra màn hình chính để nhập và lưu phản hồi, tránh kế thừa chế độ chỉ xem từ đợt/mốc báo cáo. Quyền sửa cấu hình đợt/mốc vẫn thuộc BCN. Tệp đã nộp không được ghi đè; bài đã dùng để xác nhận bảo vệ tiếp tục khóa nhận xét/đánh giá theo nghiệp vụ.
Từ `18.0.1.16.0`, bài mới nhất bị yêu cầu sửa/không đạt có nút **Sửa và nộp lại** cho chính sinh viên thực hiện. Form mới điền sẵn đề tài, mốc và số phiên bản kế tiếp; sinh viên chọn tệp đã chỉnh sửa rồi lưu. Bản mới chờ duyệt, các bản cũ và phản hồi được giữ nguyên. Khi mở bản cũ, màn hình có thông tin phân biệt và nút **Xem bản mới nhất**, tránh nhầm phản hồi của bản trước với trạng thái bài mới. Form sửa đã cũ sẽ bị chặn nếu đã có bản mới hoặc GVHD đổi kết quả trước khi lưu.
Từ `18.0.1.14.0`, khi BCN tạo mốc báo cáo hoặc thay đổi kế hoạch/hạn nộp, hệ thống gửi thông báo theo đợt; sinh viên xem tại **Thông Báo → Thông báo của tôi**. Sinh viên vào **Đợt Đồ Án → Đợt đồ án của tôi → mở đợt → Nộp báo cáo**, hoặc **Đề Tài & Tiến Độ → Các mốc báo cáo của tôi**. Mỗi mốc hiển thị hạn nộp, trạng thái và bài nộp mới nhất. Bấm **Nộp báo cáo** để mở form đã điền đúng đề tài/mốc, tải PDF/Word và lưu. Sinh viên chỉ thấy mốc của các đợt mình có tên trong danh sách. Đợt chỉ chuyển sang bảo vệ sau khi GVHD đã xét tất cả đề tài và báo cáo của các đề tài được bảo vệ đều đạt.
Sau khi GVHD xác nhận bảo vệ, đề tài ở **Đủ điều kiện chờ bảo vệ**. BCN lập hội đồng và thực hiện **Chốt lịch → Bắt đầu chấm / Tạo phiếu**.
Trước khi bắt đầu chấm, BCN chuyển đợt sang **Giai đoạn bảo vệ**. GVHD lưu điểm hướng dẫn; với điểm 0, dùng **Xác nhận điểm GVHD** để phân biệt với điểm mặc định chưa nhập.
Mỗi thành viên mở phiếu của mình và bấm **Xác nhận điểm**. Khi đủ phiếu xác nhận của mọi thành viên và đã có điểm GVHD, đề tài đó tự chuyển **Đã bảo vệ xong**, khóa điểm và công bố điểm trung bình/tổng kết/xếp loại. Không phải chờ các đề tài khác. BCN dùng **Hoàn thành hội đồng** khi tất cả đề tài đã xong.
Nếu bị từ chối bảo vệ, GVHD dùng **Cho phép bổ sung báo cáo** để sinh viên tiếp tục làm bài.
Sau bảo vệ, sinh viên cập nhật link mã nguồn và nộp ảnh tại **Thư viện ảnh Showcase**; BCN bấm **Xác nhận lưu chiểu** trên đề tài.
Chỉ kết thúc đợt khi đã xử lý đăng ký, hoàn thành hội đồng và xử lý xong đề tài/lưu chiểu. Dữ liệu nghiệp vụ của đợt kết thúc và sản phẩm đã lưu chiểu không được ghi đè.

Các trường điểm, phân công và hồ sơ hiển thị quyền sửa theo vai trò. Không đổi thành viên khi đã có phiếu chấm, không đổi trọng số của đợt đã có điểm khóa.
Phiếu đã xác nhận không được sửa hoặc hủy xác nhận, kể cả khi các thành viên khác chưa chấm xong. Chỉ GVHD được xác nhận điều kiện bảo vệ; BCN không thấy nút xác nhận thay GVHD. Thông báo theo đợt đồng bộ sinh viên đã duyệt, GVHD và thành viên hội đồng liên quan.

Khi sinh viên hủy học phần, BCN mở đợt → **Sinh viên tham gia → Hủy tham gia đợt**. Thao tác này chỉ dọn dữ liệu trong đợt đó và giữ tài khoản. Nếu xóa toàn bộ hồ sơ tại **Sinh viên → Actions → Delete**, các đăng ký và đề tài chưa có điểm được dọn trước, tài khoản sinh viên bị vô hiệu hóa. Đề tài do giảng viên đề xuất được trả về ngân hàng. Đề tài đã có điểm (kể cả điểm 0), đã chốt lịch bảo vệ hoặc thuộc đợt kết thúc được giữ để bảo toàn hồ sơ học tập; xóa cả nhóm sẽ bị chặn toàn bộ nếu có một hồ sơ không đủ điều kiện.

Bộ dữ liệu kiểm thử thay mới ngày **01/12/2026** trên `datn_db`: 3 chuyên ngành, 6 lớp, 12 giảng viên, 66 sinh viên, 5 đợt ở đủ giai đoạn, 72 đề xuất, 42 đề tài chính thức, 120 báo cáo PDF hợp lệ và 9 hội đồng. Mật khẩu ban đầu của SV/GV mới là `123456`; đăng nhập bằng MSSV/mã GV. Danh sách tài khoản và các bản ghi để test ngay nằm ở mục 1–2 của [DANH_SACH_TEST_CASE.md](DANH_SACH_TEST_CASE.md).

`data/reset_test_dataset.py` là công cụ bảo trì **xóa và thay toàn bộ dữ liệu nghiệp vụ** theo yêu cầu rõ ràng. Công cụ không tự chạy khi cài/nâng cấp module; phải truyền chính xác tên database và chỉ commit sau khi kiểm tra dữ liệu thành công. Trước mỗi lần dùng phải sao lưu PostgreSQL cùng filestore, dựng thử trên bản sao và dừng web khi thay dữ liệu chính. Công cụ giữ Admin, cấu hình và bộ đếm mã; không đặt lại ID PostgreSQL. Không dùng công cụ này để chuẩn bị từng ca test thông thường.

Để kiểm tra bộ dữ liệu hiện tại mà không tạo bản ghi thử:

```bash
docker compose exec -T web python3 /mnt/extra-addons/quanly_datn/data/check_actor_http.py datn_db 8069
docker compose exec -T web python3 /mnt/extra-addons/quanly_datn/data/check_test_dataset_http.py datn_db 8069
```

Để kiểm tra các ca có ghi/xóa, phục hồi bản sao database và filestore vào database thử nghiệm riêng rồi chạy:

```bash
docker compose exec -T web bash -c "odoo shell -d TEN_DATABASE_THU < /mnt/extra-addons/quanly_datn/data/check_workflow.py"
docker compose exec -T web bash -c "odoo shell -d TEN_DATABASE_THU < /mnt/extra-addons/quanly_datn/data/check_full_cycle.py"
docker compose exec -T web bash -c "odoo shell -d TEN_DATABASE_THU < /mnt/extra-addons/quanly_datn/data/check_defense_completion.py"
docker compose exec -T web bash -c "odoo shell -d TEN_DATABASE_THU < /mnt/extra-addons/quanly_datn/data/check_actor_ui.py"
```

Script kiểm tra ORM không gọi `commit`, nên các bản ghi thử được rollback khi thoát Odoo shell; số sequence PostgreSQL đã cấp vẫn được tiêu thụ. Chỉ chạy các bài có tạo dữ liệu trên database thử nghiệm riêng. `check_erd_http.py` có lưu bản ghi thử; không chạy trên database chính. `generate_sample_data.py` là bộ mẫu cũ tối giản, không được dùng để ghi đè bộ dữ liệu hiện tại. Mật khẩu tạm chung dành cho dữ liệu kiểm thử.

## 5. QUY CHUẨN COMMIT GIT

* `feat:` Tính năng mới (vd: `feat: them model BAOCAO va logic tinh nopTre`)
* `fix:` Sửa lỗi (vd: `fix: sua loi tinh diem trung binh tren phieu cham diem`)
* `docs:` Cập nhật tài liệu (vd: `docs: cap nhat README`)
* `style:` Chỉnh sửa giao diện XML/CSS
* `refactor:` Tối ưu cấu trúc mã nguồn

