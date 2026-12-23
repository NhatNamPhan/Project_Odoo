# Thử quy trình đồ án với dữ liệu ngày 14/12/2026

Mở [Odoo](http://localhost:8069/web/login?db=datn_db) bằng hai cửa sổ trình duyệt. Dùng `GV902` ở cửa sổ thường và tài khoản sinh viên ở cửa sổ riêng tư để xem kết quả từ hai phía. Sau mỗi thao tác, tải lại [Tổng quan](http://localhost:8069/odoo/quan-ly-do-an) ở phía còn lại.

**Cả 40 tài khoản mẫu dùng chung một mật khẩu ban đầu.** Xem mật khẩu ở đầu tệp cục bộ `backups/demo_20261214/TAI_KHOAN.md`. Mỗi bộ mẫu mới tạo một mật khẩu dạng `datn` kèm 4 chữ số. Chỉ dùng mật khẩu này để thử trên máy cục bộ.

Tất cả tài khoản vào thẳng Tổng quan sau khi đăng nhập. Nếu bạn đã tự đổi mật khẩu, hãy dùng mật khẩu mới. Trong bộ mẫu mới, `GV901` kiêm Lãnh đạo khoa và `GV902` kiêm Trưởng bộ môn. Dữ liệu đã nạp trước nâng cấp giữ quyền cũ.

## 23T1 · ĐATN HK2 2026 - 2027 · Chọn đề tài

Hạn chọn là **23 giờ 59 ngày 28/12/2026** theo giờ Việt Nam. Ban đầu có 9 đề tài đã duyệt còn trống.

| Tài khoản | Thao tác | Kết quả cần kiểm tra |
|---|---|---|
| `23115053193001` | Đăng nhập và chọn một đề tài còn trống | Được giao ngay, giảng viên đề xuất là người hướng dẫn |
| `23115053193002` | Đổi đề tài trước hạn | Đề tài cũ trở lại ngân hàng, đề tài mới có người nhận |
| `23115053193003` và `GV902` | Xem đề xuất sinh viên đã gửi, dùng Trưởng bộ môn chọn GVHD và duyệt | Sinh viên thấy đúng đề tài và GVHD vừa chọn |
| `23115053193004` | Đọc phản hồi, sửa và gửi lại | Trưởng bộ môn thấy đề xuất chờ duyệt |
| `23115053193009` | Để trống đăng ký đến hết hạn | Tác vụ định kỳ phân một đề tài còn trống nếu đủ nguồn và hạn mức |

Để thử nhập danh sách, dùng `GV902` mở đợt HK2, chọn **Sinh viên → Nhập từ Excel** rồi chọn [tệp 3 sinh viên bổ sung](../outputs/datn_demo_20261214/nhap_thu_23T1.xlsx). Lần xem trước đầu tiên dự kiến có 3 sinh viên mới, 0 lỗi. Xác nhận nhập sẽ tăng sĩ số từ 10 lên 13. Hủy ở bước xem trước nếu muốn giữ nguyên bộ mẫu.

## 22T2 · ĐATN HK1 2026 - 2027 · Báo cáo và xét bảo vệ

- Dùng `22115053192002` kiểm tra **bản nháp ERD** gồm PDF và SQL. Dùng Admin để xác nhận đã nhận bản cứng giả lập của `22115053192003`, sau đó đánh giá. Hồ sơ `22115053192004` đã nhận bản cứng và đang chờ duyệt.
- Để thử **sửa báo cáo**, dùng `22115053192005` đọc phản hồi, nộp lại bản chạy thử rồi dùng `GV907` kiểm tra phiên bản mới. Muốn xem ngay hai phiên bản đã có, dùng `GV909` mở bài của `22115053192007`.
- Dùng `22115053192008` gửi **yêu cầu xét bảo vệ**. Dùng `GV901` trong vai trò GVHD để xử lý yêu cầu đã gửi của `22115053192009`. Hồ sơ `22115053192010` đã được `GV902` đồng ý.

## 22T1 · ĐATN HKH 2025 - 2026 · Bảo vệ bổ sung

- **Hội đồng 1** có 3 thành viên và đã công bố điểm. Dùng `22115053191001` xem điểm và nộp lưu chiểu. Dùng `GV907` duyệt hồ sơ của `22115053191002` hoặc dùng Admin xác nhận hồ sơ của `22115053191003`.
- **Hội đồng 2** có 5 thành viên và đang chấm. Dùng `GV910` chấm hai phiếu còn trống của mình. Cả 5 thành viên đều cần chấm `22115053191010`. Với `22115053191008`, Thư ký `GV907` có thể ghi biên bản và điểm quyển chung ngay. Với `22115053191007`, Chủ tịch `GV906` có thể xác nhận điểm quyển.
- Sau khi hoàn tất các phiếu và điểm quyển, Chủ tịch chốt kết quả, Lãnh đạo khoa công bố. Đối chiếu điểm tổng kết bằng trung bình cộng của điểm GVHD, trung bình phiếu hội đồng và điểm quyển, làm tròn một chữ số thập phân ở bước cuối. Xử lý đủ hồ sơ lưu chiểu trước khi **kết thúc đợt**.

## Phạm vi dữ liệu

Tên, mã, lịch, điểm và hồ sơ đều được giả lập. Tệp PDF và SQL minh họa phục vụ kiểm thử nộp, tải và duyệt bài. Các mốc được tạo riêng cho từng đợt. Đợt HK2 chưa có mốc.

[Tập lệnh tạo mẫu](du_lieu_mau.py) chạy riêng trong Odoo shell, dành cho dữ liệu nghiệp vụ trống với module `18.0.4.5.0` hoặc `18.0.4.5.1` và lịch tháng 12/2026. Tập lệnh không chạy khi cài hoặc nâng cấp module. Trên máy đã nạp mẫu, chỉ cần đăng nhập. Chạy lại sẽ giữ nguyên tiến độ đã thử.
