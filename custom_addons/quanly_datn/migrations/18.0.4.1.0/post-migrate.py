"""Keep only DATN accounts in the ERD without changing Odoo users or groups."""


def migrate(cr, version):
    cr.execute("""
        INSERT INTO erd."VAITRO" ("idVaiTro", "tenVaiTro")
        VALUES ('admin', 'Quản trị viên')
        ON CONFLICT ("idVaiTro") DO UPDATE SET "tenVaiTro" = EXCLUDED."tenVaiTro";
        ALTER TABLE erd."TINNHAN" ALTER COLUMN "idNguoiGui" DROP NOT NULL;
        ALTER TABLE erd."THONGBAO" ALTER COLUMN "idNguoiGui" DROP NOT NULL;
        ALTER TABLE erd."NGUOINHANTHONGBAO" ALTER COLUMN "idNguoiNhan" DROP NOT NULL;
    """)
    # 18.0.4.2.0 refreshes users and their history together after renaming enums.
