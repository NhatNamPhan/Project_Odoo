-- ERD v4 • PostgreSQL 15+. Dùng schema riêng, dừng nếu đã tồn tại.
-- Chạy trong giao dịch của module hoặc của trình cài đặt SQL.
CREATE SCHEMA erd;
REVOKE ALL ON SCHEMA erd FROM PUBLIC;
COMMENT ON SCHEMA erd IS 'quanly_datn ERD v4';
CREATE TYPE erd."TrangThaiNguoiDung" AS ENUM ('hoat_dong', 'tam_khoa');
CREATE TYPE erd."TrangThaiDotDoAn" AS ENUM ('chuan_bi', 'dang_dang_ky', 'dang_thuc_hien', 'dang_bao_ve', 'luu_chieu', 'ket_thuc');
CREATE TYPE erd."TrangThaiDangKy" AS ENUM ('cho_duyet', 'da_duyet', 'tu_choi');
CREATE TYPE erd."LoaiDeTai" AS ENUM ('gv_de_xuat', 'sv_de_xuat', 'khoa_de_xuat');
CREATE TYPE erd."TrangThaiDeXuat" AS ENUM ('du_thao', 'cho_duyet', 'da_duyet', 'da_chon', 'tu_choi');
CREATE TYPE erd."TrangThaiDeTai" AS ENUM ('dang_thuc_hien', 'cho_xac_nhan_bao_ve', 'vang', 'cho_bao_ve', 'khong_duoc_bao_ve', 'da_bao_ve', 'da_luu_chieu');
CREATE TYPE erd."TrangThaiBaoCao" AS ENUM ('nhap', 'dang_cho', 'dat', 'can_sua', 'khong_dat', 'da_thu_hoi');
CREATE TYPE erd."TrangThaiHoiDong" AS ENUM ('du_thao', 'da_chot_lich', 'dang_cham', 'hoan_thanh');
CREATE TYPE erd."VaiTroHoiDong" AS ENUM ('chu_tich', 'thu_ky', 'uy_vien');
CREATE TYPE erd."TrangThaiPhieu" AS ENUM ('chua_cham', 'da_cham');

CREATE TABLE erd."VAITRO" (
    "idVaiTro" VARCHAR PRIMARY KEY,
    "tenVaiTro" VARCHAR NOT NULL
);

INSERT INTO erd."VAITRO" ("idVaiTro", "tenVaiTro") VALUES
    ('admin', 'Quản trị viên'),
    ('giang_vien', 'Giảng viên'),
    ('sinh_vien', 'Sinh viên');

CREATE TABLE erd."NGUOIDUNG" (
    "idNguoiDung" VARCHAR PRIMARY KEY,
    "idVaiTro" VARCHAR NOT NULL REFERENCES erd."VAITRO" ("idVaiTro") DEFERRABLE INITIALLY DEFERRED,
    "hoTen" VARCHAR NOT NULL,
    "email" VARCHAR NOT NULL UNIQUE,
    "matKhau" VARCHAR NOT NULL,
    "sdt" VARCHAR NOT NULL,
    "trangThai" erd."TrangThaiNguoiDung" NOT NULL,
    "ngayTao" TIMESTAMP WITHOUT TIME ZONE NOT NULL
);

CREATE TABLE erd."CHUYENNGANH" (
    "idChuyenNganh" VARCHAR PRIMARY KEY,
    "maChuyenNganh" VARCHAR NOT NULL UNIQUE,
    "tenChuyenNganh" VARCHAR NOT NULL
);

CREATE TABLE erd."GIANGVIEN" (
    "idGiangVien" VARCHAR PRIMARY KEY,
    "idNguoiDung" VARCHAR NOT NULL UNIQUE REFERENCES erd."NGUOIDUNG" ("idNguoiDung") DEFERRABLE INITIALLY DEFERRED,
    "idChuyenNganh" VARCHAR NOT NULL REFERENCES erd."CHUYENNGANH" ("idChuyenNganh") DEFERRABLE INITIALLY DEFERRED,
    "maGV" VARCHAR NOT NULL UNIQUE,
    "hocHamHocVi" VARCHAR NOT NULL,
    "hanMucHuongDan" INTEGER NOT NULL
);

CREATE TABLE erd."LOPSINHHOAT" (
    "idLopSinhHoat" VARCHAR PRIMARY KEY,
    "idChuyenNganh" VARCHAR NOT NULL REFERENCES erd."CHUYENNGANH" ("idChuyenNganh") DEFERRABLE INITIALLY DEFERRED,
    "maLop" VARCHAR NOT NULL UNIQUE,
    "tenLop" VARCHAR NOT NULL,
    "nienKhoa" VARCHAR NOT NULL
);

