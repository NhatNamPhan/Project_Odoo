"""Recover obsolete numeric navigation after rebuilding a project database."""
import re

from odoo import http
from odoo.http import request
from odoo.addons.web.controllers.action import Action, MissingActionError
from odoo.addons.web.controllers.home import Home


WORKSPACE = 'quanly_datn.action_workspace'
WORKSPACE_URL = '/odoo/quan-ly-do-an'
PROJECT_ROLES = {'bcn', 'tbm', 'ldk', 'giang_vien', 'sinh_vien', 'doanh_nghiep'}


class DatnHome(Home):
    @http.route()
    def web_client(self, s_action=None, **kw):
        # Let core select the DB, validate the session and enforce internal-user
        # access before inspecting navigation. Never turn a login into a bypass.
        response = super().web_client(s_action=s_action, **kw)
        if (response.status_code != 200 or not request.session.uid
                or request.env.user.datn_role not in PROJECT_ROLES):
            return response
        ids = {int(value) for value in re.findall(
            r'(?:^|/)action-(\d+)(?=/|$)', kw.get('subpath', ''))}
        if s_action is not None and str(s_action).isdigit():
            ids.add(int(s_action))
        if ids and ids != set(request.env['ir.actions.actions'].browse(sorted(ids)).exists().ids):
            # Drop obsolete record IDs/breadcrumbs as well as the missing action.
            return request.redirect(WORKSPACE_URL, code=303)
        return response


class DatnAction(Action):
    @http.route()
    def load(self, action_id, context=None):
        try:
            return super().load(action_id, context=context)
        except MissingActionError:
            # Old hash URLs/client history also reach this RPC without a new GET.
            # Recover only obsolete numeric IDs for authenticated project users;
            # valid actions and every other core error retain their own behavior.
            if (isinstance(action_id, (int, str)) and str(action_id).isdigit()
                    and request.env.user.datn_role in PROJECT_ROLES):
                return super().load(WORKSPACE, context=context)
            raise


class DatnAccount(http.Controller):

    @http.route('/datn/first-login', type='http', auth='user', methods=['GET', 'POST'])
    def legacy_login_redirect(self, **kw):
        # Existing bookmarks and already-open forms should reach the workspace.
        return request.redirect(WORKSPACE_URL, code=303)

    @http.route('/datn/guest/report/<int:report_id>/<int:file_id>', type='http', auth='user', methods=['GET'])
    def guest_report(self, report_id, file_id):
        import base64
        from odoo.http import content_disposition
        workspace = request.env['quanly.workspace']
        report = workspace._guest_reports(workspace._guest_members().hoi_dong_id.de_tai_ids).filtered(
            lambda r: r.id == report_id)
        if not report:
            return request.not_found()
        if file_id:
            attachment = report.tep_ids.filtered(lambda a: a.id == file_id)
            if not attachment:
                return request.not_found()
            name, data = attachment.name, attachment.datas
        else:
            name, data = report.ten_tep, report.file_bao_cao
        if not data:
            return request.not_found()
        return request.make_response(base64.b64decode(data), headers=[
            ('Content-Type', 'application/octet-stream'), ('Cache-Control', 'no-store'),
            ('Content-Disposition', content_disposition(name or 'BaoCao.pdf'))])

    @http.route('/datn/grades/<int:batch_id>', type='http', auth='user', methods=['GET'])
    def grades(self, batch_id):
        from io import BytesIO
        from odoo.http import content_disposition
        import xlsxwriter
        if not any(request.env.user.has_group('quanly_datn.group_datn_' + role)
                   for role in ('ban_chu_nhiem', 'truong_bo_mon', 'lanh_dao_khoa')):
            return request.not_found()
        batch = request.env['quanly.dotdoan'].browse(batch_id).exists()
        if not batch:
            return request.not_found()
        batch.check_access('read')
        out = BytesIO()
        with xlsxwriter.Workbook(out, {'in_memory':True,'strings_to_formulas':False,'strings_to_urls':False}) as book:
            sheet = book.add_worksheet('Kết quả')
            title = book.add_format({'bold':True,'bg_color':'#164B62','font_color':'#FFFFFF','valign':'vcenter'})
            header = book.add_format({'bold':True,'bg_color':'#DAF2EB','font_color':'#125E5A'})
            history = any(t.diem_lich_su for t in batch.dang_ky_ids.de_tai_ids)
            sheet.merge_range('A1:N1' if history else 'A1:M1', batch.ten_dot+'   /   '+batch.ma_dot, title)
            sheet.set_row(0,30)
            sheet.write_row(1,0,['MSSV','Họ tên','Mã học phần','Hệ đào tạo','Đề tài','Hội đồng','Giảng viên phản biện','TB hội đồng','Điểm GVHD','Điểm GVPB','Tổng kết','Xếp loại','Trạng thái'] + (['Điểm quyển (lịch sử)'] if history else []),header)
            sheet.freeze_panes(2,2)
            for i,width in enumerate([20,27,16,16,50,25,27,17,15,15,14,18,32,24]):
                sheet.set_column(i,i,width)
            from ..models.dot_do_an import PROGRAMS
            for i,row in enumerate(batch.dang_ky_ids,2):
                t = row.de_tai_ids[:1]
                locked = t.da_khoa_diem
                sheet.write_row(i,0,[row.sinh_vien_id.ma_sv,row.sinh_vien_id.ho_ten,row.ma_hoc_phan,
                    PROGRAMS[row.ma_hoc_phan][0], t.ten_de_tai or '',
                    t.hoi_dong_id.ten_hoi_dong or '', t.gvpb_id.ho_ten or '', t.diem_hoi_dong_tb if locked else None,
                    t.diem_gvhd if t.diem_gvhd_da_nhap else None,
                    t.diem_phan_bien if t.pb_da_cham else None,
                    t.diem_tong_ket if locked else None,dict(t._fields['xep_loai'].selection).get(t.xep_loai,''),
                    dict(t._fields['trang_thai'].selection).get(t.trang_thai,'Chưa có đề tài')] + ([t.diem_quyen if t.diem_lich_su and t.quyen_da_duyet else None] if history else []))
            sheet.autofilter(1,0,1+len(batch.dang_ky_ids),13 if history else 12)
        return request.make_response(out.getvalue(),headers=[
            ('Content-Type','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
            ('Content-Disposition',content_disposition(batch.ma_dot+'.xlsx')),('Cache-Control','no-store')])
