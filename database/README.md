# PostgreSQL cho module 18.0.6.0.0

Trong pgAdmin mở **datn_db → Schemas → erd → Tables**. Chọn **Refresh** sau khi nâng cấp. Schema có 25 bảng, 170 cột, 25 khóa chính và 45 khóa ngoại. Một tài khoản Admin có thể liên kết hồ sơ giảng viên. Vai trò trong hội đồng nằm ở HOIDONGGIANGVIEN.

Odoo ghi vào `public`. Trigger `datnerd` đồng bộ sang `erd` cùng giao dịch. Không nhập dữ liệu trực tiếp vào bảng đích. Tệp thực tế nằm trong filestore và ir.attachment. Báo cáo nhiều tệp có URL đại diện trong ERD, danh sách đầy đủ nằm tại Odoo. Thông tin xác thực không được sao chép.

## Cách đọc khóa chính

Mỗi cặp năm học và học kỳ có một đợt chung, ví dụ `2627-2`. Bảng `HOCPHAN` có hai mã cố định. `DANGKY.maHocPhan` tham chiếu `HOCPHAN.maHocPhan`, còn khóa chính của `DANGKY` là cặp `maDot`, `maSV`. Hạn mức của GVHD áp dụng cho cả đợt. Khi nâng cấp, hệ thống giữ học phần trên từng đăng ký cũ. Nếu có nhiều đợt cùng học kỳ, quá trình nâng cấp dừng để tránh gộp nhầm lịch và dữ liệu.

Các bảng sau dùng mã nghiệp vụ làm khóa chính. Mã lưu dưới dạng chuỗi nên `00123451` vẫn có đủ hai số 0 đầu. Khi sửa mã ở nguồn, các khóa ngoại trong ERD cập nhật theo.

| Bảng | Khóa chính |
|---|---|
| SINHVIEN | `maSV` |
| GIANGVIEN | `maGV` |
| CHUYENNGANH | `maChuyenNganh` |
| LOPSINHHOAT | `maLop` |
| NAMHOC | `nienKhoa` tạo từ `namBatDau` và `namKetThuc` |
| DOTDOAN | `maDot` |
| HOCPHAN | `maHocPhan` |
| DETAI | `maDeTai` |
| HOIDONG | `maHoiDong` |
| DOANHNGHIEP | `maDN` |
| PHIEUPHANBIEN | `maDeTai` của đề tài được phản biện |

Năm bảng dùng khóa ghép để thể hiện quy tắc duy nhất.

| Bảng | Các cột của khóa chính | Mỗi dòng tương ứng với |
|---|---|---|
| DANGKY | `maDot`, `maSV` | Một sinh viên trong một đợt |
| GIANGVIENDOTDOAN | `maDot`, `maGV` | Một giảng viên và hạn mức trong đợt |
| HOIDONGGIANGVIEN | `maHoiDong`, `idNguoiDung` | Một thành viên của hội đồng |
| PHIEUCHAMDIEM | `maDeTai`, `maHoiDong`, `idNguoiDung` | Một phiếu của thành viên hội đồng cho một đề tài |
| BAOCAO | `maDeTai`, `idDotBaoCao`, `phienBan` | Một lần nộp của đề tài tại một mốc |

`DETAI` tham chiếu cả cặp `(maDot, maSV)` của `DANGKY` và đặt ràng buộc duy nhất trên cặp này. Một sinh viên có thể tham gia nhiều đợt, mỗi đợt nhận tối đa một đề tài. `maGVHuongDan` phân biệt người hướng dẫn với `maGVDeXuat` trong ngân hàng đề tài.

`idNguoiDung` liên kết tài khoản với hồ sơ, kể cả khi đổi email. `idVaiTro` là mã vai trò dạng chữ. `idDotBaoCao` giữ liên kết với bài nộp khi đổi thứ tự mốc. Đề xuất trong ngân hàng chưa có mã đề tài chính thức. Tin nhắn, thông báo, ảnh và tệp cũng cần mã riêng. Bảng người nhận giữ khóa riêng vì liên kết đến tài khoản có thể tạm để trống khi gỡ vai trò.