CREATE TABLE erd."SINHVIEN" (
    "idSinhVien" VARCHAR PRIMARY KEY,
    "idNguoiDung" VARCHAR NOT NULL UNIQUE REFERENCES erd."NGUOIDUNG" ("idNguoiDung") DEFERRABLE INITIALLY DEFERRED,
    "idLopSinhHoat" VARCHAR NOT NULL REFERENCES erd."LOPSINHHOAT" ("idLopSinhHoat") DEFERRABLE INITIALLY DEFERRED,
    "maSV" VARCHAR NOT NULL UNIQUE
);

CREATE TABLE erd."DOTDOAN" (
    "idDotDoAn" VARCHAR PRIMARY KEY,
    "maDot" VARCHAR NOT NULL UNIQUE,
    "tenDot" VARCHAR NOT NULL,
    "nienKhoa" VARCHAR NOT NULL,
    "hocKy" VARCHAR NOT NULL,
    "maHocPhan" VARCHAR NOT NULL,
    "tenHocPhan" VARCHAR NOT NULL,
    "ngayBatDau" DATE NOT NULL,
    "ngayBatDauBaoVe" DATE NOT NULL,
    "ngayKetThucBaoVe" DATE NOT NULL,
    "trangThai" erd."TrangThaiDotDoAn" NOT NULL
);

CREATE TABLE erd."DOTBAOCAO" (
    "idDotBaoCao" VARCHAR PRIMARY KEY,
    "idDotDoAn" VARCHAR NOT NULL REFERENCES erd."DOTDOAN" ("idDotDoAn") DEFERRABLE INITIALLY DEFERRED,
    "tenDotBaoCao" VARCHAR NOT NULL,
    "noiDungYeuCau" VARCHAR NOT NULL,
    "thuTu" INTEGER NOT NULL,
    "hanNop" DATE NOT NULL,
    "laBanCuoi" BOOLEAN NOT NULL,
    UNIQUE ("idDotDoAn", "thuTu")
);

CREATE TABLE erd."DANGKY" (
    "idDangKy" VARCHAR PRIMARY KEY,
    "idSinhVien" VARCHAR NOT NULL REFERENCES erd."SINHVIEN" ("idSinhVien") DEFERRABLE INITIALLY DEFERRED,
    "idDotDoAn" VARCHAR NOT NULL REFERENCES erd."DOTDOAN" ("idDotDoAn") DEFERRABLE INITIALLY DEFERRED,
    "trangThai" erd."TrangThaiDangKy" NOT NULL,
    "ngayDangKy" DATE NOT NULL,
    UNIQUE ("idSinhVien", "idDotDoAn")
);

CREATE TABLE erd."NGANHANGDETAI" (
    "idNganHangDeTai" VARCHAR PRIMARY KEY,
    "idDotDoAn" VARCHAR NOT NULL REFERENCES erd."DOTDOAN" ("idDotDoAn") DEFERRABLE INITIALLY DEFERRED,
    "idChuyenNganh" VARCHAR NOT NULL REFERENCES erd."CHUYENNGANH" ("idChuyenNganh") DEFERRABLE INITIALLY DEFERRED,
    "loaiDeTai" erd."LoaiDeTai" NOT NULL,
    "idGiangVienDeXuat" VARCHAR REFERENCES erd."GIANGVIEN" ("idGiangVien") DEFERRABLE INITIALLY DEFERRED,
    "idSinhVienDeXuat" VARCHAR REFERENCES erd."SINHVIEN" ("idSinhVien") DEFERRABLE INITIALLY DEFERRED,
    "tenDeTai" VARCHAR NOT NULL,
    "moTa" VARCHAR NOT NULL,
    "trangThai" erd."TrangThaiDeXuat" NOT NULL
);

CREATE TABLE erd."HOIDONG" (
    "idHoiDong" VARCHAR PRIMARY KEY,
    "idDotDoAn" VARCHAR NOT NULL REFERENCES erd."DOTDOAN" ("idDotDoAn") DEFERRABLE INITIALLY DEFERRED,
    "idChuyenNganh" VARCHAR NOT NULL REFERENCES erd."CHUYENNGANH" ("idChuyenNganh") DEFERRABLE INITIALLY DEFERRED,
    "maHoiDong" VARCHAR NOT NULL UNIQUE,
    "tenHoiDong" VARCHAR NOT NULL,
    "thoiGianBaoVe" TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    "diaDiem" VARCHAR NOT NULL,
    "trangThai" erd."TrangThaiHoiDong" NOT NULL
);

