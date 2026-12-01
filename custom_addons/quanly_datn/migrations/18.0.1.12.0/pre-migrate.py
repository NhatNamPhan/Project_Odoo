"""Align existing records before required foreign keys and email uniqueness."""
import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    # Contact information used to be kept only in the DATN profile for old users.
    # Keep the profile's existing information; do not change logins or passwords.
    for table in ('quanly_sinhvien', 'quanly_giangvien'):
        cr.execute(f'SELECT id FROM {table} WHERE user_id IS NULL')
        if cr.fetchall():
            raise RuntimeError(f'ERD migration: link accounts to all records in {table} before upgrading.')
        cr.execute(f'''
            UPDATE res_partner p SET name=s.ho_ten, email=s.email,
                phone=COALESCE(s.sdt, p.phone)
            FROM {table} s JOIN res_users u ON u.id=s.user_id
            WHERE p.id=u.partner_id
        ''')

    cr.execute('''
        SELECT LOWER(TRIM(p.email)), ARRAY_AGG(u.id)
        FROM res_users u JOIN res_partner p ON p.id=u.partner_id
        WHERE u.id<>1 AND EXISTS (
            SELECT 1 FROM res_groups_users_rel ug JOIN ir_model_data d
                ON d.res_id=ug.gid AND d.model='res.groups'
            WHERE ug.uid=u.id AND d.module='quanly_datn'
                AND d.name IN ('group_datn_sinh_vien','group_datn_giang_vien','group_datn_ban_chu_nhiem')
        ) GROUP BY LOWER(TRIM(p.email))
        HAVING COUNT(*)>1 OR COALESCE(LOWER(TRIM(p.email)), '')=''
    ''')
    if cr.fetchall():
        raise RuntimeError('ERD migration: DATN accounts need distinct, non-empty emails before upgrading.')

    cr.execute('''
        SELECT t.id, t.ten_de_tai, t.mo_ta, t.dot_do_an_id,
               s.chuyen_nganh_id, t.giang_vien_huong_dan_id, t.sinh_vien_id
        FROM quanly_detai t JOIN quanly_sinhvien s ON s.id=t.sinh_vien_id
        WHERE t.ngan_hang_de_tai_id IS NULL ORDER BY t.id
    ''')
    missing = cr.fetchall()
    for topic_id, title, description, batch_id, major_id, lecturer_id, student_id in missing:
        cr.execute('''
            SELECT b.id FROM quanly_nganhangdetai b
            WHERE b.ten_de_tai=%s AND b.dot_do_an_id=%s AND b.chuyen_nganh_id=%s
                AND b.trang_thai IN ('da_duyet','da_chon')
                AND (b.loai_de_tai='khoa_de_xuat'
                    OR (b.loai_de_tai='gv_de_xuat' AND b.giang_vien_de_xuat_id=%s)
                    OR (b.loai_de_tai='sv_de_xuat' AND b.sinh_vien_de_xuat_id=%s))
                AND NOT EXISTS (SELECT 1 FROM quanly_detai t WHERE t.ngan_hang_de_tai_id=b.id)
            ORDER BY b.id LIMIT 2
        ''', [title, batch_id, major_id, lecturer_id, student_id])
        candidates = cr.fetchall()
        if len(candidates) == 1:
            source_id = candidates[0][0]
            cr.execute("UPDATE quanly_nganhangdetai SET trang_thai='da_chon' WHERE id=%s", [source_id])
        else:
            note = ('[Chuyển đổi ERD v11] Bản ghi nguồn được bổ sung từ đề tài chính thức đã có. '
                    'Dữ liệu cũ không lưu người đề xuất; đây không phải một đề xuất mới.\n\n')
            cr.execute('''
                INSERT INTO quanly_nganhangdetai
                    (dot_do_an_id,chuyen_nganh_id,loai_de_tai,ten_de_tai,mo_ta,trang_thai,
                     create_uid,write_uid,create_date,write_date)
                VALUES (%s,%s,'khoa_de_xuat',%s,%s,'da_chon',1,1,NOW(),NOW()) RETURNING id
            ''', [batch_id, major_id, title, note + (description or '')])
            source_id = cr.fetchone()[0]
        # Only establish the missing source. Academic results and ownership stay intact.
        cr.execute('UPDATE quanly_detai SET ngan_hang_de_tai_id=%s WHERE id=%s', [source_id, topic_id])
    _logger.info('ERD v11: restored source references for %s existing theses', len(missing))
