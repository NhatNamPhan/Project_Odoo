"""Keep historical registrations. Never guess how to merge conflicting terms."""


def migrate(cr, version):
    cr.execute("SELECT nien_khoa, hoc_ky FROM dotdoan GROUP BY 1,2 HAVING count(*)>1")
    duplicates = cr.fetchall()
    if duplicates:
        raise ValueError(f'Cần xử lý các đợt trùng năm học và học kỳ trước khi nâng cấp: {duplicates}')
    cr.execute("""
        ALTER TABLE dangky ADD COLUMN ma_hoc_phan varchar;
        ALTER TABLE dangky DISABLE TRIGGER datnerd;
        UPDATE dangky r SET ma_hoc_phan=b.ma_hoc_phan FROM dotdoan b WHERE b.id=r.dot_do_an_id;
        ALTER TABLE dangky ENABLE TRIGGER datnerd;
        ALTER TABLE dangky ALTER COLUMN ma_hoc_phan SET NOT NULL;
        ALTER TABLE dotdoan ADD COLUMN quota_delta int DEFAULT 2;
        ALTER TABLE giangviendotdoan ADD COLUMN quota_min int DEFAULT 0;
        CREATE TABLE erd."HOCPHAN" (
    "maHocPhan" VARCHAR CONSTRAINT "pkHOCPHAN" PRIMARY KEY,
    "heDaoTao" VARCHAR NOT NULL,
    "soTinChi" INTEGER NOT NULL
);
INSERT INTO erd."HOCPHAN" VALUES ('5505141', 'Cử nhân', 10), ('5505323', 'Kỹ sư', 12);
        ALTER TABLE erd."DANGKY" ADD COLUMN "maHocPhan" VARCHAR CONSTRAINT "fkDANGKYmaHocPhan" REFERENCES erd."HOCPHAN" ("maHocPhan");
        ALTER TABLE erd."DOTDOAN" ADD COLUMN "chenhLech" int NOT NULL DEFAULT 2,
            ADD CONSTRAINT "uqDotHocKy" UNIQUE ("nienKhoa","hocKy");
        ALTER TABLE erd."GIANGVIENDOTDOAN" ADD COLUMN "toiThieu" int NOT NULL DEFAULT 0;
        ALTER TABLE erd."NGANHANGDETAI" ADD COLUMN "maGVMongMuon" varchar CONSTRAINT "fkDeXuatMongMuon"
            REFERENCES erd."GIANGVIEN" ("maGV") ON UPDATE CASCADE DEFERRABLE INITIALLY DEFERRED;
        ALTER TYPE erd."TrangThaiDeXuat" RENAME VALUE 'Đã duyệt' TO 'Còn trống';
    """)