CREATE TABLE erd."DETAI" (
    "idDeTai" VARCHAR PRIMARY KEY,
    "idDangKy" VARCHAR NOT NULL UNIQUE REFERENCES erd."DANGKY" ("idDangKy") DEFERRABLE INITIALLY DEFERRED,
    "idNganHangDeTai" VARCHAR NOT NULL UNIQUE REFERENCES erd."NGANHANGDETAI" ("idNganHangDeTai") DEFERRABLE INITIALLY DEFERRED,
    "idGiangVienHuongDan" VARCHAR NOT NULL REFERENCES erd."GIANGVIEN" ("idGiangVien") DEFERRABLE INITIALLY DEFERRED,
    "idHoiDong" VARCHAR REFERENCES erd."HOIDONG" ("idHoiDong") DEFERRABLE INITIALLY DEFERRED,
    "maDeTai" VARCHAR NOT NULL UNIQUE,
    "tenDeTai" VARCHAR NOT NULL,
    "moTa" VARCHAR NOT NULL,
    "linkGithub" VARCHAR,
    "linkDemo" VARCHAR,
    "trangThai" erd."TrangThaiDeTai" NOT NULL,
    "gvhdDaDuyet" BOOLEAN NOT NULL,
    "nhanXetTongKet" VARCHAR,
    "diemGVHD" DECIMAL,
    "diemQuyen" DECIMAL,
    "diemHoiDongTB" DECIMAL,
    "diemTongKet" DECIMAL,
    "xepLoai" VARCHAR,
    "daKhoaDiem" BOOLEAN NOT NULL
);

CREATE TABLE erd."BAOCAO" (
    "idBaoCao" VARCHAR PRIMARY KEY,
    "idDeTai" VARCHAR NOT NULL REFERENCES erd."DETAI" ("idDeTai") DEFERRABLE INITIALLY DEFERRED,
    "idDotBaoCao" VARCHAR NOT NULL REFERENCES erd."DOTBAOCAO" ("idDotBaoCao") DEFERRABLE INITIALLY DEFERRED,
    "phienBan" INTEGER NOT NULL,
    "tenTep" VARCHAR NOT NULL,
    "urlTep" VARCHAR NOT NULL,
    "ngayNop" TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    "nopTre" BOOLEAN NOT NULL,
    "phanHoiGVHD" VARCHAR,
    "trangThai" erd."TrangThaiBaoCao" NOT NULL,
    UNIQUE ("idDeTai", "idDotBaoCao", "phienBan")
);

CREATE TABLE erd."HINHANHDETAI" (
    "idHinhAnh" VARCHAR PRIMARY KEY,
    "idDeTai" VARCHAR NOT NULL REFERENCES erd."DETAI" ("idDeTai") DEFERRABLE INITIALLY DEFERRED,
    "tenHinh" VARCHAR NOT NULL,
    "url" VARCHAR NOT NULL,
    "moTa" VARCHAR
);

CREATE TABLE erd."HOIDONGGIANGVIEN" (
    "idHoiDongGiangVien" VARCHAR PRIMARY KEY,
    "idHoiDong" VARCHAR NOT NULL REFERENCES erd."HOIDONG" ("idHoiDong") DEFERRABLE INITIALLY DEFERRED,
    "idGiangVien" VARCHAR NOT NULL REFERENCES erd."GIANGVIEN" ("idGiangVien") DEFERRABLE INITIALLY DEFERRED,
    "vaiTro" erd."VaiTroHoiDong" NOT NULL,
    UNIQUE ("idHoiDong", "idGiangVien")
);

CREATE TABLE erd."PHIEUCHAMDIEM" (
    "idPhieuChamDiem" VARCHAR PRIMARY KEY,
    "idDeTai" VARCHAR NOT NULL REFERENCES erd."DETAI" ("idDeTai") DEFERRABLE INITIALLY DEFERRED,
    "idHoiDongGiangVien" VARCHAR NOT NULL REFERENCES erd."HOIDONGGIANGVIEN" ("idHoiDongGiangVien") DEFERRABLE INITIALLY DEFERRED,
    "diemCham" DECIMAL,
    "nhanXet" VARCHAR,
    "trangThai" erd."TrangThaiPhieu" NOT NULL,
    "ngayCham" TIMESTAMP WITHOUT TIME ZONE,
    UNIQUE ("idDeTai", "idHoiDongGiangVien")
);

