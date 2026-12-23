def migrate(cr, version):
    # The obsolete first-login marker never contained a credential.
    cr.execute("ALTER TABLE public.res_users DROP COLUMN IF EXISTS datn_initial_password")
