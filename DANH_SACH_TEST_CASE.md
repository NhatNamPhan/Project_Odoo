# Kiểm thử quy trình 18.0.6.0.0

Dùng database thử đã cài module và có danh mục chuyên ngành mặc định. Không chạy trên dữ liệu thật.

```powershell
'exec(open("/mnt/extra-addons/quanly_datn/data/check_school_flow.py").read())' | docker compose exec -T web odoo shell --no-http -d datn_v4_trial
```

| Nhóm | Kết quả cần kiểm tra |
|---|---|
| ERD | Đổi học vị trong Odoo và kiểm tra `GIANGVIEN.hocHamHocVi` hiển thị Tiến sĩ hoặc Thạc sĩ. Tên bảng, cột, ràng buộc, nhãn và mã vai trò không có dấu gạch dưới. |
| Khóa ERD | Đối chiếu 23 khóa chính. `maSV` giữ số 0 ở đầu. Đổi `maSV` hoặc `maGV` cập nhật cả các bảng con. Xóa thành viên hội đồng trong giao dịch thử phải xóa phiếu chấm tương ứng. Hoàn tác sau khi kiểm tra. |
| Vai trò ERD | Có `admin`, `truongBoMon`, `lanhDaoKhoa`, `giangVien`, `sinhVien`. Sửa liên hệ kỹ thuật không tạo người dùng ERD. Gỡ và cấp lại quyền duy trì lịch sử thông báo. Đổi vai trò Admin kiêm giảng viên giữ nguyên ID. |
| Excel | Mã giữ số 0 đầu, ngày sinh và lớp đúng. Mật khẩu ngắn được chấp nhận, mật khẩu trống hoặc chỉ có khoảng trắng bị chặn. Tài khoản cũ giữ nguyên mật khẩu. |
| Đăng nhập | Dùng mật khẩu được cấp cho giảng viên và sinh viên mới. Đăng nhập hai lần, cả hai lần vào thẳng Tổng quan. Mở liên kết cũ `/datn/first-login` sau đăng nhập cũng về Tổng quan. |
| Năm học và học phần | Một đợt duy nhất mỗi học kỳ. Hai hệ dùng chung lịch và GVHD. Nhập lại Excel có cả 5505141 và 5505323, kiểm tra trùng MSSV, xung đột học phần, lọc từng hệ. |
| Hạn mức | 108 SV, 10 GVHD, chênh lệch 2 cho khoảng 8–12. Chặn đề tài thứ 13. Tính cả suất giữ chỗ vào giới hạn hướng dẫn. |
| Chọn GVHD | Tích nhiều người, nhập Excel rồi tính lại và áp dụng mức chung. Cảnh báo GVHD thiếu đề tài, kiểm tra tổng số đề tài phù hợp trước khi mở. |
| Tên đề tài | Gõ “xây” và chọn tên cũ của chính giảng viên ở đợt khác. Kiểm tra lưu với mô tả mới, không gợi ý của người khác, không cho trùng tên trong cùng đợt. |
| Phân công | Chỉ GVHD trong đợt gửi đề xuất. Admin có thể đồng thời hướng dẫn. Không giảm hạn mức dưới số đã nhận. |
| Duyệt từ đợt | Đề tài GV vào ngân hàng ngay. Sinh viên chọn GVHD trước, thấy các đề tài còn trống và lựa chọn tự đề xuất. Nếu không có đề tài trống nhưng còn suất thì vẫn tự đề xuất được. |
| Duyệt đề xuất riêng | GVHD được chọn sẵn theo nguyện vọng. Giữ suất khi chỉnh sửa. Từ chối trả suất, duyệt chuyển thành một suất đã nhận. Nếu chuyển GVHD, kiểm tra cả hai hạn mức. |
| Phạm vi xét duyệt | Danh sách GVHD loại giảng viên ngoài đợt, khác chuyên ngành, ngừng hoạt động hoặc hết hạn mức. Trưởng bộ môn có thể nhập phản hồi để yêu cầu sửa hoặc từ chối khi chưa chọn GVHD. Giảng viên thường và sinh viên không được phân công GVHD. |
| Đăng ký | Chọn trực tiếp, tranh cùng đề tài chỉ một người thành công. Đổi trước hạn trả lại đề tài cũ. Sau hạn không thể chọn. |
| Phân tự động | Giữ đề xuất SV đang chờ, phân phần còn lại, vượt hạn mức phải báo thiếu. |
| Báo cáo | Không tự tạo mốc. Nhiều tệp và bản cứng, không ghi đè bài đã nộp, đúng người duyệt, không bắt buộc mốc tùy chọn. |
| Bảo vệ | GVHD duyệt xong không thể từ chối. Chặn lịch trùng, điểm nhập thay, điểm thiếu, chênh lệch trên 2. |
| Chọn thành viên | Trên hội đồng mới, tích nhiều giảng viên, kiểm tra người đã chọn không xuất hiện lại. Thử hủy hộp thoại, bỏ người, đổi vai trò và lưu. Mở lại bản dự thảo để đối chiếu. |
| Mời ngoài trường | Tích mời, nhập hồ sơ mới, bỏ tích trước khi lưu. Kiểm tra không tạo tài khoản. Lặp lại và lưu, kiểm tra đúng một tài khoản doanh nghiệp và một Ủy viên. Thử chọn lại người đã có ở hội đồng khác. |
| Hội đồng | Lập hội đồng 3 hoặc 5 thành viên. Thử 2 hoặc 4 người, hai khách mời, khách làm Chủ tịch, có GVHD của một đề tài. Cả bốn dạng sai đều phải bị chặn. |
| Phản biện | Chọn GVPB trong hội đồng, kiểm tra tự động điền phần còn lại và giữ lựa chọn trước đó. Thử thiếu GVPB, vượt hạn mức, người ngoài hội đồng hoặc đổi sau chốt lịch. |
| Doanh nghiệp | Chỉ xem lịch và báo cáo đã duyệt trong phạm vi được mời. Chỉ được chấm phiếu hội đồng của chính mình. |
| Điểm phản biện | GVPB xác nhận phiếu riêng và một phiếu hội đồng. Kiểm tra thiếu 1 trong 2 phiếu thì chưa khóa. GVHD 9, TB hội đồng 8, GVPB 7,5 cho kết quả 8,2. |
| Nâng cấp | Đối chiếu điểm trước và sau trên bản sao. Giữ kết quả đã khóa, hiển thị đúng nhãn lịch sử trên giao diện và Excel. Các đề tài chưa khóa trong hội đồng đang chấm có phiếu GVPB trống. |
| Công bố | SV không xem điểm trước công bố. Sau công bố tải bản sửa, GVHD duyệt rồi Admin xác nhận. Kiểm tra khóa đợt và dữ liệu ERD. |
| Giao diện | Kiểm tra màn hình nhỏ, form tạo đợt, quyền sau đăng nhập, nộp hai tệp, tải Excel và in biểu mẫu. |

Mặc định bài thử dùng 3 thành viên. Để thử 5 người, đặt thêm `council_size=5;` trước `exec(...)` trong chuỗi gửi tới Odoo shell. Đặt `with_guest=True;` cùng vị trí để thử thêm đại diện doanh nghiệp trong tổng số thành viên.

Kịch bản tự động chạy trong giao dịch và hoàn tác cuối bài. Kiểm tra giao diện trực tiếp trên trình duyệt, kiểm tra tranh chấp bằng hai phiên đồng thời và kiểm tra lịch chạy cron thực tế là các bước riêng.

## Bộ kiểm thử hiện hành

Các tệp nằm trong [thư mục data](custom_addons/quanly_datn/data/). Dùng Odoo riêng trỏ đến database thử trống có tên bắt đầu bằng `datn_v4_`, cài module không kèm dữ liệu demo.

1. Chạy `check_school_flow.py` và `check_excel_import.py` bằng Odoo shell theo ví dụ trên. Cả hai hoàn tác dữ liệu cuối bài. Bộ đếm mã có thể tăng.
2. Chạy `check_login_http.py` để kiểm tra form đăng nhập. Script này chỉ đọc trang công khai.
3. Các bài HTTP tiếp theo ghi dữ liệu thử. Chạy `check_navigation_http.py`, `check_clean_database_http.py` rồi `check_auto_codes_http.py` bằng Python với hai đối số là tên database thử và cổng HTTP. Dùng tài khoản quản trị mặc định của bản cài thử. Bài kiểm tra nhập Excel cần danh sách sinh viên và đợt ban đầu trống. Dựng lại database thử trước khi lặp lại cả bộ.
4. Khi đã có tài khoản theo từng vai trò, chạy `check_login.py` qua Odoo shell để kiểm tra menu và màn hình sau đăng nhập.
5. Dùng Node.js để chạy `check_roster_ui.cjs` với hai đối số là đường dẫn đến gói `jsdom` và tệp `owl.js` của Odoo. Bài kiểm tra hộp thoại không cần kết nối database.

<details>
<summary>Các test case của phiên bản cũ, giữ để đối chiếu lịch sử</summary>

# TEST CASE THỦ CÔNG — QUẢN LÝ ĐỒ ÁN TỐT NGHIỆP

**Module:** `quanly_datn`, Odoo 18, source đối chiếu `18.0.3.0.0`.

