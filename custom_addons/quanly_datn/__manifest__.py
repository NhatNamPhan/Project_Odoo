# -*- coding: utf-8 -*-
{
    'name': 'Quản Lý Đồ Án Tốt Nghiệp',
    'version': '18.0.6.0.1',
    'category': 'Education',
    'summary': 'Hệ thống Quản lý Đồ án tốt nghiệp cho Khoa Công nghệ số',
    'description': """
Hệ thống Quản lý Đồ án Tốt nghiệp cho sinh viên Khoa Công nghệ số
==================================================================
* Quản lý đợt làm đồ án, chuyên ngành, lớp sinh hoạt
* Quản lý giảng viên, sinh viên và tài khoản người dùng
* Nhập danh sách sinh viên từ lớp học phần, duyệt đề xuất, chọn và giao đề tài
* Quản lý tiến độ báo cáo và tệp báo cáo đính kèm
* Quản lý thư viện hình ảnh demo đề tài (lưu chiểu)
* Quản lý Hội đồng bảo vệ trên giao diện Calendar trực quan
* Phiếu chấm điểm trực tuyến và tự động tính điểm trung bình
    """,
    'author': 'Phan Hồ Nhật Nam (MSSV: 22115053122323)',
    'website': 'https://ute.udn.vn',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'web',
    ],
    'external_dependencies': {'python': ['openpyxl', 'xlrd']},
    'data': [
        'security/security_groups.xml',
        'security/record_rules.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'data/allocation_cron.xml',
        'data/chuyen_nganh_data.xml',
        'views/menu_views.xml',
        'views/nam_hoc_views.xml',
        'views/to_chuc_views.xml',
        'views/dot_do_an_views.xml',
        'views/de_tai_views.xml',
        'views/bao_cao_views.xml',
        'views/hoi_dong_views.xml',
        'views/review_views.xml',
        'views/tuong_tac_views.xml',
        'views/print_views.xml',
        'views/login_views.xml',
        'views/workspace_views.xml',
        'views/app_scope_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'quanly_datn/static/src/js/navbar.js',
            'quanly_datn/static/src/js/workspace.js',
            'quanly_datn/static/src/js/roster_dialog.js',
            'quanly_datn/static/src/js/council_members.js',
            'quanly_datn/static/src/xml/council_members.xml',
            'quanly_datn/static/src/scss/council_members.scss',
            'quanly_datn/static/src/js/topic_title.js',
            'quanly_datn/static/src/xml/topic_title.xml',
            'quanly_datn/static/src/scss/course.scss',
            'quanly_datn/static/src/xml/workspace.xml',
            'quanly_datn/static/src/xml/roster_dialog.xml',
            'quanly_datn/static/src/scss/workspace.scss',
        ],
    },
    'post_init_hook': 'install_erd',
    'uninstall_hook': 'uninstall_erd',
    'installable': True,
    'application': True,
    'auto_install': False,
}

