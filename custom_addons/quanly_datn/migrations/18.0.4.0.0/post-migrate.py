from odoo.addons.quanly_datn.erd import ACTIVITY_USERS, PROJECTIONS, _install_projection


def migrate(cr, version):
    cr.execute('''SELECT to_regclass('erd."GIANGVIENDOTDOAN"')''')
    if cr.fetchone()[0]:
        return
    # v3.1 has mirrored physical tables. Keep the namespace and all primary keys.
    cr.execute('''
        COMMENT ON SCHEMA erd IS 'quanly_datn ERD v4';
        ALTER TYPE erd."TrangThaiDotDoAn" ADD VALUE IF NOT EXISTS 'luu_chieu';
        ALTER TYPE erd."TrangThaiDeTai" ADD VALUE IF NOT EXISTS 'vang';
        ALTER TABLE erd."DETAI" RENAME COLUMN "diemBaoCaoTB" TO "diemQuyen";
        ALTER TABLE erd."DETAI" RENAME COLUMN "diemDoAnTB" TO "diemHoiDongTB";
        ALTER TABLE erd."PHIEUCHAMDIEM" RENAME COLUMN "diemDoAn" TO "diemCham";
        ALTER TABLE erd."PHIEUCHAMDIEM" DROP COLUMN "diemBaoCao";
        ALTER TABLE erd."DOTDOAN" DROP COLUMN "trongSoGVHD", DROP COLUMN "trongSoBaoCao", DROP COLUMN "trongSoDoAn";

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

        UPDATE hoidong SET ket_thuc=thoi_gian_bao_ve+interval '2 hours' WHERE ket_thuc IS NULL;
        UPDATE hoidonggiangvien SET vai_tro='uy_vien' WHERE vai_tro='phan_bien';
        UPDATE detai SET trang_thai='cho_bao_ve' WHERE trang_thai='cho_phan_bien' AND gvhd_da_duyet;
        INSERT INTO giangviendotdoan (dot_do_an_id,giang_vien_id,han_muc)
        SELECT dot_do_an_id,gvhd_id,greatest(count(*),5) FROM dangky WHERE gvhd_id IS NOT NULL GROUP BY 1,2;
    ''')
    # The next migration installs the user and activity triggers after changing
    # the role keys and allowing historical actors to be absent from the ERD.
    for name, columns in PROJECTIONS.items():
        if name != 'NGUOIDUNG' and name not in ACTIVITY_USERS:
            _install_projection(cr, name, columns)
