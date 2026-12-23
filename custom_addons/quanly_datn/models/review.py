from collections import Counter

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .rubric import REVIEW, STAFF, criterion, score


class CouncilReview(models.Model):
    _inherit = 'quanly.hoidong'

    review_delta = fields.Integer('Chênh lệch ±', default=2)
    review_min = fields.Integer('Tối thiểu', compute='_compute_review_quota')
    review_max = fields.Integer('Tối đa', compute='_compute_review_quota')
    review_pending = fields.Integer('Chưa phân công', compute='_compute_review_quota')
    reviewer_ids = fields.Many2many('quanly.giangvien', compute='_compute_review_quota')
    _sql_constraints = [('review_delta_valid', 'CHECK (review_delta >= 0)', 'Chênh lệch phản biện phải từ 0 trở lên.')]

    @api.depends('review_delta','thanh_vien_ids.giang_vien_id','de_tai_ids.gvpb_id','de_tai_ids.diem_lich_su')
    def _compute_review_quota(self):
        for c in self:
            reviewers = c.thanh_vien_ids.giang_vien_id
            topics = c.de_tai_ids.filtered(lambda t: not t.diem_lich_su)
            base = len(topics) // len(reviewers) if reviewers else 0
            c.reviewer_ids = reviewers
            c.review_min = max(0, base - c.review_delta)
            c.review_max = base + c.review_delta if reviewers else 0
            c.review_pending = len(topics.filtered(lambda t: not t.gvpb_id))

    def _lock_review(self):
        if self:
            self.env.cr.execute('UPDATE hoidong SET write_date=write_date WHERE id IN %s', [tuple(self.ids)])
            self.invalidate_recordset()

    def _validate_review(self, final=False):
        for c in self:
            reviewers = c.thanh_vien_ids.giang_vien_id
            if reviewers & c.de_tai_ids.giang_vien_huong_dan_id:
                raise ValidationError(_('Hội đồng không được có GVHD của bất kỳ đề tài nào trong hội đồng.'))
            topics = c.de_tai_ids.filtered(lambda t: not t.diem_lich_su)
            if topics.gvpb_id - reviewers:
                raise ValidationError(_('GVPB phải là giảng viên thuộc chính hội đồng này.'))
            counts = Counter(t.gvpb_id.id for t in topics)
            for gv in reviewers:
                if counts[gv.id] > c.review_max or (final and counts[gv.id] < c.review_min):
                    raise ValidationError(_('%s được phân %s đề tài. Hạn mức phản biện là %s đến %s. Hãy phân bổ lại hoặc chỉnh chênh lệch.',
                                             gv.ho_ten, counts[gv.id], c.review_min, c.review_max))
            if final and counts[False]:
                raise UserError(_('Còn %s đề tài chưa có giảng viên phản biện.', counts[False]))

    def action_assign_reviewers(self):
        self.ensure_one()
        self._check_manager()
        self.check_access('write')
        self._lock_review()
        self.dot_do_an_id._check_open()
        if self.trang_thai != 'du_thao' or not self.de_tai_ids:
            raise UserError(_('Lưu hội đồng dự thảo và thêm đề tài trước khi phân công.'))
        self._check_council_composition()
        self._validate_review()
        reviewers = self.reviewer_ids.sorted('ma_gv')
        counts = Counter(t.gvpb_id.id for t in self.de_tai_ids)
        pending = self.de_tai_ids.filtered(lambda t: not t.gvpb_id and not t.diem_lich_su)
        if len(pending) < sum(max(0, self.review_min-counts[g.id]) for g in reviewers):
            raise UserError(_('Cần bỏ bớt phân công thủ công để mọi GVPB đạt mức tối thiểu.'))
        for topic in pending.sorted('id'):
            gv = min(reviewers, key=lambda g: counts[g.id])
            if counts[gv.id] >= self.review_max:
                raise UserError(_('Không đủ suất phản biện. Hãy tăng chênh lệch.'))
            topic.gvpb_id = gv
            counts[gv.id] += 1
        self._validate_review(final=True)
        return {'type':'ir.actions.client','tag':'reload'}

    def write(self, vals):
        if set(vals) & {'trang_thai','review_delta','thanh_vien_ids','de_tai_ids'}:
            self.check_access('write')
            self._lock_review()
        if vals.get('review_delta',0) < 0:
            raise ValidationError(_('Chênh lệch phản biện không được âm.'))
        if 'review_delta' in vals and any(c.trang_thai!='du_thao' for c in self):
            raise UserError(_('Chỉ điều chỉnh hạn mức khi hội đồng còn dự thảo.'))
        result = super().write(vals)
        if 'review_delta' in vals:
            self._validate_review()
        if vals.get('trang_thai') == 'dang_cham':
            self.de_tai_ids._create_reviews()
        return result