Mỗi thành viên hội đồng có đúng một trong hai mã `maGV` hoặc `maDN`. Mỗi người chấm một phiếu hội đồng cho mỗi đề tài. `DETAI.maGVPhanBien` lưu giảng viên nội bộ được phân công thêm phiếu phản biện. `HOIDONG.chenhLechPhanBien` lưu mức điều chỉnh hạn mức.

Với kết quả mới, ba thành phần là điểm trung bình hội đồng, điểm GVHD và `diemGVPB`. Các đề tài đã khóa trước khi nâng cấp có `diemLichSu` bằng true và giữ nguyên `diemQuyen`.

### Tra cứu sinh viên và đề tài theo đợt

```sql
SELECT dk."maDot", sv."maSV", u."hoTen", sv."maLop",
       dt."maDeTai", dt."tenDeTai", dt."maGVHuongDan", gv."hoTen" AS "tenGVHD"
FROM erd."DANGKY" dk
JOIN erd."SINHVIEN" sv USING ("maSV")
JOIN erd."NGUOIDUNG" u ON u."idNguoiDung" = sv."idNguoiDung"
LEFT JOIN erd."DETAI" dt USING ("maDot", "maSV")
LEFT JOIN erd."GIANGVIEN" g ON g."maGV" = dt."maGVHuongDan"
LEFT JOIN erd."NGUOIDUNG" gv ON gv."idNguoiDung" = g."idNguoiDung"
ORDER BY dk."maDot", sv."maSV";
```

## Quy ước dữ liệu trong ERD

Tên bảng viết hoa liền, tên cột và mã vai trò dùng camelCase. Tên ràng buộc, chỉ mục, hàm đồng bộ và nhãn lựa chọn đều không dùng dấu gạch dưới. Các giá trị như `Tiến sĩ`, `Thạc sĩ`, `Chủ tịch Hội đồng` và `Xuất sắc` được lưu trực tiếp trong `erd`. Hai nhãn lịch sử `Chờ phản biện` và `Phản biện` chỉ có trên các hệ thống nâng cấp từ quy trình cũ.

Tên tệp hiển thị trong ERD dùng dấu gạch ngang. Tham số trong liên kết tải tệp nội bộ dùng mã URL `%5F` cho dấu gạch dưới. Odoo giữ nguyên tệp gốc, mã kỹ thuật trong `public`, địa chỉ email, nội dung người dùng nhập và liên kết bên ngoài.

```sql
SELECT "maGV", "hocHamHocVi", "hanMucHuongDan"
FROM erd."GIANGVIEN" ORDER BY "maGV";
```

## Vai trò và tài khoản đồ án

Trong pgAdmin, mở Query Tool của `datn_db` và chạy hai truy vấn dưới đây để xem danh mục vai trò và danh sách người dùng.

```sql
SELECT v."idVaiTro", v."tenVaiTro", count(u."idNguoiDung") AS "soTaiKhoan"
FROM erd."VAITRO" v LEFT JOIN erd."NGUOIDUNG" u USING ("idVaiTro")
GROUP BY v."idVaiTro", v."tenVaiTro" ORDER BY v."idVaiTro";

SELECT u."idNguoiDung", u."hoTen", u."email", v."tenVaiTro", u."trangThai"
FROM erd."NGUOIDUNG" u JOIN erd."VAITRO" v USING ("idVaiTro")
ORDER BY u."hoTen";
```

| Mã vai trò trong Odoo | Mã trong ERD | Tên trong ERD |
|---|---|---|
| `bcn` | `admin` | Admin |
| `tbm` | `truongBoMon` | Trưởng bộ môn |
| `ldk` | `lanhDaoKhoa` | Lãnh đạo khoa |
| `giang_vien` | `giangVien` | Giảng viên |
| `sinh_vien` | `sinhVien` | Sinh viên |
| `doanh_nghiep` | `doanhNghiep` | Đại diện doanh nghiệp |

