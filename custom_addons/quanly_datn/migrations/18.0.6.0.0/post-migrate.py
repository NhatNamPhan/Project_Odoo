from pathlib import Path
from odoo import api, SUPERUSER_ID
from odoo.addons.quanly_datn.erd import PROJECTIONS, _install_projection


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    env.flush_all()
    cr.execute(Path(__file__).resolve().parents[2].joinpath('sql/review.sql').read_text(encoding='utf-8'))
    for name in ('NGUOIDUNG','DOANHNGHIEP','HOIDONG','DETAI','HOIDONGGIANGVIEN','PHIEUCHAMDIEM','PHIEUPHANBIEN'):
        _install_projection(cr, name, PROJECTIONS[name])
    # Keep already finalized marks. Unmarked students in scheduled councils
    # need real assignments and empty sheets, never a copied report mark.
    for council in env['quanly.hoidong'].search([('trang_thai','in',['da_chot_lich','dang_cham'])]):
        pending = council.de_tai_ids.filtered(lambda t: t.trang_thai=='cho_bao_ve' and not t.da_khoa_diem).sorted('id')
        if not pending:
            continue
        council._check_council_composition()
        reviewers = council.thanh_vien_ids.giang_vien_id.sorted('ma_gv')
        for i, topic in enumerate(pending):
            cr.execute("UPDATE detai SET gvpb_id=%s WHERE id=%s", (reviewers[i % len(reviewers)].id,topic.id))
        pending.invalidate_recordset(['gvpb_id'])
        council._validate_review(final=True)
        if council.trang_thai == 'dang_cham':
            pending._create_reviews()
    env.flush_all()
