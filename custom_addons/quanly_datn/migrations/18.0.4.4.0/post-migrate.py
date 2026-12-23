"""Replace surrogate keys in place. Keep table OIDs, grants and business rows."""
from psycopg2 import sql

from odoo.addons.quanly_datn.erd import PRIMARY_KEYS, PROJECTIONS, _install_projection


# Convert direct references first, then references to the resulting pairs.
# For each old key list the child tables, including aliases for role-specific FKs.
REFERENCES = {
    'CHUYENNGANH': ('idChuyenNganh', ['GIANGVIEN', 'LOPSINHHOAT', 'NGANHANGDETAI', 'HOIDONG']),
    'LOPSINHHOAT': ('idLopSinhHoat', ['SINHVIEN']),
    'SINHVIEN': ('idSinhVien', ['DANGKY', 'NGANHANGDETAI']),
    'GIANGVIEN': ('idGiangVien', ['GIANGVIENDOTDOAN', 'NGANHANGDETAI', 'DETAI', 'HOIDONGGIANGVIEN']),
    'DOTDOAN': ('idDotDoAn', ['DOTBAOCAO', 'DANGKY', 'GIANGVIENDOTDOAN', 'NGANHANGDETAI',
                              'HOIDONG', 'THONGBAO']),
    'HOIDONG': ('idHoiDong', ['DETAI', 'HOIDONGGIANGVIEN']),
    'DETAI': ('idDeTai', ['BAOCAO', 'HINHANHDETAI', 'PHIEUCHAMDIEM', 'TINNHAN']),
    'DANGKY': ('idDangKy', ['DETAI']),
    'HOIDONGGIANGVIEN': ('idHoiDongGiangVien', ['PHIEUCHAMDIEM']),
    'GIANGVIENDOTDOAN': ('idGiangVienDotDoAn', []),
    'BAOCAO': ('idBaoCao', []),
    'PHIEUCHAMDIEM': ('idPhieuChamDiem', []),
}
SUFFIXES = {
    ('NGANHANGDETAI', 'GIANGVIEN'): 'DeXuat',
    ('NGANHANGDETAI', 'SINHVIEN'): 'DeXuat',
    ('DETAI', 'GIANGVIEN'): 'HuongDan',
}
CASCADE = {
    ('GIANGVIENDOTDOAN', 'DOTDOAN'), ('DANGKY', 'DOTDOAN'), ('DANGKY', 'SINHVIEN'),
    ('HOIDONGGIANGVIEN', 'HOIDONG'), ('BAOCAO', 'DETAI'), ('PHIEUCHAMDIEM', 'DETAI'),
    ('PHIEUCHAMDIEM', 'HOIDONGGIANGVIEN'),
}


def _columns(keys):
    return ', '.join(f'"{key}"' for key in keys)


def _convert(cr, parent, old, child):
    suffix = SUFFIXES.get((child, parent), '')
    keys = PRIMARY_KEYS[parent]
    local = [key + suffix for key in keys]
    old_local = old + suffix
    # A null reference stays null. Use a fresh column to avoid collisions
    # between an old numeric ID and an unrelated code of the same value.
    cr.execute("""
        SELECT attnotnull FROM pg_attribute
        WHERE attrelid = %s::regclass AND attname = %s AND NOT attisdropped
    """, (f'erd."{child}"', old_local))
    required, = cr.fetchone()
    for name in local:
        cr.execute(f'ALTER TABLE erd."{child}" ADD COLUMN "{name}" varchar')
    assignments = ', '.join(f'"{name}" = p."{key}"' for name, key in zip(local, keys))
    cr.execute(f'''UPDATE erd."{child}" c SET {assignments}
                   FROM erd."{parent}" p WHERE c."{old_local}" = p."{old}"''')
    cr.execute(f'ALTER TABLE erd."{child}" DROP COLUMN "{old_local}"')
    if required:
        for name in local:
            cr.execute(f'ALTER TABLE erd."{child}" ALTER COLUMN "{name}" SET NOT NULL')
    fk = parent if len(local) > 1 else local[0]
    cascade = ' ON DELETE CASCADE' if (child, parent) in CASCADE else ''
    return f'''ALTER TABLE erd."{child}" ADD CONSTRAINT "fk{child}{fk}"
               FOREIGN KEY ({_columns(local)}) REFERENCES erd."{parent}" ({_columns(keys)})
               ON UPDATE CASCADE{cascade} DEFERRABLE INITIALLY DEFERRED'''


def _migrate_keys(cr):
    cr.execute('SET CONSTRAINTS ALL IMMEDIATE')
    foreign_keys = []
    for parent, (old, children) in REFERENCES.items():
        for child in children:
            foreign_keys.append(_convert(cr, parent, old, child))
        keys = PRIMARY_KEYS[parent]
        # Older installs used different constraint names for the same code.
        if len(keys) == 1:
            cr.execute("""
                SELECT c.conname FROM pg_constraint c JOIN pg_attribute a
                  ON a.attrelid = c.conrelid AND c.conkey = ARRAY[a.attnum]
                WHERE c.contype = 'u' AND c.conrelid = %s::regclass AND a.attname = %s
            """, (f'erd."{parent}"', keys[0]))
            for name, in cr.fetchall():
                cr.execute(sql.SQL('ALTER TABLE erd.{} DROP CONSTRAINT {}').format(
                    sql.Identifier(parent), sql.Identifier(name)))
        cr.execute(f'''ALTER TABLE erd."{parent}" DROP COLUMN "{old}",
                       ADD CONSTRAINT "pk{parent}" PRIMARY KEY ({_columns(keys)})''')
    cr.execute('''ALTER TABLE erd."DOTBAOCAO" ADD CONSTRAINT "uqDOTBAOCAOmaDotthuTu"
                      UNIQUE ("maDot", "thuTu");
                  ALTER TABLE erd."DETAI" ADD CONSTRAINT "uqDETAImaDotmaSV"
                      UNIQUE ("maDot", "maSV");
                  COMMENT ON COLUMN erd."SINHVIEN"."maLop"
                      IS 'Có thể để trống khi danh sách học phần chưa có lớp.';''')
    for statement in foreign_keys:
        cr.execute(statement)
    cr.execute('SET CONSTRAINTS ALL DEFERRED')


def migrate(cr, version):
    cr.execute("""SELECT 1 FROM information_schema.columns WHERE table_schema = 'erd'
                  AND table_name = 'SINHVIEN' AND column_name = 'idSinhVien'""")
    if cr.fetchone():
        _migrate_keys(cr)
    for table, fields in PROJECTIONS.items():
        if table != 'NAMHOC':  # Created in 18.0.4.5.0.
            _install_projection(cr, table, fields)