Mỗi người có một dòng theo vai trò chính. Admin kiêm giảng viên có mã `admin` và liên kết với hồ sơ `GIANGVIEN` bằng `idNguoiDung`. Phân quyền dựa trên các nhóm Odoo, cho phép giảng viên kiêm nhiệm. Tài khoản nghiệp vụ bị khóa vẫn hiển thị với trạng thái `Tạm khóa`.

Tài khoản kỹ thuật và tài khoản chưa có vai trò đồ án chỉ nằm trong `public`. Khi gỡ vai trò cuối cùng, ERD vẫn lưu lịch sử tin nhắn, thông báo và báo cáo. Trường tham chiếu người gửi hoặc nhận được để trống trong ERD và đồng bộ lại khi tài khoản được cấp lại vai trò. Liên kết gốc vẫn nằm trong `public`.

## Quan hệ giữa các bảng

Sơ đồ rút gọn hiển thị các khóa của nhóm đăng ký, hướng dẫn và chấm điểm. Nhãn trên mỗi đường nối là cột hoặc nhóm cột tham chiếu.

```mermaid
erDiagram
    SINHVIEN {
        varchar maSV PK
        varchar idNguoiDung FK,UK
        varchar maLop FK
        date ngaySinh
    }
    GIANGVIEN {
        varchar maGV PK
        varchar idNguoiDung FK,UK
        varchar maChuyenNganh FK
        varchar hocHamHocVi
        int hanMucHuongDan
    }
    DANGKY {
        varchar maDot PK,FK
        varchar maSV PK,FK
    }
    GIANGVIENDOTDOAN {
        varchar maDot PK,FK
        varchar maGV PK,FK
    }
    DETAI {
        varchar maDeTai PK
        varchar maDot FK
        varchar maSV FK
        varchar maGVHuongDan FK
        varchar maGVPhanBien FK
        varchar maHoiDong FK
        varchar idNganHangDeTai FK,UK
    }
    BAOCAO {
        varchar maDeTai PK,FK
        varchar idDotBaoCao PK,FK
        int phienBan PK
    }
    DOANHNGHIEP {
        varchar maDN PK
        varchar idNguoiDung FK,UK
    }
    HOIDONGGIANGVIEN {
        varchar maHoiDong PK,FK
        varchar idNguoiDung PK,FK
        varchar maGV FK
        varchar maDN FK
    }
    PHIEUCHAMDIEM {
        varchar maDeTai PK,FK
        varchar maHoiDong PK,FK
        varchar idNguoiDung PK,FK
        varchar maGV FK
    }
    PHIEUPHANBIEN {
        varchar maDeTai PK,FK
    }
    NGUOIDUNG ||--o| DOANHNGHIEP : idNguoiDung
    NGUOIDUNG ||--o{ HOIDONGGIANGVIEN : idNguoiDung
    DOANHNGHIEP |o--o{ HOIDONGGIANGVIEN : maDN
    GIANGVIEN |o--o{ DETAI : maGVPhanBien
    DETAI ||--o| PHIEUPHANBIEN : maDeTai
    GIANGVIEN |o--o{ PHIEUCHAMDIEM : maGV
    VAITRO ||--o{ NGUOIDUNG : idVaiTro
    NGUOIDUNG ||--o| GIANGVIEN : idNguoiDung
    CHUYENNGANH ||--o{ GIANGVIEN : maChuyenNganh
    CHUYENNGANH ||--o{ LOPSINHHOAT : maChuyenNganh
    NGUOIDUNG ||--o| SINHVIEN : idNguoiDung
    LOPSINHHOAT |o--o{ SINHVIEN : maLop
    NAMHOC ||--o{ DOTDOAN : nienKhoa
    DOTDOAN ||--o{ DOTBAOCAO : maDot
    SINHVIEN ||--o{ DANGKY : maSV
    DOTDOAN ||--o{ DANGKY : maDot
    DOTDOAN ||--o{ NGANHANGDETAI : maDot
    CHUYENNGANH ||--o{ NGANHANGDETAI : maChuyenNganh
    GIANGVIEN |o--o{ NGANHANGDETAI : maGVDeXuat
    SINHVIEN |o--o{ NGANHANGDETAI : maSVDeXuat
    DOTDOAN ||--o{ HOIDONG : maDot
    CHUYENNGANH ||--o{ HOIDONG : maChuyenNganh
    DANGKY ||--o| DETAI : "maDot, maSV"
    NGANHANGDETAI ||--o| DETAI : idNganHangDeTai
    GIANGVIEN ||--o{ DETAI : maGVHuongDan
    HOIDONG |o--o{ DETAI : maHoiDong
    DETAI ||--o{ BAOCAO : maDeTai
    DOTBAOCAO ||--o{ BAOCAO : idDotBaoCao
    DETAI ||--o{ HINHANHDETAI : maDeTai
    HOIDONG ||--o{ HOIDONGGIANGVIEN : maHoiDong
    GIANGVIEN |o--o{ HOIDONGGIANGVIEN : maGV
    DETAI ||--o{ PHIEUCHAMDIEM : maDeTai
    HOIDONGGIANGVIEN ||--o{ PHIEUCHAMDIEM : "maHoiDong, idNguoiDung"
    DETAI ||--o{ TINNHAN : maDeTai
    NGUOIDUNG |o--o{ TINNHAN : idNguoiGui
    NGUOIDUNG |o--o{ THONGBAO : idNguoiGui
    DOTDOAN |o--o{ THONGBAO : maDot
    THONGBAO ||--o{ TEPTHONGBAO : idThongBao
    THONGBAO ||--o{ NGUOINHANTHONGBAO : idThongBao
    NGUOIDUNG |o--o{ NGUOINHANTHONGBAO : idNguoiNhan
    GIANGVIEN ||--o{ GIANGVIENDOTDOAN : maGV
    DOTDOAN ||--o{ GIANGVIENDOTDOAN : maDot
    NGUOIDUNG |o--o{ BAOCAO : idNguoiNhan
```

