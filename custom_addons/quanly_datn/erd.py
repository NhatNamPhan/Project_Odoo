"""Project the Odoo records into the physical tables for the v4 workflow.

Installation and backfill run in the module transaction. PostgreSQL then
maintains individual records, including SQL cascades and savepoint rollback.
"""
from pathlib import Path


# Explicit target column names keep changes in SQL column order harmless.
# The SQL fragments are constants, never values supplied by a client.
PROJECTIONS = {
    'NGUOIDUNG': {
        'idNguoiDung': 's.id::varchar',
        'idVaiTro': "CASE WHEN s.datn_role = 'bcn' THEN 'admin' ELSE s.datn_role END",
        'hoTen': "coalesce(contact.name, s.login)",
        'email': "nullif(trim(contact.email), '')",
        'matKhau': 'NULL', 'sdt': 'contact.phone',
        'trangThai': """(CASE WHEN s.active THEN 'hoat_dong' ELSE 'tam_khoa' END)::erd."TrangThaiNguoiDung" """,
        'ngayTao': 's.create_date',
    },
    'CHUYENNGANH': {
        'idChuyenNganh': 's.id::varchar',
        'maChuyenNganh': 's.ma_chuyen_nganh',
        'tenChuyenNganh': 's.ten_chuyen_nganh',
    },
    'GIANGVIEN': {
        'idGiangVien': 's.id::varchar',
        'idNguoiDung': 's.user_id::varchar',
        'idChuyenNganh': 's.chuyen_nganh_id::varchar',
        'maGV': 's.ma_gv',
        'hocHamHocVi': 's.hoc_ham_hoc_vi',
        'hanMucHuongDan': 's.han_muc_huong_dan',
    },
    'LOPSINHHOAT': {
        'idLopSinhHoat': 's.id::varchar',
        'idChuyenNganh': 's.chuyen_nganh_id::varchar',
        'maLop': 's.ma_lop',
        'tenLop': 's.ten_lop',
        'nienKhoa': 's.nien_khoa',
    },
    'SINHVIEN': {
        'idSinhVien': 's.id::varchar',
        'idNguoiDung': 's.user_id::varchar',
        'idLopSinhHoat': 's.lop_sinh_hoat_id::varchar',
        'maSV': 's.ma_sv', 'ngaySinh':'s.ngay_sinh',
    },
    'DOTDOAN': {
        'idDotDoAn': 's.id::varchar',
        'hanDangKy':'s.han_dang_ky',
        'maDot': 's.ma_dot',
        'tenDot': 's.ten_dot',
        'nienKhoa': 's.nien_khoa',
        'hocKy': 's.hoc_ky',
        'maHocPhan': 's.ma_hoc_phan',
        'tenHocPhan': 's.ten_hoc_phan',
        'ngayBatDau': 's.ngay_bat_dau',
        'ngayBatDauBaoVe': 's.ngay_bat_dau_bao_ve',
        'ngayKetThucBaoVe': 's.ngay_ket_thuc_bao_ve',
        'trangThai': 's.trang_thai::erd."TrangThaiDotDoAn"',
    },
    'GIANGVIENDOTDOAN': {
        'idGiangVienDotDoAn':'s.id::varchar', 'idGiangVien':'s.giang_vien_id::varchar',
        'idDotDoAn':'s.dot_do_an_id::varchar', 'hanMuc':'s.han_muc',
    },
    'DOTBAOCAO': {
        'idDotBaoCao':'s.id::varchar',
        'canMem':'s.can_mem', 'canCung':'s.can_cung', 'batBuoc':'s.bat_buoc',
        'nopMuon':'s.nop_muon', 'nguoiDuyet':'s.nguoi_duyet', 'ngayMo':'s.ngay_mo',
        'ngayDong':'s.ngay_dong', 'hanNopLuc':'s.han_nop_luc',
        'idDotDoAn': 's.dot_do_an_id::varchar',
        'tenDotBaoCao': 's.ten_dot_bao_cao',
        'noiDungYeuCau': 's.noi_dung_yeu_cau',
        'thuTu': 's.thu_tu',
        'hanNop': 's.han_nop',
        'laBanCuoi': 'coalesce(s.la_ban_cuoi, false)',
    },
    'DANGKY': {
        'idDangKy': 's.id::varchar',
        'idSinhVien': 's.sinh_vien_id::varchar',
        'idDotDoAn': 's.dot_do_an_id::varchar',
        'trangThai': 's.trang_thai::erd."TrangThaiDangKy"',
        'ngayDangKy': 's.ngay_dang_ky',
    },
    'NGANHANGDETAI': {
        'idNganHangDeTai': 's.id::varchar',
        'idDotDoAn': 's.dot_do_an_id::varchar',
        'idChuyenNganh': 's.chuyen_nganh_id::varchar',
        'loaiDeTai': 's.loai_de_tai::erd."LoaiDeTai"',
        'idGiangVienDeXuat': 's.giang_vien_de_xuat_id::varchar',
        'idSinhVienDeXuat': 's.sinh_vien_de_xuat_id::varchar',
        'tenDeTai': 's.ten_de_tai',
        'moTa': 's.mo_ta',
        'trangThai': 's.trang_thai::erd."TrangThaiDeXuat"',
    },
    'HOIDONG': {
        'idHoiDong': 's.id::varchar',
        'idDotDoAn': 's.dot_do_an_id::varchar',
        'idChuyenNganh': 's.chuyen_nganh_id::varchar',
        'ketThuc':'s.ket_thuc', 'chuTichDaChot':'s.chair_ready',
        'maHoiDong': 's.ma_hoi_dong',
        'tenHoiDong': 's.ten_hoi_dong',
        'thoiGianBaoVe': 's.thoi_gian_bao_ve',
        'diaDiem': 's.dia_diem',
        'trangThai': 's.trang_thai::erd."TrangThaiHoiDong"',
    },
    'DETAI': {
        'idDeTai': 's.id::varchar',
        'idDangKy': 's.dang_ky_id::varchar',
        'idNganHangDeTai': 's.ngan_hang_de_tai_id::varchar',
        'idGiangVienHuongDan': 's.giang_vien_huong_dan_id::varchar',
        'idHoiDong': 's.hoi_dong_id::varchar',
        'maDeTai': 's.ma_de_tai',
        'tenDeTai': 's.ten_de_tai',
        'moTa': 's.mo_ta',
        'linkGithub': 's.link_github',
        'linkDemo': 's.link_demo',
        'trangThai': 's.trang_thai::erd."TrangThaiDeTai"',
        'gvhdDaDuyet': 'coalesce(s.gvhd_da_duyet, false)',
        'nhanXetTongKet': 's.nhan_xet_tong_ket',
        'diemGVHD': 'CASE WHEN s.diem_gvhd_da_nhap THEN s.diem_gvhd END',
        'diemQuyen':'CASE WHEN s.quyen_da_nhap THEN s.diem_quyen END',
        'diemHoiDongTB':'CASE WHEN s.da_khoa_diem THEN s.diem_hoi_dong_tb END',
        'duyetQuyen':'s.quyen_da_duyet', 'bienBan':'s.bien_ban',
        'gioBaoVe':'s.defense_slot', 'duyetLuuChieu':'s.archive_ok',
        'diemTongKet': 'CASE WHEN s.da_khoa_diem THEN s.diem_tong_ket END',
        'xepLoai': 'CASE WHEN s.da_khoa_diem THEN s.xep_loai END',
        'daKhoaDiem': 'coalesce(s.da_khoa_diem, false)',
    },
    'BAOCAO': {
        'idBaoCao': 's.id::varchar',
        'idDeTai': 's.de_tai_id::varchar',
        'idDotBaoCao': 's.dot_bao_cao_id::varchar',
        'nhanLuc':'s.nhan_luc', 'idNguoiNhan':'s.nguoi_nhan_id::varchar', 'ghiChuNhan':'s.ghi_chu_nhan',
        'phienBan': 's.phien_ban',
        'tenTep': 's.ten_tep',
        'urlTep': 's.url_tep',
        'ngayNop': 's.ngay_nop',
        'nopTre': 'coalesce(s.nop_tre, false)',
        'phanHoiGVHD': 's.phan_hoi_gvhd',
        'trangThai': 's.trang_thai::erd."TrangThaiBaoCao"',
    },
    'HINHANHDETAI': {
        'idHinhAnh': 's.id::varchar',
        'idDeTai': 's.de_tai_id::varchar',
        'tenHinh': 's.ten_hinh',
        'url': 's.url',
        'moTa': 's.mo_ta',
    },
    'HOIDONGGIANGVIEN': {
        'idHoiDongGiangVien': 's.id::varchar',
        'idHoiDong': 's.hoi_dong_id::varchar',
        'idGiangVien': 's.giang_vien_id::varchar',
        'vaiTro': 's.vai_tro::erd."VaiTroHoiDong"',
    },
    'PHIEUCHAMDIEM': {
        'idPhieuChamDiem': 's.id::varchar',
        'idDeTai': 's.de_tai_id::varchar',
        'idHoiDongGiangVien': 's.hoi_dong_giang_vien_id::varchar',
        'diemCham':"CASE WHEN s.trang_thai='da_cham' THEN s.diem_cham END",
        'nhanXet': 's.nhan_xet',
        'trangThai': 's.trang_thai::erd."TrangThaiPhieu"',
        'ngayCham': 's.ngay_cham',
    },
    'TINNHAN': {
        'idTinNhan': 's.id::varchar',
        'idDeTai': 's.de_tai_id::varchar',
        'idNguoiGui': 's.nguoi_gui_id::varchar',
        'noiDung': 's.noi_dung',
        'daDoc': 'coalesce(s.da_doc, false)',
        'ngayGui': 's.ngay_gui',
    },
    'THONGBAO': {
        'idThongBao': 's.id::varchar',
        'idNguoiGui': 's.nguoi_gui_id::varchar',
        'idDotDoAn': 's.dot_do_an_id::varchar',
        'tieuDe': 's.tieu_de',
        'noiDung': 's.noi_dung',
        'ngayTao': 's.ngay_tao',
    },
    'TEPTHONGBAO': {
        'idTepThongBao': 's.id::varchar',
        'idThongBao': 's.thong_bao_id::varchar',
        'tenTep': 's.ten_tep',
        'urlTep': 's.url_tep',
    },
    'NGUOINHANTHONGBAO': {
        'idNguoiNhanThongBao': 's.id::varchar',
        'idThongBao': 's.thong_bao_id::varchar',
        'idNguoiNhan': 's.nguoi_nhan_id::varchar',
        'daDoc': 'coalesce(s.da_doc, false)',
        'ngayDoc': 's.ngay_doc',
    },
}


