def migrate(cr, version):
    # Mark historical results before the ORM builds the new dependencies.
    cr.execute("""
        ALTER TABLE detai ADD COLUMN IF NOT EXISTS diem_lich_su boolean DEFAULT false;
        UPDATE detai SET diem_lich_su = true WHERE da_khoa_diem;
        SET CONSTRAINTS ALL IMMEDIATE;
        SET CONSTRAINTS ALL DEFERRED;
    """)
