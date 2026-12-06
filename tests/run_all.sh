#!/usr/bin/env bash
# من فولدر المشروع:  bash tests/run_all.sh   (محتاج: npm i playwright && npx playwright install chromium)
set -u; cd "$(dirname "$0")/.."; F=tests/fixtures; mkdir -p $F; fail=0
python3 - <<'PY'
import sys, shutil; sys.path.insert(0,'tests')
from mkpkg import build, png
F='tests/fixtures/'
build(F+'good.pkg'); build(F+'prebroken.pkg', bad_entry_id=0x403)
shutil.copy(F+'good.pkg',F+'alpha.pkg'); shutil.copy(F+'good.pkg',F+'beta.pkg')
open(F+'new_icon.png','wb').write(png(300,300,lambda x,y:(x*255//300,200,y*255//300)))
open(F+'new_bg.png','wb').write(png(640,360,lambda x,y:(255-x*255//640,y*255//360,90)))
open(F+'alpha_icon.png','wb').write(png(256,256,lambda x,y:(200,30,30))); open(F+'beta_icon.png','wb').write(png(256,256,lambda x,y:(30,30,200)))
open(F+'logo.png','wb').write(png(100,100,lambda x,y:(255,255,255)))
open(F+'titles.csv','w',encoding='utf-8').write('alpha.pkg,Title Alpha\nbeta,عنوان بيتا\n')
PY
t(){ echo "── $1"; shift; "$@" || { echo "   ✗ FAILED"; fail=1; }; }
t "تعديل عادي على ملف سليم"            node tests/run.js index.html $F/good.pkg $F/out_good.pkg
t "تحقق مستقل (Python) من الناتج"       python3 tests/verify.py $F/good.pkg $F/out_good.pkg
t "ملف فيه hash مكسور من الأصل"         node tests/run.js index.html $F/prebroken.pkg $F/out_pre.pkg
t "تحقق مستقل: ما زوّدش أي غلط جديد"    python3 tests/verify.py $F/prebroken.pkg $F/out_pre.pkg
t "وضع الملفات الكبيرة (patch)"          node tests/run.js index.html $F/good.pkg $F/good.pkgpatch patch
t "تطبيق الـpatch بسكربت بايثون"         python3 apply_pkg_patch.py $F/good.pkg $F/good.pkgpatch $F/applied.pkg
t "ناتج الـpatch = ناتج الوضع العادي"    cmp $F/applied.pkg $F/out_good.pkg
t "الـpatch لازم يترفض على ملف غلط"      bash -c "! python3 apply_pkg_patch.py $F/prebroken.pkg $F/good.pkgpatch $F/x.pkg >/dev/null"
t "سكربت الـpatch: نسخة/مباشر/undo/استرجاع"  python3 tests/test_apply_patch.py
t "دفعة + CSV + لوجو + معاينة + JSON"    node tests/features.js
t "فحص نتايج الدفعة"                     python3 tests/check_features.py
[ $fail = 0 ] && echo "✅ كل الاختبارات نجحت" || { echo "❌ فيه اختبار فشل"; exit 1; }