class MemberReview(models.Model):
    _inherit = 'quanly.hoidonggiangvien'

    review_load = fields.Integer('Đã phân công', compute='_compute_review_load')
    review_left = fields.Integer('Còn lại', compute='_compute_review_load')

    @api.depends('giang_vien_id','hoi_dong_id.de_tai_ids.gvpb_id','hoi_dong_id.review_max')
    def _compute_review_load(self):
        for m in self:
            m.review_load = sum(t.gvpb_id == m.giang_vien_id for t in m.hoi_dong_id.de_tai_ids) if m.giang_vien_id else 0
            m.review_left = m.hoi_dong_id.review_max - m.review_load if m.giang_vien_id else 0


class TopicReview(models.Model):
    _inherit = 'quanly.detai'

    gvpb_id = fields.Many2one('quanly.giangvien','GV phản biện', ondelete='restrict', copy=False, index=True)
    phieu_pb_ids = fields.One2many('quanly.phieuphanbien','de_tai_id','Phiếu phản biện', readonly=True)
    diem_phan_bien = fields.Float('Điểm GVPB', digits=(4,2), groups=STAFF, readonly=True, copy=False)
    pb_da_cham = fields.Boolean('GVPB đã chấm', readonly=True, copy=False)
    diem_lich_su = fields.Boolean('Theo quy chế cũ', readonly=True, copy=False)

    def write(self, vals):
        if 'gvpb_id' in vals or 'hoi_dong_id' in vals:
            self.check_access('write')
            if not self._is_department_head():
                raise AccessError(_('Chỉ Trưởng bộ môn được phân công phản biện.'))
            councils = self.hoi_dong_id | self.env['quanly.hoidong'].browse(vals.get('hoi_dong_id') or [])
            councils._lock_review()
            if any(c.trang_thai != 'du_thao' for c in councils):
                raise UserError(_('Phân công đã khóa sau khi chốt lịch.'))
            if vals.get('gvpb_id') and (not all(t.hoi_dong_id for t in self) or 'hoi_dong_id' in vals):
                raise UserError(_('Phân đề tài vào hội đồng trước khi chọn GVPB.'))
            if 'hoi_dong_id' in vals:
                vals = dict(vals, gvpb_id=False)
            target = self.env['quanly.hoidong'].browse(vals.get('hoi_dong_id') or []) if 'hoi_dong_id' in vals else councils
            target._check_council_composition()
            result = super().write(vals)
            councils._validate_review()
            return result
        return super().write(vals)

    def _create_reviews(self):
        for t in self.filtered(lambda t: t.trang_thai=='cho_bao_ve' and not t.diem_lich_su):
            if not t.phieu_pb_ids:
                self.env['quanly.phieuphanbien'].sudo().create({'de_tai_id':t.id})

    def action_open_review(self):
        self.ensure_one()
        self.check_access('read')
        paper = self.phieu_pb_ids
        if not paper:
            raise UserError(_('Phiếu phản biện chưa được mở cho tài khoản này.'))
        return paper._open_form()