## Kiểm tra sau khi nâng cấp

```sql
SELECT current_database(), table_schema, count(*)
FROM information_schema.tables
WHERE table_schema IN ('erd','public') AND table_type = 'BASE TABLE'
GROUP BY table_schema;

SELECT count(*) AS active_triggers FROM pg_trigger
WHERE tgname = 'datnerd' AND tgenabled = 'O';

SELECT "maDeTai","diemGVHD","diemHoiDongTB","diemQuyen","diemTongKet"
FROM erd."DETAI" WHERE "daKhoaDiem";
```

[SQL cài mới](../custom_addons/quanly_datn/sql/erd.sql), [SQL phản biện](../custom_addons/quanly_datn/sql/review.sql) và [ánh xạ từng cột](../custom_addons/quanly_datn/erd.py) dùng cùng quy ước. Khi nâng cấp module, Odoo chạy các bước còn thiếu theo phiên bản. [Bước 18.0.4.2.0](../custom_addons/quanly_datn/migrations/18.0.4.2.0/post-migrate.py) đổi nhãn và cập nhật khóa vai trò. [Bước 18.0.4.4.0](../custom_addons/quanly_datn/migrations/18.0.4.4.0/post-migrate.py) chuyển khóa tại chỗ, cập nhật các ràng buộc và đồng bộ lại 20 bảng từ Odoo. Bước 18.0.4.5.0 tạo NAMHOC từ các năm học hiện có, giữ nguyên mã học phần cũ và đồng bộ 5 vai trò. Bước 18.0.6.0.0 thêm đại diện doanh nghiệp, phân công và phiếu phản biện. Không chạy SQL tạo schema thủ công trong database Odoo. Trên database độc lập, dùng `database_schema_postgres.sql` với psql.

