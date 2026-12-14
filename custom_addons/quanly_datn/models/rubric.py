from odoo import fields, _
from odoo.exceptions import UserError


STAFF = 'quanly_datn.group_datn_giang_vien'
REVIEW = ('pb_moi', 'pb_ky_nang', 'pb_san_pham', 'pb_cong_cu', 'pb_bo_cuc', 'pb_hinh_thuc')
COUNCIL = ('hd_moi', 'hd_ky_nang', 'hd_san_pham', 'hd_cong_cu', 'hd_noi_dung', 'hd_trinh_bay', 'hd_tra_loi')


def criterion(label, maximum, **kwargs):
    # Tenths are integer keys encoded as strings. No selection differs from '0'.
    return fields.Selection([(str(i), f'{i / 10:.1f}') for i in range(10 * maximum + 1)],
                            string=f'{label} (≤ {maximum})', copy=False, **kwargs)


def score(record, rubric):
    if any(not record[key] for key in rubric):
        raise UserError(_('Chọn điểm từng tiêu chí, kể cả khi cho 0 điểm.'))
    return sum(int(record[key]) for key in rubric) / 10
