"""Run in odoo shell: verify login form and default app without UI automation.

Changes to user preferences roll back on exit unless the caller commits.
"""
topics = env.ref('quanly_datn.action_detai')
roster = env.ref('quanly_datn.action_dangky_cua_toi')
root_menu = env.ref('quanly_datn.menu_quanly_datn_root')
for group_name in ('group_datn_ban_chu_nhiem', 'group_datn_giang_vien', 'group_datn_sinh_vien'):
    users = env.ref('quanly_datn.' + group_name).users.filtered(lambda u: u.active and not u.share)
    assert users, group_name
    for user in users:
        user.with_user(user)._on_webclient_bootstrap()
        action = roster if user.has_group('quanly_datn.group_datn_sinh_vien') and not user.has_group('quanly_datn.group_datn_ban_chu_nhiem') else topics
        assert user.action_id.id == action.id, user.login
        menus = env['ir.ui.menu'].with_user(user).load_web_menus(False)
        assert root_menu.id in menus, user.login
        print('PASS home app:', user.login)

# Check inheritance itself without requiring an HTTP login/password.
arch = env.ref('web.login')._get_combined_arch()
assert not arch.xpath("//owl-component[@name='web.user_switch']")
forms = arch.xpath("//form[@role='form']")
assert len(forms) == 1 and forms[0].get('t-attf-class') == 'oe_login_form'
assert forms[0].xpath(".//input[@name='password' and @type='password']")
assert forms[0].xpath(".//input[@name='csrf_token']")
print('PASS regular password form, CSRF, and no remembered-user chooser')
