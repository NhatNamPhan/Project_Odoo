"""Use the years of existing batches without guessing their curriculum."""
from odoo.addons.quanly_datn.erd import PROJECTIONS, _install_projection


def migrate(cr, version):
    cr.execute("""
        INSERT INTO public.namhoc (nam_bat_dau, nam_ket_thuc, ten_nam_hoc)
        SELECT DISTINCT left(nien_khoa,4)::integer, right(nien_khoa,4)::integer, nien_khoa
        FROM public.dotdoan ON CONFLICT (nam_bat_dau) DO NOTHING;
        UPDATE public.dotdoan b SET nam_hoc_id=y.id
        FROM public.namhoc y WHERE b.nien_khoa=y.ten_nam_hoc AND b.nam_hoc_id IS NULL;
        SET CONSTRAINTS ALL IMMEDIATE;
        ALTER TABLE public.dotdoan ALTER COLUMN nam_hoc_id SET NOT NULL;
        INSERT INTO erd."VAITRO" ("idVaiTro", "tenVaiTro")
        VALUES ('admin', 'Admin'), ('truongBoMon', 'Trưởng bộ môn'), ('lanhDaoKhoa', 'Lãnh đạo khoa')
        ON CONFLICT ("idVaiTro") DO UPDATE SET "tenVaiTro"=EXCLUDED."tenVaiTro";
        CREATE TABLE IF NOT EXISTS erd."NAMHOC" (
            "nienKhoa" VARCHAR CONSTRAINT "pkNAMHOC" PRIMARY KEY,
            "namBatDau" INTEGER NOT NULL CONSTRAINT "uqNAMHOCnamBatDau" UNIQUE,
            "namKetThuc" INTEGER NOT NULL,
            CONSTRAINT "ckNAMHOC" CHECK ("namKetThuc" = "namBatDau" + 1)
        );
    """)
    _install_projection(cr, 'NAMHOC', PROJECTIONS['NAMHOC'])
    cr.execute("""SELECT 1 FROM pg_constraint WHERE conrelid='erd."DOTDOAN"'::regclass
                  AND conname='fkDOTDOANnienKhoa'""")
    if not cr.fetchone():
        cr.execute('''ALTER TABLE erd."DOTDOAN" ADD CONSTRAINT "fkDOTDOANnienKhoa"
                      FOREIGN KEY ("nienKhoa") REFERENCES erd."NAMHOC" ("nienKhoa")
                      ON UPDATE CASCADE DEFERRABLE INITIALLY DEFERRED''')
    cr.execute('SET CONSTRAINTS ALL DEFERRED')
    _install_projection(cr, 'NGANHANGDETAI', PROJECTIONS['NGANHANGDETAI'])
    _install_projection(cr, 'NGUOIDUNG', PROJECTIONS['NGUOIDUNG'])