# Profiles require a project role. Historical events can outlive that role.
ACTIVITY_USERS = {
    'TINNHAN': 'idNguoiGui',
    'THONGBAO': 'idNguoiGui',
    'NGUOINHANTHONGBAO': 'idNguoiNhan',
    'BAOCAO': 'idNguoiNhan',
}


def _user_membership_sql():
    """Detach or restore actor IDs without changing the original events in public."""
    detach, restore = [], []
    for table, column in ACTIVITY_USERS.items():
        mapping = PROJECTIONS[table]
        pk = next(iter(mapping))
        detach.append(f'''
            UPDATE erd."{table}" SET "{column}" = NULL WHERE "{column}" = NEW.id::varchar;
        ''')
        restore.append(f'''
            UPDATE erd."{table}" e SET "{column}" = NEW.id::varchar
            FROM public.{table.lower()} s
            WHERE e."{pk}" = s.id::varchar AND {mapping[column]} = NEW.id::varchar
              AND e."{column}" IS NULL;
        ''')
    # FOUND refers to the filtered INSERT ... ON CONFLICT directly above.
    return f'''
        IF NOT FOUND THEN
            IF TG_OP = 'UPDATE' AND OLD.datn_role IS NOT NULL THEN
                {''.join(detach)}
            END IF;
            DELETE FROM erd."NGUOIDUNG" WHERE "idNguoiDung" = NEW.id::varchar;
        ELSIF TG_OP = 'UPDATE' AND OLD.datn_role IS NULL THEN
            {''.join(restore)}
        END IF;
    '''