class Review(models.Model):
    _name = 'quanly.phieuphanbien'
    _description = 'Phiếu phản biện'
    _table = 'phieuphanbien'
    _rec_name = 'de_tai_id'
    _sql_constraints = [('one_review', 'unique(de_tai_id)', 'Mỗi đề tài chỉ có một phiếu phản biện.')]

    de_tai_id = fields.Many2one('quanly.detai', 'Đề tài', required=True, ondelete='cascade')
    giang_vien_id = fields.Many2one(related='de_tai_id.gvpb_id', string='Giảng viên phản biện')
    hoi_dong_id = fields.Many2one(related='de_tai_id.hoi_dong_id', string='Hội đồng')
    sinh_vien_id = fields.Many2one(related='de_tai_id.sinh_vien_id', string='Sinh viên')
    pb_moi = criterion('Tính mới và giá trị ứng dụng', 1)
    pb_ky_nang = criterion('Phương pháp giải quyết vấn đề', 2)
    pb_san_pham = criterion('Sản phẩm và kiểm thử', 3)
    pb_cong_cu = criterion('Công cụ và tài liệu tham khảo', 1)
    pb_bo_cuc = criterion('Bố cục và lập luận', 2)
    pb_hinh_thuc = criterion('Hình thức trình bày', 1)
    nhan_xet = fields.Text('Nhận xét và câu hỏi phản biện')
    diem_cham = fields.Float('Điểm phản biện', digits=(4,2), compute='_compute_preview', store=True)
    trang_thai = fields.Selection([('chua_cham','Chưa chấm'),('da_cham','Đã xác nhận')], 'Trạng thái',
                                  default='chua_cham', required=True, readonly=True)
    ngay_cham = fields.Datetime('Ngày chấm', readonly=True)
    can_grade = fields.Boolean(compute='_can_grade')

    @api.depends(*REVIEW)
    def _compute_preview(self):
        for p in self:
            p.diem_cham = score(p, REVIEW) if all(p[k] for k in REVIEW) else 0

    @api.depends_context('uid')
    @api.depends('trang_thai','de_tai_id.trang_thai','de_tai_id.da_khoa_diem','hoi_dong_id.trang_thai','giang_vien_id.user_id')
    def _can_grade(self):
        for p in self:
            t = p.de_tai_id
            p.can_grade = (p.trang_thai=='chua_cham' and p.giang_vien_id.user_id == self.env.user
                and t.trang_thai=='cho_bao_ve' and not t.da_khoa_diem and p.hoi_dong_id.trang_thai=='dang_cham')

    def _open_form(self):
        return {'type':'ir.actions.act_window','res_model':self._name,'name':_('Phiếu phản biện'),
                'views':[(False,'form')],'res_id':self.id,'target':'current'}

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.su:
            raise AccessError(_('Hệ thống tạo phiếu khi mở chấm.'))
        for vals in vals_list:
            t = self.env['quanly.detai'].browse(vals['de_tai_id'])
            if set(vals) != {'de_tai_id'} or not t.gvpb_id or t.gvpb_id not in t.hoi_dong_id.thanh_vien_ids.giang_vien_id or t.giang_vien_huong_dan_id in t.hoi_dong_id.thanh_vien_ids.giang_vien_id or t.da_khoa_diem or t.hoi_dong_id.trang_thai!='dang_cham':
                raise ValidationError(_('Phân công phản biện không hợp lệ.'))
        return super(Review, self.with_context({})).create(vals_list)

    def _check_grader(self):
        self.check_access('write')
        self.de_tai_id.dot_do_an_id._check_open()
        if any(not p.can_grade for p in self):
            raise AccessError(_('Chỉ GVPB được phân công được chấm phiếu chưa xác nhận trong buổi bảo vệ.'))

    def write(self, vals):
        self._check_grader()
        if set(vals) - set(REVIEW) - {'nhan_xet'}:
            raise AccessError(_('Chỉ nhập điểm tiêu chí và nhận xét.'))
        return super().write(vals)

    def action_confirm(self):
        self.ensure_one()
        self._check_grader()
        points = score(self, REVIEW)
        super().write({'trang_thai':'da_cham','ngay_cham':fields.Datetime.now()})
        self.de_tai_id.sudo()._record_review(points)
