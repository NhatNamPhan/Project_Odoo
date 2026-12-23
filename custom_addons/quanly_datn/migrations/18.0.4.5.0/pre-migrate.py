def migrate(cr, version):
    cr.execute("""
        SELECT 1 FROM pg_enum e JOIN pg_type t ON t.oid=e.enumtypid
        JOIN pg_namespace n ON t.typnamespace=n.oid
        WHERE n.nspname='erd' AND t.typname='TrangThaiDeXuat' AND e.enumlabel='Chờ Admin duyệt'
    """)
    if cr.fetchone():
        cr.execute("""ALTER TYPE erd."TrangThaiDeXuat"
                      RENAME VALUE 'Chờ Admin duyệt' TO 'Chờ Trưởng bộ môn duyệt'""")