CREATE TABLE erd."TINNHAN" (
    "idTinNhan" VARCHAR PRIMARY KEY,
    "idDeTai" VARCHAR NOT NULL REFERENCES erd."DETAI" ("idDeTai") DEFERRABLE INITIALLY DEFERRED,
    "idNguoiGui" VARCHAR NOT NULL REFERENCES erd."NGUOIDUNG" ("idNguoiDung") DEFERRABLE INITIALLY DEFERRED,
    "noiDung" VARCHAR NOT NULL,
    "daDoc" BOOLEAN NOT NULL,
    "ngayGui" TIMESTAMP WITHOUT TIME ZONE NOT NULL
);

CREATE TABLE erd."THONGBAO" (
    "idThongBao" VARCHAR PRIMARY KEY,
    "idNguoiGui" VARCHAR NOT NULL REFERENCES erd."NGUOIDUNG" ("idNguoiDung") DEFERRABLE INITIALLY DEFERRED,
    "idDotDoAn" VARCHAR REFERENCES erd."DOTDOAN" ("idDotDoAn") DEFERRABLE INITIALLY DEFERRED,
    "tieuDe" VARCHAR NOT NULL,
    "noiDung" VARCHAR NOT NULL,
    "ngayTao" TIMESTAMP WITHOUT TIME ZONE NOT NULL
);

CREATE TABLE erd."TEPTHONGBAO" (
    "idTepThongBao" VARCHAR PRIMARY KEY,
    "idThongBao" VARCHAR NOT NULL REFERENCES erd."THONGBAO" ("idThongBao") DEFERRABLE INITIALLY DEFERRED,
    "tenTep" VARCHAR NOT NULL,
    "urlTep" VARCHAR NOT NULL
);

CREATE TABLE erd."NGUOINHANTHONGBAO" (
    "idNguoiNhanThongBao" VARCHAR PRIMARY KEY,
    "idThongBao" VARCHAR NOT NULL REFERENCES erd."THONGBAO" ("idThongBao") DEFERRABLE INITIALLY DEFERRED,
    "idNguoiNhan" VARCHAR NOT NULL REFERENCES erd."NGUOIDUNG" ("idNguoiDung") DEFERRABLE INITIALLY DEFERRED,
    "daDoc" BOOLEAN NOT NULL,
    "ngayDoc" TIMESTAMP WITHOUT TIME ZONE,
    UNIQUE ("idThongBao", "idNguoiNhan")
);

-- Bản độc lập áp dụng NOT NULL cho các cột không có ký hiệu N trong ERD.

CREATE TABLE erd."GIANGVIENDOTDOAN" (
    "idGiangVienDotDoAn" VARCHAR PRIMARY KEY,
    "idGiangVien" VARCHAR NOT NULL REFERENCES erd."GIANGVIEN" DEFERRABLE INITIALLY DEFERRED,
    "idDotDoAn" VARCHAR NOT NULL REFERENCES erd."DOTDOAN" DEFERRABLE INITIALLY DEFERRED,
    "hanMuc" INTEGER NOT NULL CHECK ("hanMuc" > 0),
    UNIQUE ("idDotDoAn","idGiangVien")
);
ALTER TABLE erd."SINHVIEN" ADD "ngaySinh" DATE;
ALTER TABLE erd."DOTDOAN" ADD "hanDangKy" TIMESTAMP;
ALTER TABLE erd."DOTBAOCAO" ADD "canMem" BOOLEAN, ADD "canCung" BOOLEAN, ADD "batBuoc" BOOLEAN,
    ADD "nopMuon" BOOLEAN, ADD "nguoiDuyet" VARCHAR, ADD "ngayMo" TIMESTAMP, ADD "ngayDong" TIMESTAMP, ADD "hanNopLuc" TIMESTAMP;
ALTER TABLE erd."BAOCAO" ADD "nhanLuc" TIMESTAMP, ADD "ghiChuNhan" VARCHAR,
    ADD "idNguoiNhan" VARCHAR REFERENCES erd."NGUOIDUNG" DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE erd."HOIDONG" ADD "ketThuc" TIMESTAMP, ADD "chuTichDaChot" BOOLEAN;
ALTER TABLE erd."DETAI" ADD "duyetQuyen" BOOLEAN, ADD "bienBan" TEXT, ADD "gioBaoVe" TIMESTAMP, ADD "duyetLuuChieu" BOOLEAN;
