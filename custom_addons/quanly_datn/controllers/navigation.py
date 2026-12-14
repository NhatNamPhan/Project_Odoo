"""Recover obsolete numeric navigation after rebuilding a project database."""
import re

from odoo import http
from odoo.http import request
from odoo.addons.web.controllers.action import Action, MissingActionError
from odoo.addons.web.controllers.home import Home


WORKSPACE = 'quanly_datn.action_workspace'
WORKSPACE_URL = '/odoo/quan-ly-do-an'
PROJECT_ROLES = {'bcn', 'giang_vien', 'sinh_vien'}


class DatnHome(Home):
    @http.route()
    def web_client(self, s_action=None, **kw):
        # Let core select the DB, validate the session and enforce internal-user
        # access before inspecting navigation. Never turn a login into a bypass.
        response = super().web_client(s_action=s_action, **kw)
        if (response.status_code != 200 or not request.session.uid
                or request.env.user.datn_role not in PROJECT_ROLES):
            return response
        if request.env.user.sudo().datn_initial_password:
            return request.redirect('/datn/first-login', code=303)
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
    def first_login(self, **kw):
        from odoo.exceptions import AccessDenied, UserError
        user = request.env.user
        if not user.sudo().datn_initial_password:
            return request.redirect(WORKSPACE_URL)
        error = ''
        if request.httprequest.method == 'POST':
            form = request.httprequest.form
            old, new = form.get('current',''), form.get('new','').strip()
            if len(new) < 8 or old.strip() == new or new != form.get('repeat'):
                error = 'Nhập ít nhất 8 ký tự, khác mật khẩu ban đầu và khớp ô xác nhận.'
            else:
                try:
                    user.change_password(old, new)
                except (AccessDenied, UserError):
                    error = 'Kiểm tra lại mật khẩu hiện tại và mật khẩu mới.'
                else:
                    user.sudo().write({'datn_initial_password':False})
                    request.session.logout(keep_db=True)
                    return request.redirect('/web/login', code=303)
        return request.render('quanly_datn.first_login', {'error':error})

    @http.route('/datn/grades/<int:batch_id>', type='http', auth='user', methods=['GET'])
    def grades(self, batch_id):
        from io import BytesIO
        from odoo.http import content_disposition
        import xlsxwriter
        if not request.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem'):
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
            sheet.merge_range('A1:J1', batch.ten_dot+'   /   '+batch.ma_hoc_phan, title)
            sheet.set_row(0,30)
            sheet.write_row(1,0,['MSSV','Họ tên','Đề tài','Hội đồng','GVHD','TB hội đồng','Điểm quyển','Tổng kết','Xếp loại','Trạng thái'],header)
            sheet.freeze_panes(2,2)
            for i,width in enumerate([20,27,50,25,12,17,15,14,18,32]):
                sheet.set_column(i,i,width)
            for i,row in enumerate(batch.dang_ky_ids,2):
                t = row.de_tai_ids[:1]
                locked = t.da_khoa_diem
                sheet.write_row(i,0,[row.sinh_vien_id.ma_sv,row.sinh_vien_id.ho_ten,t.ten_de_tai or '',
                    t.hoi_dong_id.ten_hoi_dong or '', t.diem_gvhd if t.diem_gvhd_da_nhap else None,
                    t.diem_hoi_dong_tb if locked else None,t.diem_quyen if t.quyen_da_duyet else None,
                    t.diem_tong_ket if locked else None,dict(t._fields['xep_loai'].selection).get(t.xep_loai,''),
                    dict(t._fields['trang_thai'].selection).get(t.trang_thai,'Chưa có đề tài')])
            sheet.autofilter(1,0,1+len(batch.dang_ky_ids),9)
        return request.make_response(out.getvalue(),headers=[
            ('Content-Type','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
            ('Content-Disposition',content_disposition(batch.ma_dot+'.xlsx')),('Cache-Control','no-store')])
