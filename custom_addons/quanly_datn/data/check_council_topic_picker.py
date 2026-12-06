"""Select existing eligible theses into a draft council. Copy only; no commit."""
from lxml import etree
from odoo.exceptions import AccessError, UserError

assert env.cr.dbname!='datn_db', 'Use a disposable copy.'
admin=env.ref('base.user_admin')
Council=env['quanly.hoidong'].with_user(admin)
Wizard=env['quanly.chon.detai.hoidong'].with_user(admin)
council=Council.search([('ma_hoi_dong','=','HD-2026-0010')],limit=1)
assert council and council.trang_thai=='du_thao' and not council.de_tai_ids
topics=env['quanly.detai'].with_user(admin).search(council._eligible_topic_domain())
assert len(topics)==2
before={t.id:(t.ma_de_tai,t.ten_de_tai,t.sinh_vien_id.id,t.giang_vien_huong_dan_id.id,t.trang_thai,t.diem_gvhd,len(t.bao_cao_ids)) for t in topics}
topic_count=env['quanly.detai'].search_count([])


def denied(error,fn):
    try:
        with env.cr.savepoint():
            fn()
    except error:
        return
    raise AssertionError('Expected '+error.__name__)


def picker(target,selected):
    return Wizard.create({'hoi_dong_id':target.id,'de_tai_ids':[(6,0,selected.ids)]})


action=council.action_chon_de_tai()
assert action['target']=='new' and action['res_model']==Wizard._name and action['context']['default_hoi_dong_id']==council.id
wizard=picker(council,topics)
assert wizard.de_tai_hop_le_ids==topics
tree=etree.fromstring(council.get_view(env.ref('quanly_datn.view_hoidong_form').id,'form')['arch'])
assert tree.xpath('.//button[@name="action_chon_de_tai"]')
assert tree.xpath('.//field[@name="de_tai_ids"]')[0].get('readonly')=='1'
form=etree.fromstring(Wizard.get_view(action['views'][0][0],'form')['arch'])
assert form.xpath('.//field[@name="de_tai_ids" and @widget="many2many_tags"]')
for user in (topics[0].sinh_vien_id.user_id,topics[0].giang_vien_huong_dan_id.user_id):
    denied(AccessError,lambda:council.with_user(user).action_chon_de_tai())
    denied(AccessError,lambda:Wizard.with_user(user).create({'hoi_dong_id':council.id,'de_tai_ids':[(6,0,topics.ids)]}))

other_major=env['quanly.chuyennganh'].search([('id','!=',council.chuyen_nganh_id.id)],limit=1)
other=Council.create({'ten_hoi_dong':'Picker wrong major','dot_do_an_id':council.dot_do_an_id.id,
    'chuyen_nganh_id':other_major.id,'thoi_gian_bao_ve':council.thoi_gian_bao_ve,'dia_diem':'Test room'})
denied(UserError,lambda:picker(other,topics[:1]).action_them())
wrong_batch=env['quanly.detai'].with_user(admin).search([('dot_do_an_id','!=',council.dot_do_an_id.id)],limit=1)
denied(UserError,lambda:picker(council,topics[:1]|wrong_batch).action_them())
assert not topics.mapped('hoi_dong_id'), 'No partial assignment on an invalid selection'

other.write({'chuyen_nganh_id':council.chuyen_nganh_id.id})
picker(other,topics[:1]).action_them()
denied(UserError,wizard.action_them)
assert topics[0].hoi_dong_id==other and not topics[1].hoi_dong_id
topics[:1].write({'hoi_dong_id':False})
result=wizard.action_them()
assert result['type']=='ir.actions.act_window_close' and council.de_tai_ids==topics
assert env['quanly.detai'].search_count([])==topic_count
assert all(before[t.id]==(t.ma_de_tai,t.ten_de_tai,t.sinh_vien_id.id,t.giang_vien_huong_dan_id.id,t.trang_thai,t.diem_gvhd,len(t.bao_cao_ids)) for t in topics)
council.action_chot_lich()
denied(UserError,council.action_chon_de_tai)
denied(UserError,wizard.action_them)
print('PASS: picker selects two existing eligible theses, preserves academic data and hides create-new flow')
print('PASS: wrong major/batch, stale assignment, partial selection, student/GV access and locked council rejected')
