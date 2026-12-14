"""Retire only the six former wizard relations, leaving ERD tables intact."""
from psycopg2 import sql


def migrate(cr, version):
    for table in ('detaiduocchon', 'sinhvienduocchon', 'dongnhapsinhvien',
                  'chondetaihoidong', 'themsinhviendot', 'nhapsinhvien'):
        cr.execute(sql.SQL('DROP TABLE IF EXISTS {}').format(sql.Identifier(table)))
