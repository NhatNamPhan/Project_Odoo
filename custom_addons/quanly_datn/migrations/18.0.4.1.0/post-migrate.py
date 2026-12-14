"""Keep only DATN accounts in the ERD without changing Odoo users or groups."""
from odoo.addons.quanly_datn.erd import ACTIVITY_USERS, PROJECTIONS, _install_projection


def migrate(cr, version):
    cr.execute("""
        INSERT INTO erd."VAITRO" ("idVaiTro", "tenVaiTro")
        VALUES ('admin', 'Quản trị viên')
        ON CONFLICT ("idVaiTro") DO UPDATE SET "tenVaiTro" = EXCLUDED."tenVaiTro";
        ALTER TABLE erd."TINNHAN" ALTER COLUMN "idNguoiGui" DROP NOT NULL;
        ALTER TABLE erd."THONGBAO" ALTER COLUMN "idNguoiGui" DROP NOT NULL;
        ALTER TABLE erd."NGUOINHANTHONGBAO" ALTER COLUMN "idNguoiNhan" DROP NOT NULL;
    """)
    _install_projection(cr, 'NGUOIDUNG', PROJECTIONS['NGUOIDUNG'])
    # The account backfill has already converted existing administrators in place.
    # Foreign keys are deferred until historical events have been refreshed below.
    cr.execute("""
        DELETE FROM erd."NGUOIDUNG" WHERE "idVaiTro" = 'he_thong';
        DELETE FROM erd."VAITRO" WHERE "idVaiTro" IN ('bcn', 'he_thong');
    """)
    for table in ACTIVITY_USERS:
        _install_projection(cr, table, PROJECTIONS[table])
