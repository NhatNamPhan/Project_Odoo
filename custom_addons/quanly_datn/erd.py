"""Project the Odoo records into the physical tables for the v4 workflow.

Installation and backfill run in the module transaction. PostgreSQL then
maintains individual records, including SQL cascades and savepoint rollback.
"""
from pathlib import Path


# Vietnamese labels are stored in erd. Odoo continues to use its selection keys.
ENUM_LABELS = {
    'TrangThaiNguoiDung': {
        'hoat_dong': 'Hoạt động',
        'tam_khoa': 'Tạm khóa',
    },
    'TrangThaiDotDoAn': {
        'chuan_bi': 'Chuẩn bị mở đợt',
        'dang_dang_ky': 'Đang chọn đề tài',
        'dang_thuc_hien': 'Đang thực hiện đồ án',
        'dang_bao_ve': 'Giai đoạn bảo vệ',
        'luu_chieu': 'Đang lưu chiểu',
        'ket_thuc': 'Đã kết thúc đợt',
    },
    'TrangThaiDangKy': {
        'cho_duyet': 'Chờ đối chiếu danh sách',
        'da_duyet': 'Có trong danh sách',
        'tu_choi': 'Không thuộc danh sách',
    },
    'LoaiDeTai': {
        'gv_de_xuat': 'Giảng viên đề xuất',
        'sv_de_xuat': 'Sinh viên đề xuất',
        'khoa_de_xuat': 'Khoa/Doanh nghiệp đề xuất',
    },
    'TrangThaiDeXuat': {
        'du_thao': 'Cần chỉnh sửa',
        'cho_duyet': 'Chờ Trưởng bộ môn duyệt',
        'da_duyet': 'Còn trống',
        'da_chon': 'Đã có sinh viên nhận',
        'tu_choi': 'Không duyệt',
    },
    'TrangThaiDeTai': {
        'dang_thuc_hien': 'Đang thực hiện',
        'cho_xac_nhan_bao_ve': 'Chờ GVHD xác nhận bảo vệ',
        'vang': 'Vắng bảo vệ',
        'cho_bao_ve': 'Đủ điều kiện chờ bảo vệ',
        'khong_duoc_bao_ve': 'Không được bảo vệ',
        'da_bao_ve': 'Đã bảo vệ xong',
        'da_luu_chieu': 'Đã nộp lưu chiểu',
    },
    'TrangThaiBaoCao': {
        'nhap': 'Bản nháp',
        'dang_cho': 'Đã nộp - Chờ đánh giá',
        'dat': 'Đạt yêu cầu',
        'can_sua': 'Cần sửa và nộp lại',
        'khong_dat': 'Không đạt',
        'da_thu_hoi': 'Đã thu hồi',
    },
    'TrangThaiHoiDong': {
        'du_thao': 'Dự thảo lập hội đồng',
        'da_chot_lich': 'Đã chốt lịch bảo vệ',
        'dang_cham': 'Đang tiến hành chấm thi',
        'hoan_thanh': 'Đã hoàn thành',
    },
    'VaiTroHoiDong': {
        'chu_tich': 'Chủ tịch Hội đồng',
        'thu_ky': 'Thư ký Hội đồng',
        'uy_vien': 'Ủy viên',
    },
    'TrangThaiPhieu': {
        'chua_cham': 'Chưa chấm',
        'da_cham': 'Đã chấm',
    },
}
DEGREES = {
    'cu_nhan': 'Cử nhân / Kỹ sư', 'thac_si': 'Thạc sĩ', 'tien_si': 'Tiến sĩ',
    'pho_giao_su': 'Phó Giáo sư', 'giao_su': 'Giáo sư',
}
RANKS = {
    'chua_du_diem': 'Chưa đủ điểm', 'xuat_sac': 'Xuất sắc', 'gioi': 'Giỏi',
    'kha': 'Khá', 'trung_binh': 'Trung bình', 'khong_dat': 'Không đạt',
}


def _label(column, labels):
    # Only fixed keys and labels above are used to build these SQL fragments.
    cases = ' '.join(f"WHEN '{key}' THEN '{label}'" for key, label in labels.items())
    return f"(CASE {column} {cases} ELSE replace({column}, '_', ' ') END)"


def _enum(column, name):
    return f'{_label(column, ENUM_LABELS[name])}::erd."{name}"'


def _file_url(column):
    # Encode Odoo query parameters reversibly. External URLs are left intact.
    return (f"CASE WHEN starts_with({column}, '/web/content?model=quanly.') "
            f"THEN replace({column}, '_', chr(37) || '5F') ELSE {column} END")