[Kiểm thử nghiệp vụ và ERD](../custom_addons/quanly_datn/data/check_school_flow.py) đối chiếu tên cột của các bảng đồng bộ, kiểm tra khóa ngoại và kết quả tính điểm trên database thử. PDF v11 mô tả cấu trúc cũ gồm 20 bảng.

<details>
<summary>Tài liệu trước khi chuyển sang quy trình 18.0.4.0.0</summary>

# Database Odoo theo ERD v11

Từ phiên bản `18.0.2.1.0`, database chỉ cài `base`, `web` và `quanly_datn`.
`web` cung cấp giao diện và là phụ thuộc bắt buộc của module. Cấu hình
`skip_auto_install = True` ngăn Odoo tự cài thêm các module không được chọn.
Không cần `mail`, `calendar`, `discuss`, SMS hoặc IAP. Lịch bảo vệ dùng calendar
view của `web`, thông báo và trao đổi dùng bảng riêng của module.

Từ `18.0.2.2.0`, chỉ ứng dụng **Quản lý đồ án** xuất hiện trong menu. Ba menu
Apps/Settings/Tests của base được ẩn bằng `views/app_scope_views.xml`; không sửa
source Odoo, không tạo bảng mới và không gỡ lõi đăng nhập/giao diện. Menu cá nhân
vẫn phục vụ đổi mật khẩu/đăng xuất. Các module có trong danh mục Odoo nhưng chưa
cài không phải ứng dụng đang chạy trong database.

## Xem ERD v11 trong pgAdmin

Từ bản `18.0.3.1.0`, mở **datn_db → Schemas → erd → Tables**. Chọn **Refresh** ở Schemas nếu vừa nâng cấp. Có 20 bảng vật lý, 138 cột, 20 khóa chính, 33 khóa ngoại và 12 cột UNIQUE. Tên bảng và tên cột giữ nguyên chữ hoa/thường trong ERD, không có dấu gạch dưới. Dùng dấu ngoặc kép trong SQL để PostgreSQL giữ đúng tên.

```sql
SELECT * FROM erd."DANGKY" ORDER BY "idDangKy";

SELECT r."idDangKy", s."maSV", u."hoTen", d."tenDot", r."trangThai", r."ngayDangKy"
FROM erd."DANGKY" r
JOIN erd."SINHVIEN" s USING ("idSinhVien")
JOIN erd."NGUOIDUNG" u USING ("idNguoiDung")
JOIN erd."DOTDOAN" d USING ("idDotDoAn")
ORDER BY s."maSV";
```

Trong pgAdmin, tạo sơ đồ quan hệ từ riêng schema `erd`. Bảng `DANGKY` gồm `idDangKy`, `idSinhVien`, `idDotDoAn`, `trangThai`, `ngayDangKy`. Mỗi cặp sinh viên và đợt chỉ xuất hiện một lần. `DETAI.idDangKy` là khóa ngoại duy nhất đến đăng ký.

### Dữ liệu được ghi như thế nào

