"""Translate ERD values in place, keeping row IDs, grants and Odoo keys."""
from psycopg2 import sql

from odoo.addons.quanly_datn.erd import ENUM_LABELS, PROJECTIONS, _install_projection


# Only databases upgraded from the separate review workflow have these members.
HISTORICAL_LABELS = {
    ('TrangThaiDeTai', 'cho_phan_bien'): 'Chờ phản biện',
    ('VaiTroHoiDong', 'phan_bien'): 'Phản biện',
}


def migrate(cr, version):
    # PostgreSQL renames the associated index along with each PK or UNIQUE.
    cr.execute("""
        SELECT t.relname, c.conname, c.contype
        FROM pg_constraint c JOIN pg_class t ON t.oid = c.conrelid
        WHERE c.connamespace = 'erd'::regnamespace AND strpos(c.conname, '_') > 0
          AND c.contype IN ('p', 'u', 'f', 'c')
    """)
    prefixes = {'p': 'pk', 'u': 'uq', 'f': 'fk', 'c': 'ck'}
    for table, old, kind in cr.fetchall():
        name = prefixes[kind] + old.rsplit('_', 1)[0].replace('_', '')
        cr.execute(sql.SQL('ALTER TABLE erd.{} RENAME CONSTRAINT {} TO {}').format(
            sql.Identifier(table), sql.Identifier(old), sql.Identifier(name)))

    cr.execute("SELECT to_regprocedure('erd.syncres_users()')")
    if cr.fetchone()[0]:
        cr.execute("ALTER FUNCTION erd.syncres_users() RENAME TO syncnguoidung")

    # RENAME VALUE preserves the OIDs of enum members already used by rows.
    cr.execute("""
        SELECT t.typname, e.enumlabel
        FROM pg_type t JOIN pg_enum e ON e.enumtypid = t.oid
        WHERE t.typnamespace = 'erd'::regnamespace
    """)
    for name, key in cr.fetchall():
        label = ENUM_LABELS.get(name, {}).get(key) or HISTORICAL_LABELS.get((name, key))
        if label:
            cr.execute(sql.SQL('ALTER TYPE erd.{} RENAME VALUE {} TO {}').format(
                sql.Identifier(name), sql.Literal(key), sql.Literal(label)))

    # Keep both sets of role IDs valid until the user projection has been rebuilt.
    cr.execute("""
        INSERT INTO erd."VAITRO" ("idVaiTro", "tenVaiTro")
        VALUES ('giangVien', 'Giảng viên'), ('sinhVien', 'Sinh viên')
        ON CONFLICT ("idVaiTro") DO UPDATE SET "tenVaiTro" = EXCLUDED."tenVaiTro";
    """)
    _install_projection(cr, 'NGUOIDUNG', PROJECTIONS['NGUOIDUNG'])
    cr.execute("""
        DELETE FROM erd."NGUOIDUNG" WHERE "idVaiTro" = 'he_thong';
        DELETE FROM erd."VAITRO" WHERE "idVaiTro" IN ('bcn', 'he_thong', 'giang_vien', 'sinh_vien');
    """)
    # Rebuild the remaining projections after converting keys in 18.0.4.4.0.