# The mirror uses the public business codes, including any leading zeroes.
# A registration and a council seat have two-part keys. Resolve both parts
# from the actual relation, even before Odoo computes its stored related fields.
def _code(source, table, code, via=None):
    if via:
        parent, link = via
        return (f'(SELECT r.{code} FROM public.{parent} p '
                f'JOIN public.{table} r ON r.id = p.{link} WHERE p.id = s.{source})')
    return f'(SELECT r.{code} FROM public.{table} r WHERE r.id = s.{source})'


PRIMARY_KEYS = {
    'NAMHOC': ('nienKhoa',),
    'NGUOIDUNG': ('idNguoiDung',),
    'CHUYENNGANH': ('maChuyenNganh',),
    'GIANGVIEN': ('maGV',),
    'LOPSINHHOAT': ('maLop',),
    'SINHVIEN': ('maSV',),
    'DOTDOAN': ('maDot',),
    'GIANGVIENDOTDOAN': ('maDot', 'maGV'),
    'DOTBAOCAO': ('idDotBaoCao',),
    'DANGKY': ('maDot', 'maSV'),
    'NGANHANGDETAI': ('idNganHangDeTai',),
    'HOIDONG': ('maHoiDong',),
    'DETAI': ('maDeTai',),
    'BAOCAO': ('maDeTai', 'idDotBaoCao', 'phienBan'),
    'HINHANHDETAI': ('idHinhAnh',),
    'DOANHNGHIEP': ('maDN',),
    'PHIEUPHANBIEN': ('maDeTai',),
    'HOIDONGGIANGVIEN': ('maHoiDong', 'idNguoiDung'),
    'PHIEUCHAMDIEM': ('maDeTai', 'maHoiDong', 'idNguoiDung'),
    'TINNHAN': ('idTinNhan',),
    'THONGBAO': ('idThongBao',),
    'TEPTHONGBAO': ('idTepThongBao',),
    'NGUOINHANTHONGBAO': ('idNguoiNhanThongBao',),
}