- Nhập và chỉnh sửa dữ liệu trong Odoo. Các bảng nguồn trong `public` giữ ID số, trường kỹ thuật, hồ sơ PL02/03 và điểm phản biện. Ví dụ, `public.dangky` vẫn có 15 cột. Các bảng trong `erd` dành cho truy vấn, đối chiếu và báo cáo có quyền truy cập phù hợp. Sửa trực tiếp ở `erd` sẽ làm hai phía lệch nhau. Quyền truy cập qua SQL tách biệt với quy tắc phân quyền của giao diện Odoo.
- [Mã đồng bộ](../custom_addons/quanly_datn/erd.py) nạp dữ liệu sẵn có khi cài hoặc nâng cấp. Trigger PostgreSQL cập nhật từng bản ghi trong cùng giao dịch INSERT, UPDATE, DELETE của Odoo, gồm cả liên hệ và tài khoản. Hai phía cùng hoàn tác khi giao dịch thất bại. Giữ nguyên ID dưới dạng chuỗi. Các khóa ngoại được kiểm tra khi giao dịch kết thúc. Tránh TRUNCATE, tắt trigger hoặc khôi phục riêng một schema.
- Tài khoản lõi chưa có vai trò đồ án được gán vai trò kỹ thuật `he_thong`. Odoo phụ trách xác thực. `matKhau` để NULL, không sao chép thông tin xác thực. Tệp vẫn ở Odoo và truy cập bằng URL theo quyền.
- [SQL gốc](../custom_addons/quanly_datn/sql/erd.sql) dùng VARCHAR cho ID, TIMESTAMP WITHOUT TIME ZONE cho DATETIME, DECIMAL cho điểm và enum theo trạng thái của ứng dụng. Cột có ký hiệu N cho phép NULL. Có thêm khóa duy nhất theo cặp hoặc bộ để tránh trùng đăng ký, mốc báo cáo, phiên bản bài nộp, thành viên hội đồng, phiếu chấm và người nhận.
- Khi chạy cùng Odoo, [odoo.sql](../custom_addons/quanly_datn/sql/odoo.sql) cho phép 23 cột khác để trống. Các trường này phục vụ tài khoản kỹ thuật, lớp sinh hoạt khi nhập Excel, hồ sơ chưa đầy đủ, lịch chưa chốt, bài nháp, URL đang được tạo và trọng số cũ. Ba trọng số ở DOTDOAN để NULL. Điểm PL09 tách thành điểm thuyết trình và trả lời (tối đa 4), điểm sản phẩm và chuyên môn (tối đa 6). Điểm trung bình thành phần chỉ hiển thị khi khóa điểm. Điểm tổng kết lấy từ kết quả đã khóa của Odoo, bao gồm phản biện theo quy trình của trường.
- Khi gỡ module, các trigger đồng bộ được tháo và schema được đổi tên thành `erdarchive` kèm mã định danh để giữ lại dữ liệu. Kiểm soát quyền truy cập bản lưu này như dữ liệu gốc.

## Các bảng nguồn Odoo trong public

Bảng dưới đây ánh xạ tên trong `erd` sang bảng mà ORM ghi trong `public`.

| Thực thể ERD | Bảng PostgreSQL |
| --- | --- |
| CHUYENNGANH | `chuyennganh` |
| LOPSINHHOAT | `lopsinhhoat` |
| SINHVIEN | `sinhvien` |
| GIANGVIEN | `giangvien` |
| DOTDOAN | `dotdoan` |
| DANGKY | `dangky` |
| NGANHANGDETAI | `nganhangdetai` |
| DETAI | `detai` |
| DOTBAOCAO | `dotbaocao` |
| BAOCAO | `baocao` |
| HINHANHDETAI | `hinhanhdetai` |
| HOIDONG | `hoidong` |
| HOIDONGGIANGVIEN | `hoidonggiangvien` |
| PHIEUCHAMDIEM | `phieuchamdiem` |
| PHIEUPHANBIEN | `phieuphanbien` |
| DOANHNGHIEP | `doanhnghiep` |
| THONGBAO | `thongbao` |
| TEPTHONGBAO | `tepthongbao` |
| NGUOINHANTHONGBAO | `nguoinhanthongbao` |
| TINNHAN | `tinnhan` |
| NGUOIDUNG | `res_users`, liên hệ trong `res_partner` của base |
| VAITRO | `res_groups`, vai trò chính trong `res_users.datn_role` |

Trong `public`, Odoo quản lý tài khoản, quyền, khóa số và lịch sử chỉnh sửa.

Các quan hệ chính là khóa ngoại PostgreSQL thực:

- `sinhvien.user_id`, `giangvien.user_id` → tài khoản `res_users`, bắt buộc,
  duy nhất và không xóa tài khoản khi còn hồ sơ.
- `dangky` → sinh viên và đợt; một sinh viên chỉ có một dòng trong một đợt.
- `detai` → đăng ký, nguồn ngân hàng, GVHD và hội đồng; nguồn/đăng ký duy nhất,
  bắt buộc và không được xóa khi còn đề tài.