**Truy cập:** [http://localhost:8069/web/login?db=datn_db](http://localhost:8069/web/login?db=datn_db).

**Điều hướng sau khi dựng lại database (`18.0.2.3.0`):** Tổng quan có địa chỉ cố định [http://localhost:8069/odoo/quan-ly-do-an](http://localhost:8069/odoo/quan-ly-do-an). Các ID tác vụ số trong bookmark cũ có thể thay đổi khi tạo database mới.

| Ca kiểm tra điều hướng | Thực hiện | Kết quả mong đợi | Kết quả thủ công |
| --- | --- | --- | --- |
| NAV-01 | Đã đăng nhập, mở `/odoo/action-160` khi ID 160 không còn tồn tại | Tự về Tổng quan, không hiện Thiếu tác vụ | NOT RUN |
| NAV-02 | Đăng xuất, mở URL cũ trên rồi đăng nhập | Yêu cầu đăng nhập, sau đó về Tổng quan | NOT RUN |
| NAV-03 | Mở một menu hợp lệ, tải lại URL của menu đó | Giữ đúng màn hình đang mở | NOT RUN |

**Mục đích:** checklist để người dùng tự test. Các ô `NOT RUN` chưa được xác nhận PASS. Không suy ra mọi chức năng đã đúng từ các bộ kiểm thử tự động trước đó.

Phạm vi cập nhật `18.0.1.23.0` là tạo đợt/import danh sách. Tên đợt mới tự sinh theo năm học và học kỳ; các tên “đợt chính/đối chứng/LAN01” bên dưới là ký hiệu kiểm thử, dùng mã đợt thực tế để phân biệt. Các ca phân công, bảo vệ và chấm điểm vẫn mô tả luồng hiện tại, chưa phải quy trình làm lại theo Quyết định 88/2021.

Checklist gồm luồng từ đầu đến cuối (mục 3), ca chức năng/giao diện (mục 4), tiêu chí cần xác minh thêm (mục 5) và ca API nâng cao (mục 6).

## 1. Quy ước và tài khoản

- **BCN:** thuộc nhóm Ban Chủ nhiệm Khoa / Giáo vụ, không chỉ dựa vào tên hiển thị Admin.
- **GVHD:** người được gán hướng dẫn đúng đề tài đang test; **HĐ:** thành viên hội đồng của đề tài.
- **New:** tạo mới. **Lưu:** nút lưu thủ công hình đám mây cạnh tên bản ghi hoặc chức năng lưu của Odoo. Tải lại trang để xác nhận dữ liệu đã lưu.
- Thanh trạng thái chỉ hiển thị tiến độ. Chuyển giai đoạn bằng các **nút nghiệp vụ** được nêu trong từng ca.
- Điền kết quả: `PASS`, `FAIL`, `BLOCKED`, `NOT RUN`; ghi mã lỗi nếu FAIL. Không thực hiện được vì thiếu dữ liệu thì ghi BLOCKED.
- Với ca phân quyền, trường/nút/bản ghi bị ẩn hoặc chỉ đọc là kết quả hợp lệ. Không cần vượt giao diện; các ca gọi API trái quyền được để riêng ở mục 6.
- Dùng các hồ sơ trình duyệt khác nhau, hoặc đăng xuất rồi đăng nhập lại khi đổi vai trò. Hai tab thường cùng hồ sơ dùng chung phiên; nhiều cửa sổ ẩn danh cùng trình duyệt cũng có thể dùng chung phiên.

## Kiểm thử quy trình trường từ dữ liệu trống

Dùng tài khoản thật của từng vai trò trong môi trường thử. Không cần lớp sinh hoạt. Không dùng các mã tài khoản của bộ mẫu cũ.

| Bước | Người thực hiện và thao tác | Kết quả cần kiểm tra |
| --- | --- | --- |
| 1 | Khoa tạo 4 giảng viên A, B, C, D và đặt mật khẩu ban đầu. Chọn B làm Trưởng bộ môn. Import Excel 5 cột cho SV1, SV2. | Hai sinh viên đăng nhập bằng MSSV và chỉ thấy đợt được thêm. |
| 2 | B vào Đợt Đồ Án → Phân công và hồ sơ. Phân A hướng dẫn cả hai sinh viên. | Không mở chọn trước khi phân đủ. Giới hạn của A phải từ 2 trở lên. |
| 3 | A đề xuất một đề tài. Khoa duyệt và mở chọn. SV1 chọn đề tài của A, SV2 tự đề xuất. | SV2 chờ Khoa duyệt. SV1 không thấy đề xuất cá nhân của SV2. |
| 4 | Từng SV nộp PL02. A nộp PL03 và gửi Bộ môn. B duyệt. Khoa giao đề tài. | Không giao khi thiếu hồ sơ hoặc chưa được B duyệt. GVHD của cả hai vẫn là A. |
| 5 | Khoa bắt đầu thực hiện và tạo mốc tuần 7, 14, 15. SV nộp báo cáo. A duyệt. | Mốc tuần 15 là bản cuối. Thử yêu cầu sửa sau khi SV gửi yêu cầu bảo vệ. SV nộp lại được và phiên bản tăng. |
| 6 | B phân D phản biện. SV gửi yêu cầu, A cho 9 và chuyển phản biện. D mở Tổng quan → Chờ phản biện. | Chưa đủ điều kiện vào hội đồng. Thử bổ sung ở PL08, kiểm tra thông báo gửi đúng SV, nộp và duyệt lại. D xác nhận 7 điểm, đồng ý bảo vệ. |
| 7 | Khoa tạo hội đồng có B làm Chủ tịch, C làm Thư ký và D phản biện. Chọn 2 đề tài, chốt lịch. Bắt đầu bảo vệ trên đợt và tạo phiếu từ hội đồng. | Có 6 phiếu PL09. D chấm PL09 riêng với PL08. |
| 8 | Thử xác nhận phiếu trống. Sau đó chấm 0, 8, 8. B mở lại để thống nhất và cả ba chấm 8. | Chặn phiếu trống và chặn hoàn thành khi chênh hơn 2 điểm. Kết quả sau thống nhất bằng (9 + 7 + 8 + 8 + 8) / 5 = 8,0. |
| 9 | Mở tài khoản SV trước và sau khi Khoa bấm Hoàn thành và công bố điểm. | Trước công bố không xem được điểm. Sau công bố chỉ xem được kết quả cá nhân. |
| 10 | SV tải tệp báo cáo sau chỉnh sửa. Khoa xác nhận lưu chiểu và kết thúc đợt. | Thiếu tệp phải bị chặn. Không sửa được đề tài đã lưu chiểu. |

<details>
<summary>Ca kiểm thử lưu từ các phiên bản cũ, chỉ dùng tham khảo lịch sử. Các vai trò, dữ liệu, công thức và nút thao tác bên dưới đã thay đổi.</summary>

Tài khoản dưới đây thuộc bộ dữ liệu kiểm thử thay mới ngày **01/12/2026**. Tất cả 66 sinh viên và 12 giảng viên mới có mật khẩu ban đầu `123456`; sau khi đổi mật khẩu, dùng mật khẩu đã đổi. Admin được giữ nguyên.

| Ký hiệu | Vai trò trong bộ test | Tài khoản mẫu | Mật khẩu mẫu nếu chưa đổi |
| --- | --- | --- | --- |
| BCN | Quản lý đợt, phân công và khóa điểm | `admin@ute.udn.vn` | `admin` |
| SV-A | Đỗ Hoài Nam; Kỹ thuật phần mềm | `23115053100009` | `123456` |
| SV-B | Đặng Nhật Huy; Kỹ thuật phần mềm, chưa thuộc đợt nào | `23115053100020` | `123456` |
| SV-C | Võ Đức Minh; đối chứng không thêm vào đợt test | `23115053100019` | `123456` |
| GV-HD | ThS. Lê Anh Dũng; hướng dẫn A/B trong đợt test mới | `GV003` | `123456` |
| HĐ-1 | PGS.TS. Nguyễn Minh Tâm; làm chủ tịch hội đồng test mới | `GV001` | `123456` |
| HĐ-2 | TS. Trần Thị Bích Ngọc; làm thư ký hội đồng test mới | `GV002` | `123456` |

Danh sách giảng viên: `GV001`–`GV004` thuộc Kỹ thuật phần mềm; `GV005`–`GV008` thuộc Khoa học máy tính; `GV009`–`GV012` thuộc Mạng máy tính và An toàn thông tin. Đăng nhập bằng **mã**, không dùng email. Email `.example.test` chỉ là dữ liệu giả phục vụ kiểm thử.

## 2. Chuẩn bị dữ liệu

### 2.1. Bộ dữ liệu mới mỗi lần chạy

Chọn hậu tố tên `LAN01`; chạy lại toàn bộ thì đổi thành `LAN02` để phân biệt các bộ dữ liệu. Mã đợt, đề tài và hội đồng được tự sinh khi lưu; ghi lại mã thực tế để tìm kiếm. Tái sử dụng hồ sơ/tài khoản mẫu, tạo đăng ký vào đợt mới; không tạo lại hồ sơ mẫu.

| Dữ liệu | Giá trị đề nghị | Cách chuẩn bị |
| --- | --- | --- |
| Đợt chính | Tên Đợt kiểm thử LAN01; mã tự sinh | BCN tạo ở Đợt Đồ Án → Đợt làm đồ án; niên khóa `2026 - 2027`, học kỳ 1, trọng số `30/20/50`; giữ Chuẩn bị mở đợt. |
| Đợt đối chứng | Tên Đợt đối chứng LAN01; mã tự sinh | BCN tạo đợt khác để kiểm tra liên kết sai đợt. |
| Danh sách học phần | Có A và B, C ngoài danh sách | BCN bấm Thêm sinh viên tham gia và chọn A/B khi đợt còn chuẩn bị. |
| Đề tài A | Tên Sản phẩm kiểm thử A; mã tự sinh lúc giao | GVHD đề xuất, BCN duyệt, A chọn, BCN giao; GVHD là Lê Anh Dũng. |
| Đề tài B | Tên Sản phẩm kiểm thử B; mã tự sinh lúc giao | B tự đề xuất, BCN duyệt, BCN giao và gán GVHD Lê Anh Dũng. |
| Báo cáo 1 | Kiểm thử — Đợt 1, thứ tự `1` | BCN tạo ở Đề Tài & Tiến Độ → Cấu hình đợt báo cáo; thuộc đợt chính; hạn nộp ngày mai. |
| Báo cáo 2 | Kiểm thử — Đợt 2, thứ tự `2` | Cùng đợt chính; hạn nộp hôm qua, có thể đánh dấu bản cuối. |
| Báo cáo đối chứng | Kiểm thử — Đợt khác | Thuộc đợt đối chứng. |
| Hội đồng | Tên Hội đồng kiểm thử LAN01; mã tự sinh | Cùng đợt và chuyên ngành với A/B; thêm HĐ-1 Chủ tịch và HĐ-2 Thư ký trong lúc Dự thảo. Hai SV mẫu thuộc Kỹ thuật phần mềm; xác nhận lại trong hồ sơ. |
| Lịch | Một ngày tương lai, giờ ví dụ `08:30`, địa điểm rõ ràng | Nhập qua giao diện; đối chiếu Calendar bằng cùng tài khoản/múi giờ. |
| Tệp thật | Một PDF/Word đọc được, một PNG/JPG | Có thể tải PDF báo cáo và ảnh PNG hợp lệ trong dữ liệu mới để thử nộp lại trong đợt test riêng. |

### 2.2. Dữ liệu có sẵn để test ngay

Các mã đợt/đề tài/hội đồng được hệ thống sinh; tìm theo **tên đợt hoặc MSSV**. Trạng thái dưới đây là lúc khởi tạo, sẽ thay đổi sau thao tác test.

| Tên đợt | Sinh viên tham gia | Tình huống chuẩn bị sẵn |
| --- | --- | --- |
| ĐATN HK2 2025-2026 - Đã kết thúc | 15 | 12 đồ án lưu chiểu, có đủ điểm/xếp loại; 3 sinh viên không được bảo vệ và học lại ở đợt chọn đề tài. |
| ĐATN HK1 2026-2027 - Bảo vệ và chấm điểm | 12 | KTPM chấm xong; KHMT đang chấm; MMT đã chốt lịch, chưa bắt đầu chấm. |
| ĐATN HK1 2026-2027 - Theo dõi tiến độ | 12 | Báo cáo cần sửa, bản sửa nộp trễ chờ duyệt; chờ GVHD xác nhận; đủ điều kiện; bị từ chối bảo vệ. |
| ĐATN HK2 2026-2027 - Đang chọn đề tài | 18 | Đề tài GV đã duyệt để chọn; SV đã chọn chờ giao; SV tự đề xuất chờ duyệt/đã duyệt/bị từ chối; một số đã giao chính thức. |
| ĐATN HK2 2026-2027 - Chuẩn bị mở đợt | 3 | Sinh viên đã có trong danh sách nhưng chưa được chọn; GV có đề xuất đã duyệt và chờ duyệt. |

| Đăng nhập sinh viên | Tình huống test ngay |
| --- | --- |
| `22115053100013` | Chưa chọn đề tài; thấy cả đợt cũ và đợt chọn đề tài hiện tại. Chọn một đề tài KTPM đã duyệt còn trống. |
| `23115053100014` | Đã chọn đề tài GV, chờ Admin giao; GVHD phải là chính GV đề xuất. |
| `23115053100015` | Tự đề xuất đang chờ Admin duyệt. |
| `23115053100016` | Đề xuất cá nhân đã duyệt, chờ Admin chọn GVHD đúng chuyên ngành và giao. |
| `23115053100017` | Đề xuất bị từ chối; có thể chọn lại hoặc đề xuất lại. |
| `23115053100018` | Đã được giao đề tài; chưa có báo cáo/điểm, dùng test hủy tham gia. |
| `23115053100009` | Đang thực hiện; mốc 2 có bản 1 cần sửa và bản 2 nộp trễ chờ GVHD duyệt; mốc 3 chưa nộp. |
| `23115053100010` | Đủ báo cáo đạt; chờ GVHD xác nhận bảo vệ. |
| `23115053100011` | GVHD đã xác nhận; chờ bảo vệ, hội đồng còn dự thảo. |
| `23115053100012` | GVHD từ chối bảo vệ; test cho phép bổ sung/thực hiện lại. |
| `23115053100005` | Bảo vệ xong, 3 phiếu xác nhận; điểm `9,39`, Xuất sắc, đã khóa. |
| `23115053100008` | Bảo vệ xong nhưng điểm không đạt; có phiếu điểm 0 đã xác nhận. |
| `23115053200006` | KHMT: mới 1/3 phiếu xác nhận, còn Chờ bảo vệ, chưa có tổng/xếp loại. |
| `23115053200007` | KHMT: đủ 3 phiếu hội đồng nhưng chưa có điểm GVHD. Dùng `GV006` nhập/xác nhận điểm để hoàn tất. |
| `23115053300005` | MMT: đã chốt lịch, chưa bắt đầu chấm và chưa có phiếu điểm. |
| `23115053100020` | Hồ sơ đang học, chưa thuộc đợt nào; không thấy đợt nào cho đến khi Admin thêm. |
| `23115053100021` | Hồ sơ tạm dừng; không được thêm vào danh sách tham gia. |
| `23115053100022` | Tài khoản vô hiệu hóa; đăng nhập phải bị từ chối. |

Bộ dữ liệu có 3 chuyên ngành, 6 lớp, 12 giảng viên, 66 sinh viên, 60 lượt tham gia, 72 đề xuất, 42 đề tài chính thức, 120 báo cáo PDF, 9 hội đồng, 60 phiếu chấm và 26 ảnh PNG. Các tệp có nhãn dữ liệu kiểm thử; gói mã nguồn ZIP là minh họa thao tác lưu chiểu. Không dùng để khẳng định các sản phẩm trong đề tài đã được xây dựng thật.

## 3. Luồng kiểm thử nhanh từ đầu đến cuối

Chạy theo thứ tự. Với các nhánh lỗi ở mục 4, thực hiện tại giai đoạn tương ứng trước khi đi tiếp. Không bấm Kết thúc đợt khi vẫn còn ca cần đợt hoạt động.

| Mã | Vai trò | Các bước | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- |
| E2E-01 | BCN | Tạo đợt chính/đối chứng. Trên đợt chính bấm Thêm sinh viên tham gia, chọn A và B từ danh sách học phần. | A/B thấy đợt trong Đợt đồ án của tôi từ lúc chuẩn bị. C ngoài danh sách không thấy đợt. | NOT RUN |
| E2E-02 | GV-HD / BCN | GV-HD gửi đề xuất A trong Ngân hàng đề tài. BCN duyệt rồi Mở chọn đề tài. | Đề xuất chờ duyệt trước khi BCN xử lý. Sau khi đợt mở, A thấy đề xuất đã duyệt. | NOT RUN |
| E2E-03 | SV-A/B / BCN | A chọn đề tài có sẵn. B bấm Tự đề xuất đề tài ngay trên đợt, nhập và lưu. BCN duyệt đề xuất B. | A chờ giao. B chờ duyệt, sau duyệt tự chuyển Chờ giao đề tài. | NOT RUN |
| E2E-04 | BCN | Mở từng đề tài và bấm Giao đề tài. Kiểm tra GVHD ở A, chọn GVHD Lê Anh Dũng ở B rồi lưu. | Mã đề tài tự sinh và chỉ đọc. A cố định GVHD là người đề xuất. Bộ chọn của B chỉ hiện GVHD cùng chuyên ngành và server chặn lưu sai chuyên ngành. Sau lưu, cả hai thấy đề tài chính thức. | NOT RUN |
| E2E-05 | BCN | Tạo hai đợt báo cáo chính và một đối chứng. Trên đợt chính bấm Bắt đầu thực hiện. | Đợt chính thành Đang thực hiện đồ án; A/B nhận thông báo có mốc và hạn nộp trong Thông báo của tôi. | NOT RUN |
| E2E-06 | SV-A/B | Mở Tổng quan → Việc cần làm hoặc Các mốc báo cáo của tôi → Chuẩn bị báo cáo. Tải tệp → Lưu nháp → Nộp báo cáo ở từng mốc. | Lưu nháp chưa chuyển tới GVHD. Sau Nộp báo cáo có 4 bài phiên bản 1, chờ duyệt, đúng người/mốc. Đợt 1 không trễ; đợt 2 trễ. GVHD nhận thông báo từ đúng SV. | NOT RUN |
| E2E-07 | GV-HD | Mở 4 bài, nhập nhận xét và bấm Đạt yêu cầu. | Cả 4 bài đạt; nhận xét còn khi tải lại. | NOT RUN |
| E2E-08 | SV-A/B | Mỗi người mở đề tài mình, bấm Gửi yêu cầu bảo vệ. | Thành Chờ GVHD xác nhận bảo vệ. | NOT RUN |
| E2E-09 | GV-HD | Bấm Xác nhận đủ điều kiện bảo vệ từng đề tài; nhập điểm GVHD A=`8`, B=`7`, lưu. Nếu cho điểm 0, bấm Xác nhận điểm GVHD để xác nhận đó là điểm 0 thực sự. | Chờ bảo vệ, cờ đồng ý bật; điểm lưu đúng, Đã nhập điểm GVHD bật. | NOT RUN |
| E2E-10 | BCN | Tạo/lưu hội đồng và thêm thành viên theo mục 2. Bấm Chọn đề tài bảo vệ → chọn A và B → Thêm vào hội đồng → Chốt lịch. | Hai đề tài có sẵn được đưa vào danh sách, không tạo đề tài mới. Chỉ chọn đề tài cùng đợt/chuyên ngành, đủ điều kiện và chưa có hội đồng. Sau chốt không thêm/sửa phân công. | NOT RUN |
| E2E-11 | BCN | Trên đợt chính bấm Bắt đầu bảo vệ, rồi trên hội đồng bấm Bắt đầu chấm / Tạo phiếu. | Đợt ở Giai đoạn bảo vệ; hội đồng Đang tiến hành chấm thi; có 4 phiếu chưa chấm: mỗi đề tài × mỗi thành viên. | NOT RUN |
| E2E-12 | HĐ-1 | Vào Phiếu chấm điểm. A: báo cáo `8`, đồ án `9`; B: `6`, `7`. Lưu, bấm Xác nhận điểm từng phiếu. | Hai phiếu đã chấm, có ngày chấm; A/B còn Chờ bảo vệ vì thiếu HĐ-2, chưa hiện kết quả cuối cùng. | NOT RUN |
| E2E-13 | HĐ-2 | A: báo cáo `10`, đồ án `9`; xác nhận A trước và mở A/B để đối chiếu. Sau đó B: `8`, `7`, xác nhận. | A tự thành Đã bảo vệ xong, đã khóa điểm; TB `9/9`, tổng `8,70`, Giỏi trong khi B còn chờ. Xác nhận B xong thì B tự hoàn tất, tổng `7,00`, Khá. Không cần BCN chốt hội đồng mới đổi trạng thái đề tài. | NOT RUN |
| E2E-14 | BCN | Trên hội đồng bấm Hoàn thành hội đồng, xác nhận. | Hội đồng hoàn thành; điểm và trạng thái các đề tài đã hoàn tất ở E2E-13 giữ nguyên. | NOT RUN |
| E2E-15 | SV-A/B; BCN | SV cập nhật link mã nguồn; vào Thư viện ảnh Showcase → New nộp ảnh. BCN mở từng đề tài, Xác nhận lưu chiểu. | A/B thành Đã nộp lưu chiểu. | NOT RUN |
| E2E-16 | BCN | Hoàn tất các ca cần đợt hoạt động, rồi bấm Kết thúc đợt. | Đợt thành Đã kết thúc đợt. | NOT RUN |

**Công thức:** tổng kết = GVHD × 30% + TB báo cáo hội đồng × 20% + TB đồ án hội đồng × 50%. TB báo cáo trong công thức lấy từ **phiếu chấm hội đồng**, không phải số bài tiến độ đã đạt. Dùng dấu thập phân phù hợp ngôn ngữ của tài khoản.

## 4. Các ca chi tiết và ca lỗi

Chạy ca tại giai đoạn ghi trong điều kiện. Sau khi thử nhập sai, **hủy thay đổi**, không để dữ liệu lỗi ảnh hưởng ca sau. Nếu đã vượt giai đoạn, tạo bộ mới với hậu tố khác.

### 4.1. Đăng nhập và giao diện

| Mã | Điều kiện / vai trò | Các bước | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- |
| TC-UI-01 | Tất cả tài khoản test | Đăng nhập lần lượt đúng mật khẩu, mở Quản Lý Đồ Án. | Vào được; đúng vai trò/dữ liệu, không lỗi server/OWL. | NOT RUN |
| TC-UI-02 | Chưa đăng nhập | Nhập sai mật khẩu một tài khoản test và đăng nhập. | Không tạo phiên; báo thông tin đăng nhập không đúng. | NOT RUN |
| TC-UI-03 | BCN | Mở từng nhóm menu, mở một form, quay lại bằng breadcrumb. | Danh sách/form tải được, quay lại đúng, không trang trắng/hộp lỗi. | NOT RUN |
| TC-UI-04 | BCN; danh sách đề tài | Tìm mã A; bật/tắt cột Đợt và Hội đồng trong bộ chọn cột. | Tìm đúng; cột tùy chọn hoạt động; đọc được mã, tên, điểm và trạng thái khi phóng to cửa sổ. | NOT RUN |
| TC-UI-05 | Có lịch hội đồng test | Chuyển Calendar tới tháng lịch test, mở sự kiện, đối chiếu form cùng tài khoản. | Cùng ngày/giờ/địa điểm theo múi giờ tài khoản. Không mặc định lịch mẫu cũ là 08:00. | NOT RUN |
| TC-UI-06 | Tất cả vai trò | Thu nhỏ cửa sổ, cuộn bảng/form, mở menu bị gom vào More. | Vẫn truy cập được nút, tab, trường bắt buộc; không bị lớp che cản thao tác. | NOT RUN |
| TC-UI-07 | Trình duyệt đã đăng nhập nhiều tài khoản trước đó | Đăng xuất rồi mở trang đăng nhập. | Hiện ngay ô tài khoản và mật khẩu, không hiện danh sách Choose a user. Vẫn bắt buộc xác thực mật khẩu. | NOT RUN |
| TC-UI-08 | BCN, GV hoặc SV ĐATN | Đăng nhập từ địa chỉ gốc localhost:8069; khi đã đăng nhập, mở lại địa chỉ gốc. | Vào Tổng quan → Công việc của tôi, đúng vai trò, 4 ô thống kê. Liên kết cụ thể tới bản ghi vẫn mở đúng bản ghi. | NOT RUN |
| TC-UI-09 | SV/GV/BCN | Mở Tổng quan; lần lượt bấm ô thống kê, công việc, Đợt đồ án, Thông báo; làm mới. | Mở đúng danh sách/bản ghi và chỉ dữ liệu có quyền. SV thấy mốc cần nộp; GV thấy bài của mình cần nhận xét; BCN thấy đề xuất chờ duyệt và người chờ giao. Thông báo hiển thị người gửi thật. | NOT RUN |

### 4.2. Chuyên ngành, lớp và hồ sơ

Đường dẫn: **Tổ Chức & Người Dùng → Chuyên ngành / Lớp sinh hoạt / Sinh viên / Giảng viên**.

| Mã | Điều kiện / vai trò | Các bước | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- |
| TC-ORG-01 | BCN | Tạo chuyên ngành `TEST_CN_LAN01`, rồi lớp `TEST_LOP_LAN01`, điền tên, niên khóa và chọn chuyên ngành mới. | Lưu được; lớp hiện ở tab danh sách lớp của chuyên ngành. | NOT RUN |
| TC-ORG-02 | BCN | Tạo chuyên ngành/lớp có mã trùng, điền đủ trường khác và lưu. | Bị chặn mã trùng; hủy bản ghi thử. | NOT RUN |
| TC-ORG-03 | BCN | Tạo SV có mã/email mới, nhập tên, chọn lớp test, lưu. Đăng nhập bằng mã SV và mật khẩu tạm đã đặt. | Chuyên ngành theo lớp và chỉ đọc. Tài khoản có tên đăng nhập là mã SV. | NOT RUN |
| TC-ORG-04 | BCN | Tạo SV trùng MSSV nhưng email mới; tạo GV trùng mã nhưng email khác. | Mỗi ca bị chặn trùng mã, không sinh thêm hồ sơ hợp lệ. | NOT RUN |
| TC-ORG-05 | BCN | Tạo GV mã/email mới, đủ tên, chuyên ngành, học vị và hạn mức, lưu. | Tài khoản dùng mã GV làm tên đăng nhập. GV hiện trong danh sách của chuyên ngành. | NOT RUN |
| TC-ORG-06 | BCN | Tạo hồ sơ với email đã là login khác, để trống Tài khoản liên kết, lưu. | Yêu cầu liên kết tài khoản hiện có; không tự lấy tài khoản đó cho hồ sơ mới. | NOT RUN |
| TC-ORG-07 | SV-A; GV-HD | Đổi số điện thoại của mình, lưu/tải lại. Thử sửa mã, email, lớp/chuyên ngành, tài khoản liên kết. | Chỉ số điện thoại sửa được. Ghi số cũ để khôi phục sau test. | NOT RUN |
| TC-ORG-08 | SV-A | Tìm/mở hồ sơ SV-B. | Không đọc được hồ sơ SV khác. GV có quyền đọc danh sách SV rộng hơn nên không dùng GV cho ca này. | NOT RUN |
| TC-ORG-09 | BCN; chỉ dùng hồ sơ thử chưa có điểm, chưa chốt lịch bảo vệ | Chọn nhiều sinh viên gồm người chưa tham gia đợt và người đã được giao đề tài; Actions → Delete. | Xóa thành công cả nhóm cùng đăng ký, đề tài và dữ liệu con; tài khoản sinh viên bị vô hiệu hóa. Đề tài của giảng viên trở lại Đã duyệt; hồ sơ người khác giữ nguyên. | NOT RUN |
| TC-ORG-10 | BCN; SV thử có trong hai đợt; đợt cần hủy chưa có điểm, chưa chốt lịch | Mở đợt → Sinh viên tham gia → Hủy tham gia đợt tại SV đó và xác nhận. | Chỉ xóa tham gia, lựa chọn, đề xuất riêng, đề tài và báo cáo của đợt đã chọn. Hồ sơ, tài khoản và đợt còn lại vẫn hoạt động. SV/GV không có nút này và không gọi được thao tác. | NOT RUN |
| TC-ORG-11 | BCN; hồ sơ thử đã có điểm GVHD (kể cả 0), phiếu xác nhận hoặc đã chốt lịch | Thử xóa hồ sơ hoặc hủy tham gia. Thử chọn chung với hồ sơ chưa có điểm rồi xóa cả nhóm. | Bị chặn bằng thông báo nghiệp vụ rõ ràng; không xuất hiện lỗi khóa ngoại. Không xóa một phần nhóm, không mất kết quả học tập. | NOT RUN |
| TC-ORG-12 | BCN | Tạo SV/GV không chọn tài khoản liên kết, lưu. Sau đó thử xóa trắng tài khoản liên kết. | Tự tạo tài khoản theo mã hồ sơ. Không được bỏ liên kết sau khi lưu. Email và số điện thoại đồng bộ với tài khoản. | NOT RUN |
| TC-ORG-13 | BCN | Đổi email tài khoản/hồ sơ thành email của tài khoản ĐATN khác, kể cả khác chữ hoa hoặc có khoảng trắng đầu/cuối. Thử bỏ trống email. | Bị chặn trùng hoặc thiếu email. Tên đăng nhập theo mã và mật khẩu không đổi. | NOT RUN |
| TC-ORG-14 | Admin ở quản lý người dùng | Thêm nhóm Giảng viên/BCN cho tài khoản Sinh viên; thử gỡ nhóm Sinh viên khi vẫn có hồ sơ. | Bị chặn vai trò không tương thích. BCN kế thừa nhóm Giảng viên vẫn hợp lệ. | NOT RUN |
| TC-ORG-15 | BCN | Tạo SV/GV/lớp/chuyên ngành bằng mã trường cấp; lưu rồi mở sửa. Kiểm tra mã học phần trên từng đăng ký. | Các mã trường chỉ nhập lúc tạo; sau lưu đều chỉ đọc. Tên và dữ liệu khác vẫn sửa theo quyền. Tên đăng nhập của SV/GV giữ đúng mã hồ sơ. | NOT RUN |
| TC-ORG-16 | Trưởng bộ môn | Lưu đợt HK1 năm 2026 - 2027 rồi tạo thêm một đợt cùng thông tin. Thử thêm kỳ hè. | Mã đầu là 2627-1. Hệ thống ngăn tạo trùng. Kỳ hè có mã 2627-H. | NOT RUN |
| TC-ORG-17 | Trưởng bộ môn trên database thử | Hai phiên cùng lưu đợt mới trong một học kỳ. | Chỉ một lần lưu thành công. Hủy tạo mới không sinh bản ghi. | NOT RUN |
| TC-ORG-18 | Admin/API; database thử | Gửi create với mã đợt/đề tài/hội đồng tự đặt; thử write đổi mã nội bộ hoặc mã trường trên bản ghi đã lưu. | Bị chặn bằng thông báo nghiệp vụ; chỉnh sửa qua API/import cũng không vượt được khóa mã. Mã dữ liệu cũ không bị đổi khi nâng cấp. | NOT RUN |

### 4.3. Đợt đồ án và đăng ký

Đường dẫn: **Đợt Đồ Án → Đợt làm đồ án / Sinh viên tham gia**.

| Mã | Điều kiện / vai trò | Các bước | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- |
| TC-DOT-01 | BCN; đợt mới | New, nhập Năm học và chọn Học kỳ rồi lưu. | Tên đợt tự sinh; mã chỉ đọc và được cấp DOT-YYYY-NNNN khi lưu; đợt ở Chuẩn bị mở đợt. Ngày bắt đầu/mã học phần chờ import Excel. | NOT RUN |
| TC-DOT-02 | BCN; chưa có điểm khóa | Thử `30/20/40`, rồi `-10/60/50`, mỗi lần lưu/hủy lỗi; thử `0/50/50`. | Hai bộ đầu bị chặn, bộ cuối hợp lệ. Khôi phục `30/20/50` trước test điểm. | NOT RUN |
| TC-DOT-03 | BCN | Nhập kết thúc bảo vệ trước bắt đầu và lưu. | Bị chặn; cùng ngày được phép theo ràng buộc hiện tại. | NOT RUN |
| TC-DOT-04 | BCN; Chuẩn bị | Bấm Mở chọn đề tài khi danh sách trống. Thêm A/B rồi bấm lại. | Danh sách trống bị chặn; có sinh viên thì đợt chuyển Đang chọn đề tài. | NOT RUN |
| TC-DOT-05 | BCN; A đã có trong đợt | Thêm A lần nữa vào cùng đợt. | Không trùng danh sách. | NOT RUN |
| TC-DOT-06 | SV-A; đợt đối chứng | Tìm đợt chưa có tên A. | Đợt không xuất hiện. | NOT RUN |
| TC-DOT-07 | SV-A | Tìm nút New trong danh sách sinh viên tham gia. | Không có nút tạo dòng tham gia. | NOT RUN |
| TC-DOT-08 | SV-A; GV-HD | Tìm nút giao đề tài hoặc xác nhận danh sách học phần. | Hai quyền này chỉ dành cho BCN. | NOT RUN |
| TC-DOT-09 | BCN; đợt đang chọn | Bấm Bắt đầu thực hiện khi A mới chọn, chưa được giao đề tài. | Bị chặn tới khi mọi sinh viên trong danh sách đều được giao. | NOT RUN |
| TC-DOT-10 | BCN; A đã giao đề tài | Thử đổi sinh viên hoặc đợt trên đăng ký A, lưu. | Bị chặn vì đã giao đề tài; hủy thay đổi. | NOT RUN |
| TC-DOT-11 | BCN; đợt đã bắt đầu thực hiện | Thử thêm C vào danh sách đợt. | Bị chặn vì giai đoạn chọn và giao đề tài đã kết thúc. | NOT RUN |
| TC-DOT-12 | BCN; Giai đoạn bảo vệ, HĐ chưa hoàn thành | Bấm Kết thúc đợt, xác nhận. | Bị chặn, yêu cầu hoàn thành hội đồng; trạng thái giữ nguyên. | NOT RUN |
| TC-DOT-13 | BCN; đợt Chuẩn bị | Bấm Import sinh viên từ Excel → Tải file mẫu trước khi tải lên file. | Tải được .xlsx ngay. Mẫu có Mã sinh viên/Họ tên/Email/Ngày bắt đầu/Mã học phần; không có sinh viên mẫu dễ import nhầm. | NOT RUN |
| TC-DOT-14 | BCN; đợt mới chưa có thông tin học phần | File gồm hai MSSV mới và một sinh viên đã có; điền đúng năm cột, Kiểm tra dữ liệu. | Hiện số tạo mới/dùng lại và ngày bắt đầu/mã học phần dự kiến. Chưa thay đổi thông tin đợt hoặc tạo tài khoản. | NOT RUN |
| TC-DOT-15 | BCN/SV; file hợp lệ | Chọn mật khẩu ban đầu → Xác nhận import. Đăng nhập bằng từng MSSV mới. | Có tài khoản Sinh viên hoạt động, đăng nhập được bằng MSSV/mật khẩu đã chọn, thấy đúng đợt. Hồ sơ cũ giữ nguyên mật khẩu và thông tin. | NOT RUN |
| TC-DOT-16 | BCN; đã import thành công | Bấm xác nhận lại; sau đó import lại cùng file. | Không tạo trùng hồ sơ/tài khoản/tham gia. Xem trước lần sau báo Đã có trong đợt và bỏ qua các dòng đó. | NOT RUN |
| TC-DOT-17 | BCN; file lỗi | Lần lượt thử MSSV/email lặp, email sai, lớp không tồn tại, thiếu cột, họ tên khác hồ sơ đã có hoặc MSSV là login GV. | Báo lỗi rõ theo dòng hoặc tên cột; không import một phần hoặc tự liên kết tài khoản khác, không tự sửa hồ sơ hiện tại. | NOT RUN |
| TC-DOT-18 | BCN; MSSV có số 0 đầu | Thử .xlsx và .xls với MSSV dạng Text; thử số có định dạng đệm 0 và ô công thức trong .xlsx. | Bảo toàn đúng MSSV/tên đăng nhập; công thức .xlsx phải dán thành giá trị trước khi import. Không tự làm tròn MSSV quá 15 chữ số lưu dạng số. | NOT RUN |
| TC-DOT-19 | SV/GV; đợt đã thực hiện hoặc kết thúc | Tìm/gọi chức năng import; thử mở bằng API. | SV/GV không có nút và server từ chối. BCN cũng không import vào đợt đã bắt đầu thực hiện. | NOT RUN |
| TC-DOT-20 | BCN; database thử | Sau xem trước, thêm một người từ phiên khác rồi xác nhận import; mô phỏng lỗi khi tạo tham gia. | Yêu cầu kiểm tra lại khi danh sách đã đổi. Nếu tạo tham gia thất bại, hồ sơ/tài khoản mới trong lần import cũng hoàn tác, không để tài khoản mồ côi. | NOT RUN |
| TC-DOT-21 | BCN; New đợt | Nhập Năm học 2026-2027, chọn Học kỳ 1, sau đó đổi Học kỳ 2. Thử năm học 2026-2028. | Tên tự thành ĐATN HK1 2026 - 2027 rồi ĐATN HK2 2026 - 2027. Năm học không liên tiếp bị chặn; tên chỉ đọc. | NOT RUN |
| TC-DOT-22 | BCN/SV; file đúng năm cột, không có lớp | Xác nhận import, đăng nhập MSSV mới và mở Đợt đồ án của tôi. | Tạo tài khoản và tham gia đúng đợt khi lớp/chuyên ngành để trống; không sinh danh mục giả. Ngày bắt đầu/mã học phần lấy từ Excel và chỉ đọc. | NOT RUN |
| TC-DOT-23 | BCN; file khác ngày/mã học phần | Thử file có hai ngày bắt đầu, hai mã học phần, ngày sai, hoặc thông tin khác lần import đầu. | Báo lỗi theo dòng; không ghi đè thông tin đợt và không tạo tài khoản một phần. | NOT RUN |
| TC-DOT-24 | BCN; file đúng năm cột | Để trống ô Email, rồi thử email không theo MSSV@sv.ute.udn.vn. | Ô trống được tự điền đúng quy tắc; email khác quy tắc bị chặn. | NOT RUN |

### 4.4. Ngân hàng đề tài và giao đề tài

| Mã | Điều kiện / vai trò | Các bước | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- |
| TC-TOP-01 | GV-HD; BCN | GV-HD đề xuất, BCN duyệt. Tạo bản khác cho nhánh Từ chối. | Sinh viên chọn được khi đề xuất đã duyệt và đợt đang mở chọn. | NOT RUN |
| TC-TOP-02 | SV-A; GV-HD | Mở Ngân hàng đề tài, kiểm tra tạo/duyệt. | Được gửi đề xuất theo vai trò và giai đoạn; không được duyệt. Sinh viên phải có tên trong đợt và chưa được giao đề tài. | NOT RUN |
| TC-TOP-03 | BCN; trước khi giao A | Tạo đề tài, thử chọn đăng ký chưa duyệt/bị từ chối. | Bộ chọn chỉ gợi ý đăng ký đã duyệt; không giao cho đăng ký chưa duyệt. | NOT RUN |
| TC-TOP-04 | BCN; A đã có đề tài | Tạo đề tài khác cùng đăng ký A, để hệ thống sinh mã. | Chặn: mỗi đăng ký chỉ có một đề tài. | NOT RUN |
| TC-TOP-05 | BCN; đề tài chưa khóa | Thử chọn nguồn đề xuất chưa duyệt hoặc thuộc đợt đối chứng; sau đó chọn nguồn đã duyệt cùng đợt. | Không gợi ý nguồn sai đợt/chưa duyệt; nguồn đúng lưu được. | NOT RUN |
| TC-TOP-06 | SV-A | Sửa mô tả/link mã nguồn/demo của A, lưu/tải lại. Thử sửa tên/mã, GVHD, điểm, cờ duyệt. | Nội dung/link lưu được; trường quản lý chỉ đọc. | NOT RUN |
| TC-TOP-07 | SV-B | Tìm A hoặc mở đường dẫn A sao chép từ phiên SV-A. | Không truy cập được A; không yêu cầu thông báo phải nguyên văn một loại lỗi. | NOT RUN |

### 4.5. Cấu hình, nộp và duyệt báo cáo

BCN: **Đề Tài & Tiến Độ → Cấu hình đợt báo cáo**. SV: **Tổng quan → Việc cần làm**, hoặc **Các mốc báo cáo của tôi → Chuẩn bị báo cáo**. Từ phiên bản 17, lưu tạo **bản nháp**; phải bấm **Nộp báo cáo** để gửi tới GVHD. Menu **Nộp báo cáo tiến độ** cho xem bản nháp của mình và lịch sử các lần nộp.

| Mã | Điều kiện / vai trò | Các bước | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- |
| TC-REP-01 | BCN | Tạo thứ tự `0`; rồi thử `1` đã có trong đợt chính. | 0 bị chặn; thứ tự trùng cùng đợt bị chặn. Thứ tự 1 ở đợt khác được phép. | NOT RUN |
| TC-REP-02 | SV-A; Đang thực hiện | New bài nộp, chọn A, thử tìm đợt báo cáo đối chứng. | Chỉ gợi ý đợt báo cáo cùng đợt đồ án. | NOT RUN |
| TC-REP-03 | SV-A; Đang thực hiện | Chuẩn bị báo cáo chưa tải tệp → Lưu nháp, rồi Nộp báo cáo. | Lưu nháp được, chưa có ngày nộp; Nộp báo cáo bị chặn thiếu tệp. URL chỉ đọc, không thay thế tệp. | NOT RUN |
| TC-REP-04 | SV-A; bản 1 được yêu cầu sửa | Sửa và nộp lại → tải tệp → Lưu nháp → Nộp báo cáo. | Lưu nháp chưa phải bài nộp. Sau Nộp báo cáo thành phiên bản 2, chờ duyệt; giữ bản 1/phản hồi cũ. | NOT RUN |
| TC-REP-05 | GV-HD; bài mới nhất chờ duyệt, có bản cũ cần sửa | Nhập nhận xét rồi bấm Đạt yêu cầu. Kiểm tra lại với Yêu cầu sửa và nộp lại và Không đạt. | Đang gõ vẫn sửa được, không hiện nhầm cảnh báo bản cũ. Sau bấm giữ đúng bài, hiển thị đúng kết quả và nhận xét đã lưu. SV thấy cùng kết quả; tệp, phiên bản và ngày nộp không đổi. | NOT RUN |
| TC-REP-06 | SV-A | Mở bài đã nộp, thử đổi file/đợt/phiên bản/phản hồi hoặc duyệt. | Không ghi đè bài đã nộp, không có nút duyệt. Sửa qua Thu hồi nếu còn được phép, hoặc Sửa và nộp lại khi GVHD yêu cầu. | NOT RUN |
| TC-REP-07 | HĐ-2 không là GVHD A | Tìm/mở bài A, thử duyệt. | Không đọc/duyệt được; quyền hội đồng không tự có quyền duyệt tiến độ. | NOT RUN |
| TC-REP-08 | SV-A; hạn 1 ngày mai, hạn 2 hôm qua | Nộp vào cả hai đợt; đối chiếu Nộp trễ. | Đợt 1 False, đợt 2 True theo ngày Việt Nam. Không yêu cầu tick phải màu đỏ. | NOT RUN |
| TC-REP-09 | GV-HD hoặc BCN | Tải tệp đã nộp, mở bằng ứng dụng đọc. | Đúng tên/nội dung tệp thật. Không dùng file mẫu giả để kết luận lỗi tải file. | NOT RUN |
| TC-REP-10 | SV-A; A Chờ xác nhận/Chờ bảo vệ | Tạo bài báo cáo mới cho A. | Bị chặn: chỉ nộp khi đề tài Đang thực hiện. | NOT RUN |
| TC-REP-11 | BCN; A/B trong danh sách | Tạo mốc báo cáo mới. SV mở Thông Báo → Thông báo của tôi. | Có thông báo tên mốc, hạn nộp và hướng dẫn nộp; người gửi là BCN tạo mốc. SV thêm vào danh sách sau đó cũng nhận thông báo của các mốc đã cấu hình. | NOT RUN |
| TC-REP-12 | SV-A; đã giao đề tài, đợt thực hiện | Mở Tổng quan → Chuẩn bị báo cáo → tải PDF/Word → Lưu nháp → Nộp báo cáo; GVHD yêu cầu sửa, SV nộp lại. | Đúng đề tài/mốc. Sau nộp danh sách hiện trạng thái và bài mới nhất; bản sửa có phiên bản tiếp theo. | NOT RUN |
| TC-REP-13 | SV-C ngoài danh sách đợt chính | Mở Các mốc báo cáo của tôi; tìm mốc đợt chính hoặc thử mở bằng URL đã biết. | Không tìm/đọc/nộp được mốc của đợt không tham gia. | NOT RUN |
| TC-REP-14 | BCN; đã thông báo mốc | Đổi hạn nộp và lưu; sau đó lưu lại cùng giá trị. | Có thông báo cập nhật hạn mới; lưu không đổi nội dung không gửi lặp. | NOT RUN |
| TC-REP-15 | BCN; còn đề tài chưa nộp/duyệt báo cáo hoặc chưa được GVHD xét | Bấm Bắt đầu bảo vệ, xác nhận. | Bị chặn, nêu đề tài chưa xử lý; đợt còn Đang thực hiện. Sau khi tất cả được xét và báo cáo đạt thì chuyển được. | NOT RUN |
| TC-REP-16 | GVHD; bài chờ duyệt hoặc đã đạt nhưng đề tài chưa xác nhận bảo vệ | Mở đợt → mốc báo cáo → Xem bài nộp → Nhận xét. Hoặc từ hộp thoại bài nộp bấm Nhập nhận xét. Nhập phản hồi và lưu, rồi đăng nhập SV xem lại. | Bài mở ở màn hình chính, nhập/lưu được nhận xét. SV đọc được phản hồi; tệp, ngày nộp, phiên bản và trạng thái duyệt giữ nguyên nếu chỉ sửa nhận xét. SV/GV khác không sửa được; bài đã dùng xác nhận bảo vệ vẫn khóa. | NOT RUN |
| TC-REP-17 | SV; bản mới nhất được yêu cầu sửa, đề tài đang thực hiện | Mở bài → Sửa và nộp lại → chọn tệp → Lưu nháp → Nộp báo cáo. Mở bản cũ → Xem bản mới nhất. | Bản sửa ban đầu là nháp, chưa có lần/ngày nộp. Khi nộp mới cấp phiên bản tiếp theo. Tệp/nhận xét cũ giữ nguyên, không tạo trùng bài chờ. | NOT RUN |
| TC-REP-18 | SV-A; chưa nộp mốc 1 | Tải tệp, Lưu nháp, thay tệp rồi Lưu nháp; đăng nhập GVHD và SV-B tìm/tải tệp đó. | A sửa được bản nháp, mỗi mốc chỉ một nháp. GVHD/B không đọc hoặc tải được, GVHD chưa có thông báo nộp. Nháp không đủ điều kiện xét bảo vệ. | NOT RUN |
| TC-REP-19 | SV-A; bài mới nhất đang chờ, trước hạn, GVHD chưa xử lý | Thu hồi để sửa → xác nhận → đổi tệp nháp → Nộp báo cáo. | Bài cũ Đã thu hồi, giữ ngày/phiên bản/tệp. Nháp sao tệp cũ, chỉnh được; nộp lại tăng phiên bản. GVHD nhận thông báo thu hồi và lần nộp mới. | NOT RUN |
| TC-REP-20 | SV-A; bài đang chờ; GVHD đã bấm Nhận xét hoặc lưu phản hồi | SV tải lại, thử Thu hồi để sửa, kể cả gọi API. | Không có nút hoặc server chặn thu hồi; chờ GVHD yêu cầu sửa để nộp lại. | NOT RUN |
| TC-REP-21 | SV-A; mốc đã quá hạn nhưng chưa ngừng nhận | Nộp bài, thử thu hồi ngay khi chưa được nhận xét. | Cho nộp trễ, cờ Nộp trễ bật; không được thu hồi quá hạn. | NOT RUN |
| TC-REP-22 | BCN/SV; mốc mới, đề tài còn thực hiện | BCN đặt giờ mở tương lai; SV lưu nháp và thử nộp. Sau đó đặt giờ mở quá khứ, hạn quá khứ và giờ ngừng nhận quá khứ; thử nộp. | Lưu nháp được. Chặn nộp trước giờ mở hoặc sau giờ ngừng nhận. BCN không lưu được lịch mở sau hạn hoặc đóng trước hạn. | NOT RUN |
| TC-REP-23 | SV/GVHD | SV nộp; GVHD nhận xét và Yêu cầu sửa. Mở Tổng quan → Thông báo mỗi người → Mở công việc liên quan. | Nộp gửi riêng tới đúng GVHD, phản hồi gửi riêng tới đúng SV. Người gửi là người thao tác; mở đúng bài và đánh dấu thông báo của mình đã đọc. Không lộ tới SV khác trong đợt. | NOT RUN |
| TC-REP-24 | SV-A; bài đang chờ hoặc đã đạt | Thử Chuẩn bị báo cáo/New thêm nháp cùng đề tài/mốc. | Không cho tạo thêm nháp trong hai trạng thái này. Với bài đang chờ, chỉ thu hồi khi đủ điều kiện; với bài đạt, chờ GVHD yêu cầu sửa. | NOT RUN |

### 4.6. Điều kiện bảo vệ và nhánh từ chối

Chạy nhánh theo thứ tự: thiếu bài → bản mới chưa đạt → duyệt đủ → gửi → từ chối → cho bổ sung → gửi lại → xác nhận, trước khi chốt hội đồng.

| Mã | Điều kiện / vai trò | Các bước | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- |
| TC-DEF-01 | SV-A; A Đang thực hiện, thiếu đợt đạt | Gửi yêu cầu bảo vệ. | Bị chặn, cần báo cáo đạt ở tất cả đợt; trạng thái không đổi. | NOT RUN |
| TC-DEF-02 | SV-A; bản cũ đạt, bản mới nhất đợt 1 chờ | Gửi yêu cầu bảo vệ. | Bị chặn dù bản cũ đạt; xét bản mới nhất từng đợt. | NOT RUN |
| TC-DEF-03 | SV-A; GVHD duyệt toàn bộ bản mới nhất | Gửi yêu cầu bảo vệ, tải lại. | Thành Chờ GVHD xác nhận bảo vệ; nút gửi biến mất. | NOT RUN |
| TC-DEF-04 | HĐ-1/HĐ-2; A chờ xác nhận | Mở A nếu có quyền đọc, tìm nút xác nhận/từ chối. | Không xác nhận thay GVHD; quyền đọc không đồng nghĩa quyền duyệt. | NOT RUN |
| TC-DEF-05 | GV-HD; A chờ xác nhận | Không đủ điều kiện → xác nhận. Sau đó Cho phép bổ sung báo cáo. | Đầu tiên Không được bảo vệ, cờ duyệt tắt; sau đó Đang thực hiện để SV nộp bổ sung. | NOT RUN |
| TC-DEF-06 | SV-A; bổ sung đủ bài đạt | Gửi lại; GVHD Xác nhận đủ điều kiện bảo vệ. | Thành Đủ điều kiện chờ bảo vệ, cờ đồng ý bật. | NOT RUN |

### 4.7. Hội đồng, phiếu chấm và khóa điểm

Đường dẫn: **Hội Đồng & Chấm Điểm → Hội đồng bảo vệ (Lịch Calendar) / Phiếu chấm điểm**.

| Mã | Điều kiện / vai trò | Các bước | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- |
| TC-COU-01 | BCN; HĐ Dự thảo | Để thiếu thành viên hoặc đề tài rồi Chốt lịch. | Bị chặn, cần cả hai danh sách. | NOT RUN |
| TC-COU-02 | BCN; HĐ Dự thảo | Thêm cùng GV hai lần, lưu. | Chặn thành viên trùng. | NOT RUN |
| TC-COU-03 | BCN; đề tài chưa khóa | Thử gán HĐ khác đợt; thử HĐ cùng đợt khác chuyên ngành. | Khác đợt không được gợi ý; khác chuyên ngành không lưu được. | NOT RUN |
| TC-COU-04 | BCN; HĐ có A chưa được duyệt bảo vệ | Chốt lịch. | Bị chặn tới khi GVHD xác nhận A đủ điều kiện. | NOT RUN |
| TC-COU-05 | BCN; đã Chốt lịch | Xem tab thành viên/đề tài; chuyển đợt sang Giai đoạn bảo vệ rồi Bắt đầu chấm / Tạo phiếu. | Tab chỉ đọc, không nút thêm/xóa dòng; tạo đủ phiếu chưa có, không nhân đôi phiếu cũ. Chưa chuyển đợt sang bảo vệ thì bị chặn bắt đầu chấm. | NOT RUN |
| TC-COU-06 | HĐ-1 | Tìm hoặc mở đường dẫn phiếu HĐ-2 từ phiên riêng. | Không đọc/sửa được phiếu người khác. | NOT RUN |
| TC-COU-07 | HĐ-1; phiếu chưa khóa | Thử `-1`, `10,01` từng ô điểm, lưu/hủy lỗi; thử `0`, `10`. | Ngoài 0–10 bị chặn; 0/10 hợp lệ. Khôi phục điểm E2E trước xác nhận. | NOT RUN |
| TC-COU-08 | HĐ-1; chưa xác nhận | Nhập/lưu điểm, chưa xác nhận; BCN xem A. Sau đó HĐ-1 Xác nhận điểm và thử sửa phiếu đó khi HĐ-2 chưa chấm. | Chỉ nhập điểm chưa làm hoàn tất bảo vệ. Thiếu HĐ-2 thì A vẫn Chờ bảo vệ, chưa hiện TB/tổng kết/xếp loại. Phiếu HĐ-1 đã xác nhận không được sửa/xóa/hủy xác nhận. Phiếu xác nhận cuối cùng mới làm A tự hoàn tất và công bố kết quả. | NOT RUN |
| TC-COU-09 | GV-HD; chưa khóa | Thử điểm GVHD `-0,1`, `11`, rồi nhập `8`. | Hai giá trị sai bị chặn, 8 lưu được. | NOT RUN |
| TC-COU-10 | BCN; một đề tài còn thiếu phiếu xác nhận | Hoàn thành hội đồng. | Bị chặn; hội đồng vẫn Đang chấm. Các đề tài đã đủ điểm vẫn giữ Đã bảo vệ xong và đã khóa; đề tài thiếu điểm tiếp tục chờ. | NOT RUN |
| TC-COU-11 | BCN; đủ phiếu E2E | Đối chiếu trạng thái/TB/tổng/xếp loại A/B trước khi hoàn thành HĐ. | A/B đã tự hoàn tất và khóa điểm: A `9/9/8,70/Giỏi`; B `7/7/7,00/Khá`. Hoàn thành HĐ không làm thay đổi kết quả. | NOT RUN |
| TC-COU-12 | HĐ-1, GV-HD; đã hoàn thành | Thử sửa điểm/nhận xét phiếu và điểm GVHD. | Chỉ đọc hoặc bị chặn; dữ liệu chấm đã khóa không đổi. | NOT RUN |
| TC-COU-13 | BCN; đợt có điểm khóa | Đổi trọng số thành bộ vẫn tổng 100%, ví dụ `20/30/50`, lưu. | Bị chặn do có điểm khóa; hủy thay đổi. | NOT RUN |
| TC-COU-14 | BCN; hội đồng Dự thảo; hai đề tài đủ điều kiện chưa phân công | Bấm Chọn đề tài bảo vệ, chọn cả hai đề tài rồi Thêm vào hội đồng. Thử mở bộ chọn bằng SV/GV; thử chọn đề tài sai đợt/chuyên ngành hoặc đã có hội đồng qua API. | Chỉ đưa đề tài đã có vào hội đồng, giữ nguyên mã, báo cáo, điểm và số lượng đề tài. Không mở form tạo đề tài mới. SV/GV không có quyền; chọn sai hoặc danh sách đã cũ bị chặn toàn bộ. | NOT RUN |

### 4.8. Ảnh và lưu chiểu

| Mã | Điều kiện / vai trò | Các bước | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- |
| TC-ARC-01 | SV-A | Thư viện ảnh Showcase → New, chọn A, nhập tiêu đề, tải PNG/JPG thật, mô tả, lưu. | Ảnh hiện trong danh sách và tab ảnh của A khi tải lại. | NOT RUN |
| TC-ARC-02 | SV-B | Tìm/mở đường dẫn ảnh A, thử sửa. | Không truy cập/sửa được ảnh A. | NOT RUN |
| TC-ARC-03 | BCN; đã bảo vệ, thiếu link nguồn hoặc ảnh | Xác nhận lưu chiểu. | Bị chặn yêu cầu đủ link/ảnh. Chạy trước khi bổ sung dữ liệu thành công. | NOT RUN |
| TC-ARC-04 | BCN; đã bảo vệ, đủ link/ảnh | Xác nhận lưu chiểu. | Thành Đã nộp lưu chiểu, điểm giữ nguyên, nút xác nhận biến mất. | NOT RUN |

### 4.9. Thông báo và trạng thái đọc

Đường dẫn: **Thông Báo → Quản lý thông báo / Thông báo của tôi**. A/B có tên trong danh sách học phần, C không tham gia đợt.

| Mã | Điều kiện / vai trò | Các bước | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- |
| TC-NOT-01 | BCN | Tạo Thông báo TEST LAN01 sau khi đã phân công GVHD/hội đồng, chọn đợt chính, nội dung, lưu; xem Người nhận. | Có A/B, GVHD và các thành viên HĐ liên quan; không tự thêm C; người gửi là tài khoản hiện tại. | NOT RUN |
| TC-NOT-02 | SV-A; BCN | A mở Thông báo của tôi → thông báo test → Đánh dấu đã đọc. BCN xem Người nhận. | A đã đọc, có ngày đọc; B chưa đọc giữ nguyên. | NOT RUN |
| TC-NOT-03 | SV-C | Tìm/mở thông báo chỉ gửi A/B. | Không đọc được. | NOT RUN |
| TC-NOT-04 | BCN | Đồng bộ người nhận hai lần, đếm dòng. Nếu có SV mới được duyệt sau khi đăng, đồng bộ thêm. | Không tạo trùng; thêm SV mới được duyệt. | NOT RUN |
| TC-NOT-05 | BCN; đã có người nhận | Đổi đợt thông báo sang đối chứng, lưu. | Bị chặn; hủy thay đổi. | NOT RUN |
| TC-NOT-06 | BCN; SV-A | BCN thêm tệp thật ở tab đính kèm, lưu; A mở thông báo và tải. | A tải được tệp đúng; người không nhận không truy cập được theo quyền. | NOT RUN |
| TC-NOT-07 | SV-A; GV-HD | Kiểm tra quyền tạo thông báo. GVHD mở thông báo của đợt đã được phân công và đánh dấu đã đọc. | SV/GVHD không được đăng thông báo chính thức. GVHD là người nhận theo phân công; nút đánh dấu đã đọc ẩn sau khi đã đọc. | NOT RUN |

### 4.10. Trao đổi tiến độ

Đường dẫn: **Thông Báo → Trao đổi tiến độ**. Chỉ gửi nội dung thử vào đề tài TEST.

| Mã | Điều kiện / vai trò | Các bước | Kết quả mong đợi | Kết quả thực tế |
| --- | --- | --- | --- | --- |
| TC-MSG-01 | SV-A | New → chọn A → nhập TEST LAN01: Em đã nộp báo cáo → lưu. | Người gửi A, mặc định chưa đọc. | NOT RUN |
| TC-MSG-02 | GV-HD | Mở tin A, Đánh dấu đã đọc; tạo tin phản hồi. | Tin A đã đọc; phản hồi có người gửi GVHD. | NOT RUN |
| TC-MSG-03 | SV-A; tin A đã được đọc | Sửa nội dung tin mình gửi, lưu/tải lại. | Nội dung đổi, trạng thái về chưa đọc. | NOT RUN |
| TC-MSG-04 | SV-A | Mở tin do GVHD gửi, thử sửa nội dung. | Không sửa được tin người khác; được đánh dấu đọc khi là người nhận. | NOT RUN |
| TC-MSG-05 | SV-B; HĐ-2 | Tìm/mở tin A hoặc thử gửi vào A. | Không truy cập/gửi được nếu không là SV thực hiện/GVHD. Vai trò HĐ không tự có quyền trao đổi tiến độ. | NOT RUN |
| TC-MSG-06 | SV-A | Lưu tin trống nội dung; mở tin do mình gửi, tìm nút đánh dấu đọc. | Không lưu được nội dung trống; nút tự đánh dấu tin mình đã đọc không hiện. | NOT RUN |

## 5. Hồi quy các điều kiện liên quan nhiều bước

TC-GAP-01 đến TC-GAP-04 đã được bổ sung điều kiện kiểm soát trong bản sửa luồng 18.0.1.3.0 và có ca kiểm thử tự động liên quan. Các ô bên dưới vẫn NOT RUN để bạn xác nhận thủ công. TC-GAP-05/06 là quy tắc chưa thống nhất, chưa được triển khai trong lần sửa luồng này.

| Mã | Cách thử trên dữ liệu TEST | Kết quả mong muốn | Kết quả thực tế |
| --- | --- | --- | --- |
| TC-GAP-01 | A chờ GVHD xác nhận; đổi bài mới nhất từ Đạt sang Cần sửa rồi thử xác nhận bảo vệ. | Kiểm tra lại điều kiện/thu hồi yêu cầu; không xác nhận khi bản mới nhất chưa đạt. | NOT RUN |
| TC-GAP-02 | Chưa nhập điểm GVHD A; xác nhận đủ phiếu HĐ. Sau đó GVHD bấm Xác nhận điểm GVHD với điểm 0. | Trước đó A vẫn chờ và không hiện kết quả; sau xác nhận 0, A tự chuyển Đã bảo vệ xong và hiện đủ kết quả. Điểm 0 cũ cần được xác nhận lại. | NOT RUN |
| TC-GAP-03 | HĐ đã chốt/đang chấm; thử đổi HĐ trên form đề tài, thêm thành viên qua đường dẫn khác hoặc đổi lịch. | Phân công/lịch/phiếu vẫn nhất quán theo quy trình đã chốt; không vượt khóa bằng màn hình khác. | NOT RUN |
| TC-GAP-04 | Đợt kết thúc; BCN thử tạo thêm đề tài/đợt báo cáo; SV thử nộp vào đề tài còn Đang thực hiện. | Có quy tắc đóng dữ liệu nhất quán, không chỉ đổi nhãn trạng thái. | NOT RUN |
| TC-GAP-05 | Gán số đề tài vượt hạn mức hướng dẫn của một GV test. | Nếu hạn mức là điều kiện bắt buộc thì phải chặn/cảnh báo; cần xác nhận chính sách. | NOT RUN |
| TC-GAP-06 | Lập HĐ trùng giờ/phòng hoặc trùng GV với HĐ khác. | Phát hiện xung đột nếu yêu cầu quản lý lịch; có Calendar không chứng minh đã chặn trùng lịch. | NOT RUN |

## 6. Ca nâng cao và phạm vi chưa triển khai

Các ca API dưới đây dành cho người biết Odoo/API và môi trường test riêng, không bắt buộc để hoàn thành kiểm thử thao tác giao diện. Không dùng Admin để chứng minh người dùng thường đã bị chặn.

| Mã | Kiểm tra nâng cao | Kết quả cần đạt | Kết quả thực tế |
| --- | --- | --- | --- |
| TC-API-01 | SV ghi trạng thái đề tài trực tiếp, bỏ qua nút yêu cầu bảo vệ. | Bị từ chối; không vượt điều kiện báo cáo. | NOT RUN |
| TC-API-02 | GV tạo/sửa phiếu người khác hoặc gán thành viên HĐ khác. | Bị từ chối kể cả gửi trực tiếp ID. | NOT RUN |
| TC-API-03 | Sửa user_id hồ sơ, giả người gửi tin, sửa ngày đọc của người khác. | Không chiếm hồ sơ; server xác định người gửi; không sửa trạng thái đọc người khác. | NOT RUN |
| TC-API-04 | Hai yêu cầu nộp đồng thời cùng đề tài/đợt báo cáo. | Không trùng phiên bản; nếu tranh chấp phải trả lỗi xử lý được, không mất bài đã nộp thành công. | NOT RUN |
| TC-API-05 | Nộp 23:59 và 00:01 giờ Việt Nam quanh hạn bằng dữ liệu có kiểm soát. | Trễ theo ngày Việt Nam, không lệch vì UTC/múi giờ người mở. | NOT RUN |

**Chưa triển khai để nghiệm thu:** tự động phân công giảng viên phản biện và xuất phiếu/báo cáo PDF QWeb. Không đánh dấu PASS dựa vào README. Tải file SV đã nộp không phải chức năng hệ thống xuất PDF.

**Chưa quy định chặt trong source:** loại/kích thước tệp, định dạng email/số điện thoại, số thành viên/cơ cấu bắt buộc của hội đồng, cấm GVHD chấm đề tài mình hướng dẫn. Nếu là tiêu chí nghiệm thu, cần thống nhất quy tắc rồi thêm ca cụ thể.

## 7. Mẫu ghi lỗi và hoàn tất

| Trường | Nội dung điền |
| --- | --- |
| Mã lỗi / mã test | Ví dụ BUG-01 / TC-DEF-02 |
| Ngày giờ / phiên bản | Thời điểm test, phiên bản module |
| Vai trò / tài khoản | Người test, vai trò thực tế |
| Dữ liệu | Mã đợt/đề tài/báo cáo/hội đồng |
| Bước tái hiện | Bắt đầu từ đâu, bấm gì, nhập gì |
| Mong đợi | Chép từ ca test hoặc mô tả yêu cầu |
| Thực tế | Thông báo lỗi, trạng thái trước/sau, ảnh do bạn chụp nếu có |
| Mức độ | Chặn luồng / Sai dữ liệu hoặc quyền / Giao diện |
| Test lại | Chưa sửa / Chờ test lại / PASS sau sửa |

Khi kết thúc, ghi tổng PASS/FAIL/BLOCKED/NOT RUN; khôi phục số điện thoại đã đổi, hủy chỉnh sửa chưa lưu. Giữ dữ liệu TEST để tái hiện lỗi hoặc dọn theo kế hoạch trên môi trường test. Không chạy lại script sinh dữ liệu mẫu để reset: script có thể ghi đè bản ghi mẫu đang dùng.


</details>

</details>