# Explicit target column names keep changes in SQL column order harmless.
# The SQL fragments are constants, never values supplied by a client.
PROJECTIONS = {
    'NAMHOC': {
        'nienKhoa': 's.ten_nam_hoc', 'namBatDau': 's.nam_bat_dau', 'namKetThuc': 's.nam_ket_thuc',
    },
    'NGUOIDUNG': {
        'idNguoiDung': 's.id::varchar',
        'idVaiTro': """CASE s.datn_role WHEN 'bcn' THEN 'admin'
            WHEN 'tbm' THEN 'truongBoMon' WHEN 'ldk' THEN 'lanhDaoKhoa'
            WHEN 'giang_vien' THEN 'giangVien' WHEN 'sinh_vien' THEN 'sinhVien' WHEN 'doanh_nghiep' THEN 'doanhNghiep' END""",
        'hoTen': "coalesce(contact.name, s.login)",
        'email': "nullif(trim(contact.email), '')",
        'matKhau': 'NULL', 'sdt': 'contact.phone',
        'trangThai': """(CASE WHEN s.active THEN 'Hoạt động' ELSE 'Tạm khóa' END)::erd."TrangThaiNguoiDung" """,
        'ngayTao': 's.create_date',
    },
    'CHUYENNGANH': {
        'maChuyenNganh': 's.ma_chuyen_nganh',
        'tenChuyenNganh': 's.ten_chuyen_nganh',
    },
    'GIANGVIEN': {
        'maGV': 's.ma_gv',
        'idNguoiDung': 's.user_id::varchar',
        'maChuyenNganh': _code('chuyen_nganh_id', 'chuyennganh', 'ma_chuyen_nganh'),
        'hocHamHocVi': _label('s.hoc_ham_hoc_vi', DEGREES),
        'hanMucHuongDan': 's.han_muc_huong_dan',
    },
    'LOPSINHHOAT': {
        'maLop': 's.ma_lop',
        'maChuyenNganh': _code('chuyen_nganh_id', 'chuyennganh', 'ma_chuyen_nganh'),
        'tenLop': 's.ten_lop',
        'nienKhoa': 's.nien_khoa',
    },
    'SINHVIEN': {
        'maSV': 's.ma_sv',
        'idNguoiDung': 's.user_id::varchar',
        'maLop': _code('lop_sinh_hoat_id', 'lopsinhhoat', 'ma_lop'),
        'ngaySinh':'s.ngay_sinh',
    },
    'DOTDOAN': {
        'maDot': 's.ma_dot',
        'hanDangKy':'s.han_dang_ky',
        'tenDot': 's.ten_dot',
        'nienKhoa': 's.nien_khoa',
        'hocKy': 's.hoc_ky',
        'chenhLech': 's.quota_delta',
        'ngayBatDau': 's.ngay_bat_dau',
        'ngayBatDauBaoVe': 's.ngay_bat_dau_bao_ve',
        'ngayKetThucBaoVe': 's.ngay_ket_thuc_bao_ve',
        'trangThai': _enum('s.trang_thai', 'TrangThaiDotDoAn'),
    },
    'GIANGVIENDOTDOAN': {
        'maDot': _code('dot_do_an_id', 'dotdoan', 'ma_dot'),
        'maGV': _code('giang_vien_id', 'giangvien', 'ma_gv'),
        'hanMuc': 's.han_muc',
        'toiThieu': 's.quota_min',
    },
    'DOTBAOCAO': {
        'idDotBaoCao':'s.id::varchar',
        'canMem':'s.can_mem', 'canCung':'s.can_cung', 'batBuoc':'s.bat_buoc',
        'nopMuon':'s.nop_muon', 'nguoiDuyet':'s.nguoi_duyet', 'ngayMo':'s.ngay_mo',
        'ngayDong':'s.ngay_dong', 'hanNopLuc':'s.han_nop_luc',
        'maDot': _code('dot_do_an_id', 'dotdoan', 'ma_dot'),
        'tenDotBaoCao': 's.ten_dot_bao_cao',
        'noiDungYeuCau': 's.noi_dung_yeu_cau',
        'thuTu': 's.thu_tu',
        'hanNop': 's.han_nop',
        'laBanCuoi': 'coalesce(s.la_ban_cuoi, false)',
    },
    'DANGKY': {
        'maHocPhan': 's.ma_hoc_phan',
        'maSV': _code('sinh_vien_id', 'sinhvien', 'ma_sv'),
        'maDot': _code('dot_do_an_id', 'dotdoan', 'ma_dot'),
        'trangThai': _enum('s.trang_thai', 'TrangThaiDangKy'),
        'ngayDangKy': 's.ngay_dang_ky',
    },
    'NGANHANGDETAI': {
        'idNganHangDeTai': 's.id::varchar',
        'maDot': _code('dot_do_an_id', 'dotdoan', 'ma_dot'),
        'maChuyenNganh': _code('chuyen_nganh_id', 'chuyennganh', 'ma_chuyen_nganh'),
        'loaiDeTai': _enum('s.loai_de_tai', 'LoaiDeTai'),
        'maGVMongMuon': _code('wish_id', 'giangvien', 'ma_gv'),
        'maGVDeXuat': _code('giang_vien_de_xuat_id', 'giangvien', 'ma_gv'),
        'maSVDeXuat': _code('sinh_vien_de_xuat_id', 'sinhvien', 'ma_sv'),
        'tenDeTai': 's.ten_de_tai',
        'moTa': 's.mo_ta',
        'trangThai': _enum('s.trang_thai', 'TrangThaiDeXuat'),
    },
    'HOIDONG': {
        'maHoiDong': 's.ma_hoi_dong',
        'maDot': _code('dot_do_an_id', 'dotdoan', 'ma_dot'),
        'maChuyenNganh': _code('chuyen_nganh_id', 'chuyennganh', 'ma_chuyen_nganh'),
        'chenhLechPhanBien':'s.review_delta', 'ketThuc':'s.ket_thuc', 'chuTichDaChot':'s.chair_ready',
        'tenHoiDong': 's.ten_hoi_dong',
        'thoiGianBaoVe': 's.thoi_gian_bao_ve',
        'diaDiem': 's.dia_diem',
        'trangThai': _enum('s.trang_thai', 'TrangThaiHoiDong'),
    },
    'DETAI': {
        'maDeTai': 's.ma_de_tai',
        'maDot': _code('dang_ky_id', 'dotdoan', 'ma_dot', ('dangky', 'dot_do_an_id')),
        'maSV': _code('dang_ky_id', 'sinhvien', 'ma_sv', ('dangky', 'sinh_vien_id')),
        'idNganHangDeTai': 's.ngan_hang_de_tai_id::varchar',
        'maGVHuongDan': _code('giang_vien_huong_dan_id', 'giangvien', 'ma_gv'),
        'maHoiDong': _code('hoi_dong_id', 'hoidong', 'ma_hoi_dong'),
        'tenDeTai': 's.ten_de_tai',
        'moTa': 's.mo_ta',
        'linkGithub': 's.link_github',
        'linkDemo': 's.link_demo',
        'trangThai': _enum('s.trang_thai', 'TrangThaiDeTai'),
        'gvhdDaDuyet': 'coalesce(s.gvhd_da_duyet, false)',
        'nhanXetTongKet': 's.nhan_xet_tong_ket',
        'diemGVHD': 'CASE WHEN s.diem_gvhd_da_nhap THEN s.diem_gvhd END',
        'maGVPhanBien': _code('gvpb_id','giangvien','ma_gv'),
        'diemGVPB': 'CASE WHEN s.pb_da_cham THEN s.diem_phan_bien END',
        'diemLichSu':'s.diem_lich_su',
        'diemQuyen':'CASE WHEN s.diem_lich_su AND s.quyen_da_nhap THEN s.diem_quyen END',
        'diemHoiDongTB':'CASE WHEN s.da_khoa_diem THEN s.diem_hoi_dong_tb END',
        'duyetQuyen':'s.quyen_da_duyet', 'bienBan':'s.bien_ban',
        'gioBaoVe':'s.defense_slot', 'duyetLuuChieu':'s.archive_ok',
        'diemTongKet': 'CASE WHEN s.da_khoa_diem THEN s.diem_tong_ket END',
        'xepLoai': "CASE WHEN s.da_khoa_diem THEN " + _label('s.xep_loai', RANKS) + " END",
        'daKhoaDiem': 'coalesce(s.da_khoa_diem, false)',
    },
    'BAOCAO': {
        'maDeTai': _code('de_tai_id', 'detai', 'ma_de_tai'),
        'idDotBaoCao': 's.dot_bao_cao_id::varchar',
        'nhanLuc':'s.nhan_luc', 'idNguoiNhan':'s.nguoi_nhan_id::varchar', 'ghiChuNhan':'s.ghi_chu_nhan',
        'phienBan': 's.phien_ban',
        'tenTep': "replace(s.ten_tep, '_', '-')",
        'urlTep': _file_url('s.url_tep'),
        'ngayNop': 's.ngay_nop',
        'nopTre': 'coalesce(s.nop_tre, false)',
        'phanHoiGVHD': 's.phan_hoi_gvhd',
        'trangThai': _enum('s.trang_thai', 'TrangThaiBaoCao'),
    },
    'HINHANHDETAI': {
        'idHinhAnh': 's.id::varchar',
        'maDeTai': _code('de_tai_id', 'detai', 'ma_de_tai'),
        'tenHinh': "replace(s.ten_hinh, '_', '-')",
        'url': _file_url('s.url'),
        'moTa': 's.mo_ta',
    },
    'DOANHNGHIEP': {
        'maDN':'s.ma_dn', 'idNguoiDung':'s.user_id::varchar', 'donVi':'s.don_vi',
    },
    'PHIEUPHANBIEN': {
        'maDeTai': _code('de_tai_id','detai','ma_de_tai'),
        'diemCham':"CASE WHEN s.trang_thai='da_cham' THEN s.diem_cham END",
        'nhanXet':'s.nhan_xet', 'ngayCham':'s.ngay_cham',
        'trangThai':_enum('s.trang_thai','TrangThaiPhieu'),
    },
    'HOIDONGGIANGVIEN': {
        'maDN': _code('doanh_nghiep_id','doanhnghiep','ma_dn'),
        'idNguoiDung': "COALESCE(" + _code('giang_vien_id','giangvien','user_id') + ","
                       + _code('doanh_nghiep_id','doanhnghiep','user_id') + ")::varchar",
        'maHoiDong': _code('hoi_dong_id', 'hoidong', 'ma_hoi_dong'),
        'maGV': _code('giang_vien_id', 'giangvien', 'ma_gv'),
        'vaiTro': _enum('s.vai_tro', 'VaiTroHoiDong'),
    },
    'PHIEUCHAMDIEM': {
        'idNguoiDung': "COALESCE(" + _code('hoi_dong_giang_vien_id','giangvien','user_id',('hoidonggiangvien','giang_vien_id'))
                       + "," + _code('hoi_dong_giang_vien_id','doanhnghiep','user_id',('hoidonggiangvien','doanh_nghiep_id')) + ")::varchar",
        'maDeTai': _code('de_tai_id', 'detai', 'ma_de_tai'),
        'maHoiDong': _code('hoi_dong_giang_vien_id', 'hoidong', 'ma_hoi_dong',
                           ('hoidonggiangvien', 'hoi_dong_id')),
        'maGV': _code('hoi_dong_giang_vien_id', 'giangvien', 'ma_gv',
                      ('hoidonggiangvien', 'giang_vien_id')),
        'diemCham':"CASE WHEN s.trang_thai='da_cham' THEN s.diem_cham END",
        'nhanXet': 's.nhan_xet',
        'trangThai': _enum('s.trang_thai', 'TrangThaiPhieu'),
        'ngayCham': 's.ngay_cham',
    },
    'TINNHAN': {
        'idTinNhan': 's.id::varchar',
        'maDeTai': _code('de_tai_id', 'detai', 'ma_de_tai'),
        'idNguoiGui': 's.nguoi_gui_id::varchar',
        'noiDung': 's.noi_dung',
        'daDoc': 'coalesce(s.da_doc, false)',
        'ngayGui': 's.ngay_gui',
    },
    'THONGBAO': {
        'idThongBao': 's.id::varchar',
        'idNguoiGui': 's.nguoi_gui_id::varchar',
        'maDot': _code('dot_do_an_id', 'dotdoan', 'ma_dot'),
        'tieuDe': 's.tieu_de',
        'noiDung': 's.noi_dung',
        'ngayTao': 's.ngay_tao',
    },
    'TEPTHONGBAO': {
        'idTepThongBao': 's.id::varchar',
        'idThongBao': 's.thong_bao_id::varchar',
        'tenTep': "replace(s.ten_tep, '_', '-')",
        'urlTep': _file_url('s.url_tep'),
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
        match = ' AND '.join(f'e."{k}" = {mapping[k]}' for k in PRIMARY_KEYS[table])
        detach.append(f'''
            UPDATE erd."{table}" SET "{column}" = NULL WHERE "{column}" = NEW.id::varchar;
        ''')
        restore.append(f'''
            UPDATE erd."{table}" e SET "{column}" = NEW.id::varchar
            FROM public.{table.lower()} s
            WHERE {match} AND {mapping[column]} = NEW.id::varchar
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
        # accounts still belong here and are displayed as Tạm khóa.
        join = """
            JOIN public.res_partner contact ON contact.id = s.partner_id
                AND s.datn_role IN ('bcn', 'ldk', 'tbm', 'giang_vien', 'sinh_vien', 'doanh_nghiep')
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
    keys = PRIMARY_KEYS[table]
    pk = ', '.join(f'"{k}"' for k in keys)
    columns = ', '.join(f'"{k}"' for k in fields)
    updates = ', '.join(f'"{k}" = EXCLUDED."{k}"' for k in fields if k not in keys)
    # OLD is the source row before a change. Propagate a changed key first
    # so ON UPDATE CASCADE also reaches children untouched by the ORM.
    old = [fields[k].replace('s.', 'OLD.') for k in keys]
    new = [fields[k].replace('s.', 'NEW.') for k in keys]
    match = ' AND '.join(f'"{k}" = {expr}' for k, expr in zip(keys, old))
    rekey = ''
    if old != ['OLD.id::varchar']:
        assignments = ', '.join(f'"{k}" = {expr}' for k, expr in zip(keys, new))
        rekey = f"""
            IF TG_OP = 'UPDATE' AND ROW({', '.join(old)}) IS DISTINCT FROM ROW({', '.join(new)}) THEN
                UPDATE erd."{table}" SET {assignments} WHERE {match};
            END IF;
        """
    insert = f"""
        INSERT INTO erd."{table}" ({columns})
        SELECT {', '.join(fields.values())} FROM public.{source} s {join}
    """
    conflict = f'ON CONFLICT ({pk}) DO UPDATE SET {updates}'
    # One backfill and one row trigger use the same explicit projection.
    events = 'INSERT OR DELETE OR UPDATE'
    if account:
        events += ' OF partner_id, active, datn_role, login'
    cr.execute(f"""
        CREATE OR REPLACE FUNCTION erd.sync{table.lower()}() RETURNS trigger
        LANGUAGE plpgsql SET search_path = pg_catalog AS $body$
        BEGIN
            IF TG_OP = 'DELETE' THEN
                DELETE FROM erd."{table}" WHERE {match};
                RETURN OLD;
            END IF;
            {rekey}
            {insert} WHERE s.id = NEW.id {conflict};
            {_user_membership_sql() if account else ''}
            RETURN NEW;
        END
        $body$;
        CREATE OR REPLACE TRIGGER datnerd AFTER {events} ON public.{source}
            FOR EACH ROW EXECUTE FUNCTION erd.sync{table.lower()}();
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
    for filename in ('erd.sql', 'odoo.sql', 'review.sql'):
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