- `baocao` → đề tài và mốc báo cáo; giữ lịch sử phiên bản.
- `hoidonggiangvien` → hội đồng và giảng viên; không trùng thành viên.
- `phieuchamdiem` → đề tài và thành viên hội đồng; không trùng phiếu.
- Tệp/ảnh/người nhận/tin nhắn → bản ghi cha và tài khoản tương ứng.

## Không tạo bảng hỗ trợ giao diện ngoài ERD

Trong `public`, module dùng các bảng nghiệp vụ nêu trên, không có model wizard hay bảng nối
phụ cho các màn hình thao tác. Bản `18.0.2.0.0` đã tạo thêm 6 bảng không có
trong ERD; bản `18.0.2.1.0` loại bỏ chúng bằng migration.

File Excel, danh sách xem trước và lựa chọn chưa xác nhận chỉ nằm trong bộ nhớ
của hộp thoại và request. Không lưu vào bảng tạm, JSON trong bảng base, attachment
hay localStorage. Server đọc/kiểm tra lại file và dữ liệu hiện tại khi xác nhận,
không tin các dòng xem trước do trình duyệt gửi lên. Nếu file/danh sách thay đổi,
Admin phải kiểm tra lại. Một lần import ghi hồ sơ, tài khoản và đăng ký trong
cùng giao dịch; lỗi bất kỳ bước nào sẽ hoàn tác toàn bộ lần import đó.

Thêm sinh viên dùng hộp chọn có sẵn của `web`, rồi ghi vào `dangky`.
Chọn đề tài vào hội đồng cũng dùng hộp chọn có sẵn, rồi cập nhật trực tiếp
`detai.hoi_dong_id`. Không tạo bản sao đề tài, bảng chọn hoặc bảng nối trung gian.
Server luôn kiểm tra quyền, trạng thái đợt/hội đồng, chuyên ngành và điều kiện
bảo vệ, kể cả khi gọi RPC trực tiếp hoặc danh sách đã thay đổi từ lúc mở hộp chọn.

Các bảng base/web (ví dụ `res_users`, `res_groups`, `ir_model`, `ir_attachment`)
giữ nguyên tên vì ORM và đăng nhập phụ thuộc chúng. Không đổi tên bảng lõi.

## Tạo database trống

Tạo database PostgreSQL mới, sau đó chạy Odoo với:

```sh
odoo -c /etc/odoo/odoo.conf -d TEN_DATABASE_MOI -i quanly_datn \
  --skip-auto-install --without-demo=all --no-http --stop-after-init
```

Module không tự nạp danh sách sinh viên, giảng viên, đợt hoặc đề tài mẫu.
Những script seed/test trong `data/` không nằm trong manifest và không tự chạy.
Không áp dụng trực tiếp source mới lên database cũ có bảng `quanly_*`:
đây là phiên bản dựng mới database. Nếu cần khôi phục dữ liệu cũ, phải khôi
phục đồng bộ database, filestore và source đã sao lưu trước khi chuyển đổi.

## Cài đặt và kiểm tra

Trên database Odoo đang ở `18.0.3.0.0`, sao lưu trước khi nâng cấp bằng `-u quanly_datn`. Cài mới hoặc nâng cấp sẽ tự tạo schema. Nếu đã tồn tại một schema tên `erd`, quá trình tạo sẽ dừng để tránh ghi đè. Không chạy SQL độc lập trước khi cài module.

Để dựng **riêng ERD** trên một database thử khác, chạy [erd.sql](../custom_addons/quanly_datn/sql/erd.sql) rồi [review.sql](../custom_addons/quanly_datn/sql/review.sql) trong cùng giao dịch bằng pgAdmin. Với psql dùng `psql -d TEN_DATABASE_THU -f database/database_schema_postgres.sql` từ thư mục gốc. Bản này không cài Odoo và không có đồng bộ.

</details>
