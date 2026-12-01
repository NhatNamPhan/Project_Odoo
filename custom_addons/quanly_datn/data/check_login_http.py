"""Check the public login page over HTTP; no credentials or browser automation."""
import sys
from http.cookiejar import CookieJar
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, build_opener

from lxml import html

database = sys.argv[1] if len(sys.argv) > 1 else 'datn_db'
port = int(sys.argv[2]) if len(sys.argv) > 2 else 8069
opener = build_opener(HTTPCookieProcessor(CookieJar()))
with opener.open(f'http://127.0.0.1:{port}/web/login?' + urlencode({'db': database}), timeout=20) as response:
    assert response.status == 200
    page = html.fromstring(response.read())
form = page.xpath("//form[contains(concat(' ', normalize-space(@class), ' '), ' oe_login_form ')]")
assert len(form) == 1
assert 'd-none' not in form[0].get('class', '').split()
assert not page.xpath("//owl-component[@name='web.user_switch']")
assert form[0].xpath(".//input[@name='login' and contains(@placeholder, 'Mã sinh viên')]")
assert form[0].xpath(".//input[@name='password' and @type='password']")
assert form[0].xpath(".//input[@name='csrf_token' and string-length(@value)>0]")
print('PASS HTTP 200: visible login/password form, CSRF token, no user chooser')
