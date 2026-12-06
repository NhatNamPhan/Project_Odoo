from odoo import _, api, fields, models
from odoo.exceptions import AccessError
import pytz


class DatnWorkspace(models.AbstractModel):
    _name = 'quanly.workspace'
    _description = 'Không gian công việc đồ án theo vai trò'

    @api.model
    def _window(self, model, title, domain=None, record_id=False, context=None):
        action = {'type': 'ir.actions.act_window', 'name': title, 'res_model': model,
                  'views': [(False, 'form')] if record_id else [(False, 'list'), (False, 'form')],
                  'target': 'current', 'context': context or {}}
        if record_id:
            action['res_id'] = record_id
        else:
            action['domain'] = domain or []
        return action

    @api.model
    def _date_label(self, value):
        return pytz.UTC.localize(value).astimezone(pytz.timezone('Asia/Ho_Chi_Minh')).strftime('%d/%m/%Y %H:%M') if value else '—'

    @api.model
    def get_overview(self):
        user = self.env.user
        role = 'bcn' if user.has_group('quanly_datn.group_datn_ban_chu_nhiem') else 'giang_vien' if user.has_group('quanly_datn.group_datn_giang_vien') else 'sinh_vien' if user.has_group('quanly_datn.group_datn_sinh_vien') else False
        if not role:
            raise AccessError(_('Tài khoản chưa có vai trò quản lý đồ án.'))
        cards, tasks = [], []
        def card(label, count, action):
            cards.append({'label': label, 'count': count, 'action': action})
        def task(key, title, batch, state, action=None, method=None, due='—'):
            tasks.append({'key': key, 'title': title, 'batch': batch, 'state': state,
                          'due': due, 'action': action, 'method': method})

        reports = self.env['quanly.baocao']
        if role == 'sinh_vien':
            courses = self.env['quanly.dangky'].search([('sinh_vien_id.user_id', '=', user.id), ('trang_thai', '=', 'da_duyet')])
            batches = courses.mapped('dot_do_an_id').sorted('id', reverse=True)
            drafts = reports.search([('trang_thai', '=', 'nhap')])
            periods = self.env['quanly.dotbaocao'].search([('dot_do_an_id', 'in', batches.filtered(lambda b: b.trang_thai in ('dang_thuc_hien', 'dang_bao_ve')).ids)])
            revision_ids = []
            for period in periods:
                if not period.de_tai_cua_toi_id or period.de_tai_cua_toi_id.trang_thai != 'dang_thuc_hien':
                    continue
                latest, draft = period.bai_nop_moi_nhat_id, period.ban_nhap_cua_toi_id
                if draft or not latest or latest.trang_thai in ('can_sua', 'khong_dat', 'da_thu_hoi'):
                    if latest and latest.trang_thai in ('can_sua', 'khong_dat'):
                        revision_ids.append(period.id)
                    task('period_%s' % period.id, period.ten_dot_bao_cao, period.dot_do_an_id.ten_dot,
                         dict(period._fields['trang_thai_bai_nop'].selection).get(period.trang_thai_bai_nop),
                         method={'model': period._name, 'name': 'action_nop_bao_cao', 'id': period.id,
                                 'label': _('Mở bản nháp') if draft else _('Chuẩn bị báo cáo')},
                         due=self._date_label(period._due_datetime()))
            card(_('Đợt của tôi'), len(batches), self._window('quanly.dangky', _('Đợt đồ án của tôi'), [('id', 'in', courses.ids)]))
            card(_('Bản nháp'), len(drafts), self._window(reports._name, _('Bản nháp của tôi'), [('trang_thai', '=', 'nhap')]))
            card(_('Bài chờ GVHD duyệt'), reports.search_count([('trang_thai', '=', 'dang_cho')]), self._window(reports._name, _('Bài chờ duyệt'), [('trang_thai', '=', 'dang_cho')]))
            card(_('Bài cần sửa'), len(revision_ids), self._window('quanly.dotbaocao', _('Bài cần sửa'), [('id', 'in', revision_ids)]))
            for row in courses:
                if row.dot_do_an_id.trang_thai == 'dang_dang_ky' and row.trang_thai_giao_de_tai in ('chua_chon', 'can_chon_lai'):
                    task('choice_%s' % row.id, _('Chọn hoặc đề xuất đề tài'), row.dot_do_an_id.ten_dot,
                         _('Đang mở chọn đề tài'), action=self._window('quanly.dangky', _('Lựa chọn đề tài'), record_id=row.id))
            for topic in self.env['quanly.detai'].search([('sinh_vien_id.user_id', '=', user.id)]):
                own_periods = periods.filtered(lambda p: p.dot_do_an_id == topic.dot_do_an_id)
                if topic.trang_thai == 'dang_thuc_hien' and own_periods and all(p.bai_nop_moi_nhat_id.trang_thai == 'dat' for p in own_periods):
                    task('eligibility_%s' % topic.id, _('Gửi yêu cầu xét bảo vệ'), topic.dot_do_an_id.ten_dot,
                         _('Đã đủ báo cáo đạt'), action=self._window('quanly.detai', _('Yêu cầu bảo vệ'), record_id=topic.id))
                if topic.trang_thai == 'da_bao_ve':
                    task('archive_%s' % topic.id, _('Chuẩn bị mã nguồn và hình ảnh lưu chiểu'), topic.dot_do_an_id.ten_dot,
                         _('Đã bảo vệ xong'), action=self._window('quanly.detai', _('Lưu chiểu'), record_id=topic.id))
        elif role == 'giang_vien':
            topic_domain = [('giang_vien_huong_dan_id.user_id', '=', user.id)]
            topics = self.env['quanly.detai'].search(topic_domain)
            proposal_batches = self.env['quanly.nganhangdetai'].search([('giang_vien_de_xuat_id.user_id', '=', user.id)]).mapped('dot_do_an_id')
            councils = self.env['quanly.hoidong'].search([('thanh_vien_ids.giang_vien_id.user_id', '=', user.id)])
            batches = (topics.mapped('dot_do_an_id') | proposal_batches | councils.mapped('dot_do_an_id')).sorted('id', reverse=True)
            pending_domain = [('de_tai_id.giang_vien_huong_dan_id.user_id', '=', user.id), ('trang_thai', '=', 'dang_cho'), ('dot_do_an_id.trang_thai', '!=', 'ket_thuc')]
            pending = reports.search(pending_domain).filtered(lambda r: r._latest_submission() == r)
            requests = topics.filtered(lambda t: t.trang_thai == 'cho_xac_nhan_bao_ve')
            grading_domain = [('giang_vien_id.user_id', '=', user.id), ('trang_thai', '=', 'chua_cham'), ('hoi_dong_id.trang_thai', '=', 'dang_cham')]
            card(_('Đề tài hướng dẫn'), len(topics), self._window('quanly.detai', _('Đề tài hướng dẫn'), topic_domain))
            card(_('Bài chờ nhận xét'), len(pending), self._window(reports._name, _('Bài chờ nhận xét'), [('id', 'in', pending.ids)], context={'create': False}))
            card(_('Chờ xét bảo vệ'), len(requests), self._window('quanly.detai', _('Yêu cầu bảo vệ'), [('id', 'in', requests.ids)]))
            card(_('Phiếu cần chấm'), self.env['quanly.phieuchamdiem'].search_count(grading_domain), self._window('quanly.phieuchamdiem', _('Phiếu của tôi'), grading_domain))
            for report in pending[:12]:
                task('report_%s' % report.id, '%s · %s' % (report.de_tai_id.sinh_vien_id.ho_ten, report.dot_bao_cao_id.ten_dot_bao_cao),
                     report.dot_do_an_id.ten_dot, _('Đã nộp - Chờ nhận xét'),
                     method={'model': report._name, 'name': 'action_nhan_xet', 'id': report.id, 'label': _('Nhận xét')},
                     due=self._date_label(report.dot_bao_cao_id._due_datetime()))
            for topic in requests[:8]:
                task('request_%s' % topic.id, topic.ten_de_tai, topic.dot_do_an_id.ten_dot, _('Chờ xét bảo vệ'),
                     action=self._window('quanly.detai', _('Xét điều kiện bảo vệ'), record_id=topic.id))
        else:
            batches = self.env['quanly.dotdoan'].search([], order='id desc')
            proposals = self.env['quanly.nganhangdetai'].search([('trang_thai', '=', 'cho_duyet')])
            rows = self.env['quanly.dangky'].search([('dot_do_an_id.trang_thai', '=', 'dang_dang_ky'), ('trang_thai', '=', 'da_duyet')])
            waiting = rows.filtered(lambda r: r.trang_thai_giao_de_tai == 'cho_giao')
            card(_('Đợt đang hoạt động'), len(batches.filtered(lambda b: b.trang_thai != 'ket_thuc')), self._window('quanly.dotdoan', _('Đợt đồ án'), [('trang_thai', '!=', 'ket_thuc')]))
            card(_('Đề xuất chờ duyệt'), len(proposals), self._window('quanly.nganhangdetai', _('Đề xuất chờ duyệt'), [('id', 'in', proposals.ids)]))
            card(_('Sinh viên chờ giao đề tài'), len(waiting), self._window('quanly.dangky', _('Chờ giao đề tài'), [('id', 'in', waiting.ids)]))
            domain = [('trang_thai', '!=', 'hoan_thanh')]
            card(_('Hội đồng cần xử lý'), self.env['quanly.hoidong'].search_count(domain), self._window('quanly.hoidong', _('Hội đồng bảo vệ'), domain))
            for proposal in proposals[:8]:
                task('proposal_%s' % proposal.id, proposal.ten_de_tai, proposal.dot_do_an_id.ten_dot, _('Chờ duyệt đề xuất'),
                     action=self._window('quanly.nganhangdetai', _('Duyệt đề xuất'), record_id=proposal.id))
            for row in waiting[:8]:
                task('assignment_%s' % row.id, row.sinh_vien_id.ho_ten, row.dot_do_an_id.ten_dot, _('Chờ giao đề tài'),
                     action=self._window('quanly.dangky', _('Giao đề tài'), record_id=row.id))

        receipts = self.env['quanly.nguoinhanthongbao'].search([('nguoi_nhan_id', '=', user.id)], order='id desc', limit=12)
        unread = self.env['quanly.nguoinhanthongbao'].search_count([('nguoi_nhan_id', '=', user.id), ('da_doc', '=', False)])
        stages = dict(self.env['quanly.dotdoan']._fields['trang_thai'].selection)
        return {
            'name': user.name, 'role': role,
            'role_label': {'bcn': _('Ban Chủ nhiệm Khoa / Giáo vụ'), 'giang_vien': _('Giảng viên'), 'sinh_vien': _('Sinh viên')}[role],
            'cards': cards, 'tasks': tasks, 'unread': unread,
            'batches': [{'id': b.id, 'code': b.ma_dot, 'name': b.ten_dot, 'state': stages.get(b.trang_thai),
                         'action': self._window('quanly.dangky' if role == 'sinh_vien' else 'quanly.dotdoan', b.ten_dot,
                             [('dot_do_an_id', '=', b.id)] if role == 'sinh_vien' else None,
                             record_id=False if role == 'sinh_vien' else b.id)} for b in batches[:18]],
            'notifications': [{'id': r.thong_bao_id.id, 'title': r.thong_bao_id.tieu_de,
                               'sender': r.thong_bao_id.nguoi_gui_id.name, 'date': self._date_label(r.thong_bao_id.ngay_tao),
                               'read': r.da_doc, 'method': {'model': 'quanly.thongbao', 'name': 'action_mo_lien_quan', 'id': r.thong_bao_id.id}}
                              for r in receipts],
        }
