from odoo.addons.quanly_datn.erd import PROJECTIONS, _install_projection


def migrate(cr, version):
    cr.execute("""
        ALTER TABLE erd."DOTDOAN" DROP COLUMN "maHocPhan", DROP COLUMN "tenHocPhan";
        ALTER TABLE dotdoan DROP COLUMN ma_hoc_phan, DROP COLUMN ten_hoc_phan;
    """)
    for table in ('DOTDOAN', 'DANGKY', 'GIANGVIENDOTDOAN', 'NGANHANGDETAI'):
        _install_projection(cr, table, PROJECTIONS[table])
    cr.execute("""
        UPDATE nganhangdetai SET trang_thai='da_duyet'
        WHERE loai_de_tai='gv_de_xuat' AND trang_thai IN ('cho_duyet','du_thao');
        SET CONSTRAINTS ALL IMMEDIATE;
        ALTER TABLE erd."DANGKY" ALTER COLUMN "maHocPhan" SET NOT NULL;
        SET CONSTRAINTS ALL DEFERRED;
    """)
