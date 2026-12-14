-- Phần áp dụng riêng cho Odoo. Xem database/README.md.

ALTER TABLE erd."NGUOIDUNG"
    ALTER COLUMN "email" DROP NOT NULL,
    ALTER COLUMN "matKhau" DROP NOT NULL,
    ALTER COLUMN "sdt" DROP NOT NULL,
    ALTER COLUMN "ngayTao" DROP NOT NULL;

-- Giữ lịch sử khi người gửi hoặc người nhận không có vai trò đồ án.
ALTER TABLE erd."TINNHAN" ALTER COLUMN "idNguoiGui" DROP NOT NULL;
ALTER TABLE erd."THONGBAO" ALTER COLUMN "idNguoiGui" DROP NOT NULL;
ALTER TABLE erd."NGUOINHANTHONGBAO" ALTER COLUMN "idNguoiNhan" DROP NOT NULL;

ALTER TABLE erd."GIANGVIEN"
    ALTER COLUMN "hocHamHocVi" DROP NOT NULL,
    ALTER COLUMN "hanMucHuongDan" DROP NOT NULL;

ALTER TABLE erd."SINHVIEN"
    ALTER COLUMN "idLopSinhHoat" DROP NOT NULL;

ALTER TABLE erd."DOTDOAN"
    ALTER COLUMN "maHocPhan" DROP NOT NULL,
    ALTER COLUMN "tenHocPhan" DROP NOT NULL,
    ALTER COLUMN "ngayBatDau" DROP NOT NULL,
    ALTER COLUMN "ngayBatDauBaoVe" DROP NOT NULL,
    ALTER COLUMN "ngayKetThucBaoVe" DROP NOT NULL;

ALTER TABLE erd."DOTBAOCAO"
    ALTER COLUMN "noiDungYeuCau" DROP NOT NULL;

ALTER TABLE erd."NGANHANGDETAI"
    ALTER COLUMN "moTa" DROP NOT NULL;

ALTER TABLE erd."DETAI"
    ALTER COLUMN "moTa" DROP NOT NULL;

ALTER TABLE erd."BAOCAO"
    ALTER COLUMN "tenTep" DROP NOT NULL,
    ALTER COLUMN "urlTep" DROP NOT NULL,
    ALTER COLUMN "ngayNop" DROP NOT NULL;

ALTER TABLE erd."HINHANHDETAI"
    ALTER COLUMN "url" DROP NOT NULL;

ALTER TABLE erd."TEPTHONGBAO"
    ALTER COLUMN "urlTep" DROP NOT NULL;

COMMENT ON COLUMN erd."NGUOIDUNG"."matKhau" IS 'Xác thực do Odoo quản lý. Không sao chép mật khẩu hoặc mã băm.';
COMMENT ON COLUMN erd."SINHVIEN"."idLopSinhHoat" IS 'Có thể để trống khi danh sách học phần chưa có lớp.';
COMMENT ON COLUMN erd."DETAI"."diemTongKet" IS 'Kết quả chính thức đã khóa theo quy định của trường.';