def _install_projection(cr, table, fields):
    account = table == 'NGUOIDUNG'
    source = 'res_users' if account else table.lower()
    join = ''
    if account:
        # Used by backfill, user writes and partner edits. Archived business
        # accounts still belong here and are displayed as tam_khoa.
        join = """
            JOIN public.res_partner contact ON contact.id = s.partner_id
                AND s.datn_role IN ('bcn', 'giang_vien', 'sinh_vien')
                AND NOT EXISTS (
                    SELECT 1 FROM public.ir_model_data x
                    WHERE x.module = 'base' AND x.model = 'res.users' AND x.res_id = s.id
                      AND x.name IN ('user_root', 'default_user', 'public_user', 'template_portal_user_id')
                )
        """
    elif table in ACTIVITY_USERS:
        column = ACTIVITY_USERS[table]
        join = f'LEFT JOIN erd."NGUOIDUNG" actor ON actor."idNguoiDung" = {fields[column]}'
        fields = {**fields, column: 'actor."idNguoiDung"'}
    pk, *columns = [f'"{key}"' for key in fields]
    updates = ', '.join(f'{key} = EXCLUDED.{key}' for key in columns)
    insert = f"""
        INSERT INTO erd."{table}" ({pk}, {', '.join(columns)})
        SELECT {', '.join(fields.values())} FROM public.{source} s {join}
    """
    conflict = f'ON CONFLICT ({pk}) DO UPDATE SET {updates}'
    # One backfill and one row trigger use the same explicit projection.
    events = 'INSERT OR DELETE OR UPDATE'
    if account:
        events += ' OF partner_id, active, datn_role, login'
    cr.execute(f"""
        CREATE OR REPLACE FUNCTION erd.sync{source}() RETURNS trigger
        LANGUAGE plpgsql SET search_path = pg_catalog AS $body$
        BEGIN
            IF TG_OP = 'DELETE' THEN
                DELETE FROM erd."{table}" WHERE {pk} = OLD.id::varchar;
                RETURN OLD;
            END IF;
            {insert} WHERE s.id = NEW.id {conflict};
            {_user_membership_sql() if account else ''}
            RETURN NEW;
        END
        $body$;
        CREATE OR REPLACE TRIGGER datnerd AFTER {events} ON public.{source}
            FOR EACH ROW EXECUTE FUNCTION erd.sync{source}();
    """)
    if account:
        cr.execute(f"""
            CREATE OR REPLACE FUNCTION erd.synccontact() RETURNS trigger
            LANGUAGE plpgsql SET search_path = pg_catalog AS $body$
            BEGIN
                {insert} WHERE s.partner_id = NEW.id {conflict};
                RETURN NEW;
            END
            $body$;
            CREATE OR REPLACE TRIGGER datnerd AFTER UPDATE OF name, email, phone ON public.res_partner
                FOR EACH ROW EXECUTE FUNCTION erd.synccontact();
        """)
    cr.execute(insert + " WHERE true " + conflict)


