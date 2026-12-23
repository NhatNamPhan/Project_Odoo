from odoo import _, api, fields, models
from odoo.exceptions import AccessError
import pytz
from datetime import datetime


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
    def _semester_overview(self, batches, role):
        stages = dict(batches._fields['trang_thai'].selection)
        semesters = []
        if role == 'sinh_vien':
            registered = self.env['quanly.dangky'].search([
                ('sinh_vien_id.user_id', '=', self.env.uid), ('dot_do_an_id', 'in', batches.ids),
                ('trang_thai', '=', 'da_duyet')]).grouped('dot_do_an_id')
        for b in batches.sorted(lambda b: (b.nien_khoa, b.hoc_ky), reverse=True)[:18]:
            item = {'key': b.id, 'name': b.ten_dot, 'code': b.ma_dot,
                    'stage': b.trang_thai, 'state': stages[b.trang_thai]}
            if role == 'sinh_vien':
                row = registered.get(b)
                if not row:
                    continue
                item['course'] = dict(row._fields['ma_hoc_phan'].selection)[row.ma_hoc_phan]
                item['action'] = self._window('quanly.dangky', b.ten_dot, record_id=row.id)
            else:
                item['summary'] = b.quota_summary
                item['action'] = self._window(b._name, b.ten_dot, record_id=b.id)
            semesters.append(item)
        return semesters

    @api.model
    def get_overview(self):
        user = self.env.user
        role = user.datn_role
        if role == 'doanh_nghiep':
            return self._guest_overview()
        head = user.has_group('quanly_datn.group_datn_truong_bo_mon')
        lead = user.has_group('quanly_datn.group_datn_lanh_dao_khoa')
        if not role:
            raise AccessError(_('Tài khoản chưa có vai trò quản lý đồ án.'))
        cards, tasks = [], []
        def card(label, count, action):
            cards.append({'label': label, 'count': count, 'action': action})
        def task(key, title, batch, state, action=None, method=None, due='—'):
            deadline = datetime.strptime(due, '%d/%m/%Y %H:%M') if due!='—' else None
            today = datetime.now(pytz.timezone('Asia/Ho_Chi_Minh')).replace(tzinfo=None)
            timing = ('late' if deadline < today else 'soon' if (deadline-today).days < 2 else '') if deadline else ''
            tasks.append({'timing': timing, 'sort':deadline.isoformat() if deadline else 'z','key': key, 'title': title, 'batch': batch, 'state': state,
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
            card(_('Bài chờ đánh giá'), reports.search_count([('trang_thai', '=', 'dang_cho')]), self._window(reports._name, _('Bài chờ duyệt'), [('trang_thai', '=', 'dang_cho')]))
            card(_('Bài cần sửa'), len(revision_ids), self._window('quanly.dotbaocao', _('Bài cần sửa'), [('id', 'in', revision_ids)]))
            for row in courses:
                if row.selection_open and row.trang_thai_giao_de_tai in ('chua_chon', 'can_chon_lai'):
                    task('choice_%s' % row.id, _('Chọn hoặc đề xuất đề tài'), row.dot_do_an_id.ten_dot,
                         _('Đang mở chọn đề tài'), action=self._window('quanly.dangky', _('Lựa chọn đề tài'), record_id=row.id), due=self._date_label(row.han_dang_ky))
            for report in reports.search([('trang_thai','=','dang_cho'),('dot_bao_cao_id.can_cung','=',True),('nhan_luc','=',False)]):
                task('paper_copy_%s'%report.id, report.dot_bao_cao_id.ten_dot_bao_cao, report.dot_do_an_id.ten_dot,
                     _('Chờ Khoa nhận bản cứng'),self._window(report._name,_('Bản cứng'),record_id=report.id),
                     due=self._date_label(report.dot_bao_cao_id._due_datetime()))
            for topic in self.env['quanly.detai'].search([('sinh_vien_id.user_id', '=', user.id)]):
                own_periods = periods.filtered(lambda p: p.dot_do_an_id == topic.dot_do_an_id)
                if topic.trang_thai == 'dang_thuc_hien' and own_periods.filtered('la_ban_cuoi') and all(p.bai_nop_moi_nhat_id.trang_thai == 'dat' for p in own_periods if p.bat_buoc):
                    task('eligibility_%s' % topic.id, _('Gửi yêu cầu xét bảo vệ'), topic.dot_do_an_id.ten_dot,
                         _('Đã đủ báo cáo đạt'), action=self._window('quanly.detai', _('Yêu cầu bảo vệ'), record_id=topic.id))
                if topic.trang_thai == 'da_bao_ve' and topic.can_archive and not topic.archive_ok and (not topic.bao_cao_luu_chieu or topic.archive_feedback):
                    task('archive_%s' % topic.id, _('Nộp báo cáo chỉnh sửa để lưu chiểu'), topic.dot_do_an_id.ten_dot,
                         _('Đã bảo vệ xong'), action=self._window('quanly.detai', _('Lưu chiểu'), record_id=topic.id))
        elif role == 'giang_vien':
            topic_domain = [('giang_vien_huong_dan_id.user_id', '=', user.id)]
            topics = self.env['quanly.detai'].search(topic_domain)
            proposal_batches = self.env['quanly.nganhangdetai'].search([('giang_vien_de_xuat_id.user_id', '=', user.id)]).mapped('dot_do_an_id')
            councils = self.env['quanly.hoidong'].search([('thanh_vien_ids.giang_vien_id.user_id', '=', user.id)])
            batches = (topics.mapped('dot_do_an_id') | proposal_batches | councils.mapped('dot_do_an_id')).sorted('id', reverse=True)
            pending_domain = [('dot_bao_cao_id.nguoi_duyet','=','gvhd'),('de_tai_id.giang_vien_huong_dan_id.user_id', '=', user.id), ('trang_thai', '=', 'dang_cho'), ('dot_do_an_id.trang_thai', '!=', 'ket_thuc')]
            pending = reports.search(pending_domain).filtered(lambda r: r._latest_submission() == r)
            requests = topics.filtered(lambda t: t.trang_thai == 'cho_xac_nhan_bao_ve')
            grading_domain = [('de_tai_id.trang_thai','=','cho_bao_ve'),('giang_vien_id.user_id', '=', user.id), ('trang_thai', '=', 'chua_cham'), ('hoi_dong_id.trang_thai', '=', 'dang_cham')]
            card(_('Đề tài hướng dẫn'), len(topics), self._window('quanly.detai', _('Đề tài hướng dẫn'), topic_domain))
            card(_('Bài chờ nhận xét'), len(pending), self._window(reports._name, _('Bài chờ nhận xét'), [('id', 'in', pending.ids)], context={'create': False}))
            card(_('Chờ xét bảo vệ'), len(requests), self._window('quanly.detai', _('Yêu cầu bảo vệ'), [('id', 'in', requests.ids)]))
            card(_('Phiếu hội đồng cần chấm'), self.env['quanly.phieuchamdiem'].search_count(grading_domain), self._window('quanly.phieuchamdiem', _('Phiếu của tôi'), grading_domain))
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
            proposals = self.env['quanly.nganhangdetai'].search([('loai_de_tai', '=', 'sv_de_xuat'), ('trang_thai', '=', 'cho_duyet')])
            rows = self.env['quanly.dangky'].search([('dot_do_an_id.trang_thai', '=', 'dang_dang_ky'), ('trang_thai', '=', 'da_duyet')])
            waiting = rows.filtered(lambda r: not r.da_giao_de_tai and not r.selection_open and r.trang_thai_giao_de_tai!='cho_duyet_de_xuat')
            card(_('Đợt đang hoạt động'), len(batches.filtered(lambda b: b.trang_thai != 'ket_thuc')), self._window('quanly.dotdoan', _('Đợt đồ án'), [('trang_thai', '!=', 'ket_thuc')]))
            card(_('Đề xuất chờ duyệt'), len(proposals), self._window('quanly.nganhangdetai', _('Đề xuất chờ duyệt'), [('id', 'in', proposals.ids)]))
            card(_('Chưa có đề tài sau hạn'), len(waiting), self._window('quanly.dangky', _('Chờ giao đề tài'), [('id', 'in', waiting.ids)]))
            domain = [('trang_thai', '!=', 'hoan_thanh')]
            card(_('Hội đồng cần xử lý'), self.env['quanly.hoidong'].search_count(domain), self._window('quanly.hoidong', _('Hội đồng bảo vệ'), domain))
            if lead:
                for council in self.env['quanly.hoidong'].search([('trang_thai', '=', 'du_thao')], limit=8):
                    task('schedule_%s' % council.id, council.ten_hoi_dong, council.dot_do_an_id.ten_dot,
                         _('Duyệt hội đồng và lịch'), self._window(council._name, council.ten_hoi_dong, record_id=council.id))
            for proposal in (proposals[:8] if head else []):
                task('proposal_%s' % proposal.id, proposal.ten_de_tai, proposal.dot_do_an_id.ten_dot, _('Chờ duyệt đề xuất'),
                     action=self._window('quanly.nganhangdetai', _('Duyệt đề xuất'), record_id=proposal.id))
            for row in (waiting[:8] if head else []):
                task('assignment_%s' % row.id, row.sinh_vien_id.ho_ten, row.dot_do_an_id.ten_dot, _('Chờ giao đề tài'),
                     action=self._window('quanly.dotdoan', _('Xử lý sau hạn'), record_id=row.dot_do_an_id.id))

            for r in reports.search([('trang_thai','=','dang_cho')]).filtered(
                    lambda r:role == 'bcn' and (r.dot_bao_cao_id.nguoi_duyet=='admin' or (r.can_cung and not r.nhan_luc))):
                task('check_%s'%r.id, r.de_tai_id.sinh_vien_id.ho_ten, r.dot_bao_cao_id.ten_dot_bao_cao,
                     _('Chờ bản cứng') if r.can_cung and not r.nhan_luc else _('Chờ đánh giá'),
                     self._window(r._name, _('Bài nộp'), record_id=r.id))
            for b in batches.filtered(lambda b:head and b.trang_thai=='chuan_bi'):
                task('prep_%s'%b.id, _('Chuẩn bị danh sách và hạn chọn đề tài'), b.ten_dot, _('Chuẩn bị'),
                     self._window(b._name,b.ten_dot,record_id=b.id), due=self._date_label(b.han_dang_ky))

        if role != 'sinh_vien':
            assigned = self.env['quanly.giangviendotdoan'].search([('giang_vien_id.user_id','=',user.id)]).dot_do_an_id
            batches |= assigned
            for b in assigned.filtered(lambda b:b.trang_thai in ('chuan_bi','dang_dang_ky')):
                slot = b.guide_ids.filtered(lambda g: g.giang_vien_id.user_id == user)
                if slot.proposed >= slot.han_muc:
                    continue
                task('suggest_%s'%b.id, _('Đề xuất đề tài cho ngân hàng'), b.ten_dot,
                     _('%s đề tài · Mức giao %s–%s', slot.proposed, slot.quota_min, slot.han_muc),
                     {'type':'ir.actions.act_window','name':_('Gửi đề xuất'),'res_model':'quanly.nganhangdetai',
                      'views':[(False,'form')],'context':{'default_dot_do_an_id':b.id}})
            for topic in self.env['quanly.detai'].search([('trang_thai','in',['cho_xac_nhan_bao_ve','cho_bao_ve','da_bao_ve'])]):
                label = None
                if topic.ui_supervisor and topic.trang_thai=='cho_xac_nhan_bao_ve' and role in ('bcn', 'tbm', 'ldk'):
                    label = _('Xét bảo vệ')
                if topic.trang_thai=='da_bao_ve' and topic.bao_cao_luu_chieu:
                    if topic.ui_supervisor and not topic.archive_ok:
                        label = _('Kiểm tra lưu chiểu')
                    elif role=='bcn' and topic.archive_ok:
                        label = _('Xác nhận lưu chiểu')
                if label:
                    task('def_%s'%topic.id,topic.ten_de_tai,topic.dot_do_an_id.ten_dot,label,
                         self._window(topic._name,label,record_id=topic.id))
            for c in self.env['quanly.hoidong'].search([('trang_thai','=','dang_cham')]):
                if (c.is_chair and not c.chair_ready) or (lead and c.chair_ready):
                    task('chair_%s'%c.id,c.ten_hoi_dong,c.dot_do_an_id.ten_dot,
                         _('Công bố điểm') if c.chair_ready else _('Chốt hội đồng'),self._window(c._name,c.ten_hoi_dong,record_id=c.id))
        for p in self.env['quanly.nganhangdetai'].search([('trang_thai','=','du_thao'),'|',
                ('giang_vien_de_xuat_id.user_id','=',user.id),('sinh_vien_de_xuat_id.user_id','=',user.id)]):
            task('edit_%s'%p.id,p.ten_de_tai,p.dot_do_an_id.ten_dot,_('Cần sửa đề xuất'),
                 self._window(p._name,p.ten_de_tai,record_id=p.id))
        if role in ('bcn', 'tbm', 'ldk'):
            for report in reports.search([('de_tai_id.giang_vien_huong_dan_id.user_id','=',user.id),
                    ('dot_bao_cao_id.nguoi_duyet','=','gvhd'),('trang_thai','=','dang_cho')]):
                task('mentor_%s'%report.id, report.de_tai_id.sinh_vien_id.ho_ten, report.dot_bao_cao_id.ten_dot_bao_cao,
                     _('GVHD nhận xét'), self._window(report._name,_('Bài báo cáo'),record_id=report.id))
            for paper in self.env['quanly.phieuchamdiem'].search([('giang_vien_id.user_id','=',user.id),
                    ('trang_thai','=','chua_cham'),('de_tai_id.trang_thai','=','cho_bao_ve')]):
                task('paper_%s'%paper.id,paper.de_tai_id.ten_de_tai,paper.hoi_dong_id.ten_hoi_dong,
                     _('Chấm cá nhân'),self._window(paper._name,_('Phiếu của tôi'),record_id=paper.id))
        if role != 'sinh_vien':
            for p in self.env['quanly.phieuphanbien'].search([
                    ('de_tai_id.gvpb_id.user_id','=',user.id), ('trang_thai','=','chua_cham'),
                    ('de_tai_id.trang_thai','=','cho_bao_ve'), ('de_tai_id.hoi_dong_id.trang_thai','=','dang_cham')]):
                task('review_%s'%p.id, p.de_tai_id.ten_de_tai, p.hoi_dong_id.ten_hoi_dong,
                     _('Chấm phản biện'), p._open_form())
        shortcuts = {
            'bcn':[('calendar','Năm học','namhoc',False),('users','Giảng viên','giangvien',False),
                   ('file-text-o','Bài nộp','baocao',False),('bullhorn','Thông báo','thongbao',False)],
            'ldk':[('calendar','Đợt đồ án','dotdoan',False),('users','Duyệt hội đồng','hoidong',False),
                   ('table','Bảng điểm','detai',False)],
            'tbm':[('plus','Tạo đợt','dotdoan',True),('calendar-plus-o','Tạo mốc báo cáo','dotbaocao',True),
                   ('users','Hội đồng','hoidong',False),('table','Bảng điểm','detai',False)],
            'sinh_vien':[('bookmark-o','Đăng ký của tôi','dangky',False),('calendar','Mốc báo cáo','dotbaocao',False),
                         ('folder-open-o','Đề tài của tôi','detai',False)],
            'giang_vien':[('lightbulb-o','Đề xuất đề tài','nganhangdetai',True),
                          ('calendar','Hội đồng','hoidong',False),('check-square-o','Phiếu hội đồng','phieuchamdiem',False)]
        }
        shortcuts['bcn'].append(('building','Doanh nghiệp','doanhnghiep',False))
        if role in ('tbm', 'ldk', 'giang_vien'):
            shortcuts[role].append(('clipboard','Phản biện của tôi','phieuphanbien',False))
        links = []
        for icon, title, model, create in shortcuts[role]:
            action = self._window('quanly.'+model,title)
            if model == 'phieuphanbien':
                action['domain'] = [('de_tai_id.gvpb_id.user_id', '=', user.id)]
            if model == 'namhoc':
                action['views'] = [(False, 'list')]
            if create:
                action['views'] = [(False,'form')]
            links.append({'icon': icon,'label': title,'action':action})
        receipts = self.env['quanly.nguoinhanthongbao'].search([('nguoi_nhan_id', '=', user.id)], order='id desc', limit=12)
        unread = self.env['quanly.nguoinhanthongbao'].search_count([('nguoi_nhan_id', '=', user.id), ('da_doc', '=', False)])
        return {
            'name': user.name, 'role': role,
            'role_label': {'bcn': _('Admin'), 'tbm': _('Trưởng bộ môn'), 'ldk': _('Lãnh đạo khoa'), 'giang_vien': _('Giảng viên'), 'sinh_vien': _('Sinh viên')}[role],
            'links':links, 'cards': cards, 'tasks': sorted(tasks,key=lambda item:item['sort']), 'unread': unread,
            'semesters': self._semester_overview(batches, role),
            'notifications': [{'id': r.thong_bao_id.id, 'title': r.thong_bao_id.tieu_de,
                               'sender': r.thong_bao_id.nguoi_gui_id.name, 'date': self._date_label(r.thong_bao_id.ngay_tao),
                               'read': r.da_doc, 'method': {'model': 'quanly.thongbao', 'name': 'action_mo_lien_quan', 'id': r.thong_bao_id.id}}
                              for r in receipts],
        }
