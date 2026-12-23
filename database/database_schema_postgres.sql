-- ====================================================================
-- HỆ THỐNG QUẢN LÝ ĐỒ ÁN TỐT NGHIỆP - KHOA CÔNG NGHỆ SỐ
-- Sinh viên: Phan Hồ Nhật Nam - MSSV: 22115053122323
-- Đề tài: Xây dựng hệ thống quản lý đồ án tốt nghiệp cho Khoa Công nghệ số
-- GVHD: ThS. Nguyễn Thị Hà Quyên
-- Hệ Quản Trị CSDL: PostgreSQL (15+)
-- File: database_schema_postgres.sql
-- Trình cài đặt bằng psql cho CSDL riêng, không xóa dữ liệu nếu đã có schema.
-- Với pgAdmin, chạy erd.sql rồi review.sql trong cùng giao dịch ở CSDL riêng.
-- Với Odoo, cài đặt/nâng cấp module thay vì chạy lệnh này.
\set ON_ERROR_STOP on
BEGIN;
\ir ../custom_addons/quanly_datn/sql/erd.sql
\ir ../custom_addons/quanly_datn/sql/review.sql
COMMIT;
