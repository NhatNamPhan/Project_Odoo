"""Resolve actors in the comprehensive fixture, with legacy sample fallback."""

LOGINS = {'student':'23115053100009', 'other_student':'23115053100020',
          'teacher':'GV003', 'council':'GV001', 'second':'GV002', 'outsider':'GV005'}


def actor_code(env, key):
    if env.ref('quanly_datn_test.batch_progress', raise_if_not_found=False):
        return LOGINS[key]
    return {'student':'22115053122323','other_student':'22115053122301',
            'teacher':'GV01','council':'GV03','second':'GV02','outsider':'GV04'}[key]
