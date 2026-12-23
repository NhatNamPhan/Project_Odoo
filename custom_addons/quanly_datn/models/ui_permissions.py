from odoo import api, fields, models


class UiPermissions(models.AbstractModel):
    _name = 'quanly.ui.permissions'
    _description = 'Quyền thao tác trên giao diện ĐATN'

    ui_manager = fields.Boolean(compute='_compute_ui_permissions')
    ui_reviewer = fields.Boolean(compute='_compute_ui_permissions')
    ui_owner = fields.Boolean(compute='_compute_ui_permissions')
    ui_supervisor = fields.Boolean(compute='_compute_ui_permissions')
    ui_council_chair = fields.Boolean(compute='_compute_ui_permissions')
    ui_can_mark_read = fields.Boolean(compute='_compute_ui_permissions')

    @api.depends_context('uid')
    @api.depends(lambda model: [name for name in (
        'trang_thai', 'user_id', 'sinh_vien_id', 'sinh_vien_id.user_id',
        'giang_vien_huong_dan_id.user_id', 'de_tai_id', 'de_tai_id.trang_thai',
        'de_tai_id.sinh_vien_id.user_id', 'de_tai_id.giang_vien_huong_dan_id.user_id',
        'de_tai_id.dot_do_an_id.trang_thai', 'giang_vien_id.user_id',
        'hoi_dong_id.trang_thai', 'hoi_dong_id.thanh_vien_ids.vai_tro',
        'hoi_dong_id.thanh_vien_ids.giang_vien_id.user_id',
        'da_khoa_diem', 'dot_do_an_id.trang_thai',
        'nguoi_gui_id', 'da_doc', 'nguoi_nhan_ids.da_doc', 'nguoi_nhan_ids.nguoi_nhan_id', 'la_ban_moi_nhat',
    ) if name.split('.')[0] in model._fields])
    def _compute_ui_permissions(self):
        manager = self.env.user.has_group('quanly_datn.group_datn_ban_chu_nhiem')
        if self._name in ('quanly.dotdoan', 'quanly.dangky', 'quanly.nganhangdetai',
                           'quanly.dotbaocao', 'quanly.hoidong', 'quanly.detai'):
            manager = self.env.user.has_group('quanly_datn.group_datn_truong_bo_mon')
        for rec in self:
            rec.ui_manager = manager
            rec.ui_owner = False
            rec.ui_reviewer = manager
            rec.ui_supervisor = False
            rec.ui_council_chair = False
            rec.ui_can_mark_read = False
            if rec._name == 'quanly.detai':
                rec.ui_owner = rec.sinh_vien_id.user_id == self.env.user
                rec.ui_supervisor = rec.giang_vien_huong_dan_id.user_id == self.env.user
                rec.ui_reviewer = manager or rec.giang_vien_huong_dan_id.user_id == self.env.user
                rec.ui_council_chair = bool(rec.hoi_dong_id.thanh_vien_ids.filtered(
                    lambda m: m.vai_tro == 'chu_tich' and m.giang_vien_id.user_id == self.env.user
                ))
            elif rec._name == 'quanly.baocao':
                rec.ui_owner = rec.de_tai_id.sinh_vien_id.user_id == self.env.user
                rec.ui_reviewer = manager if rec.dot_bao_cao_id.nguoi_duyet == 'admin' else rec.de_tai_id.giang_vien_huong_dan_id.user_id == self.env.user
            elif rec._name == 'quanly.phieuchamdiem':
                rec.ui_reviewer = rec.giang_vien_id.user_id == self.env.user
                rec.ui_reviewer = rec.ui_reviewer and rec.hoi_dong_id.trang_thai == 'dang_cham' and not rec.da_khoa_diem and rec.trang_thai == 'chua_cham'
            elif rec._name in ('quanly.sinhvien', 'quanly.giangvien'):
                rec.ui_owner = rec.user_id == self.env.user
            elif rec._name == 'quanly.hinhanhdetai':
                rec.ui_owner = rec.de_tai_id.sinh_vien_id.user_id == self.env.user
            elif rec._name == 'quanly.tinnhan':
                rec.ui_owner = rec.nguoi_gui_id == self.env.user
                participants = rec.de_tai_id.sinh_vien_id.user_id | rec.de_tai_id.giang_vien_huong_dan_id.user_id
                rec.ui_can_mark_read = self.env.user in participants and not rec.ui_owner and not rec.da_doc
            elif rec._name == 'quanly.thongbao':
                rec.ui_can_mark_read = bool(rec.sudo().nguoi_nhan_ids.filtered(lambda r: r.nguoi_nhan_id == self.env.user and not r.da_doc))
            if rec._name == 'quanly.baocao' and rec.de_tai_id.trang_thai in ('cho_bao_ve', 'da_bao_ve', 'da_luu_chieu'):
                rec.ui_reviewer = False
            if rec._name == 'quanly.baocao' and (rec.trang_thai in ('nhap', 'da_thu_hoi') or not rec.la_ban_moi_nhat):
                rec.ui_reviewer = False
            topic = rec if rec._name == 'quanly.detai' else rec.de_tai_id if rec._name in ('quanly.baocao', 'quanly.phieuchamdiem', 'quanly.hinhanhdetai') else False
            batch = rec if rec._name == 'quanly.dotdoan' else rec.dot_do_an_id if rec._name in ('quanly.dangky', 'quanly.nganhangdetai', 'quanly.dotbaocao', 'quanly.hoidong') else topic.dot_do_an_id if topic else False
            if (batch and batch.trang_thai == 'ket_thuc') or (topic and topic.trang_thai == 'da_luu_chieu'):
                rec.ui_manager = False
                rec.ui_reviewer = False
                rec.ui_owner = False
                rec.ui_supervisor = False
                rec.ui_council_chair = False