def install_erd(env):
    env.flush_all()
    cr = env.cr
    # CREATE SCHEMA intentionally fails on a collision. Never replace existing data.
    for filename in ('erd.sql', 'odoo.sql'):
        cr.execute(Path(__file__).with_name('sql').joinpath(filename).read_text(encoding='utf-8'))
    for table, fields in PROJECTIONS.items():
        _install_projection(cr, table, fields)


def uninstall_erd(env):
    # Detach the two base triggers before Odoo removes datn_role. Preserve
    # the last snapshot when the module is explicitly uninstalled.
    cr = env.cr
    cr.execute("SELECT obj_description(oid, 'pg_namespace') FROM pg_namespace WHERE nspname='erd'")
    if cr.fetchone() not in [('quanly_datn ERD v11',), ('quanly_datn ERD v4',)]:
        return
    for table in ['res_users', 'res_partner', *(t.lower() for t in PROJECTIONS if t != 'NGUOIDUNG')]:
        cr.execute('SELECT to_regclass(%s)', ('public.' + table,))
        if cr.fetchone()[0]:
            cr.execute(f'DROP TRIGGER IF EXISTS datnerd ON public.{table}')
    cr.execute("SELECT oid FROM pg_namespace WHERE nspname='erd'")
    archive = f'erdarchive{cr.fetchone()[0]}'
    cr.execute(f'ALTER SCHEMA erd RENAME TO {archive}')
