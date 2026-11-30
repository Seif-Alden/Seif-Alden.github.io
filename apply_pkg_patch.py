#!/usr/bin/env python3
"""
apply_pkg_patch.py — يطبّق ملف .pkgpatch (اللي بتطلّعه أداة تعديل PKG في «وضع الملفات الكبيرة»)
على ملف الـPKG الأصلي ويطلّع نسخة معدّلة، مع التأكد بالـSHA-256 قبل وبعد.

الاستخدام:
    python apply_pkg_patch.py الاصلي.pkg الملف.pkgpatch [الناتج.pkg]

لو ما حددتش اسم الناتج بيتسمى <الاصلي>_new.pkg جنب الأصلي. الأصلي مش بيتلمس أبدًا.
"""
import hashlib, os, shutil, struct, sys

MAGIC = b'PKGPAT01'
CHUNK = 8 << 20


def sha_head(path, n):
    h, left = hashlib.sha256(), n
    with open(path, 'rb') as f:
        while left:
            b = f.read(min(CHUNK, left))
            if not b:
                break
            h.update(b)
            left -= len(b)
    return h.digest(), n - left


def die(msg):
    print('✗ ' + msg)
    sys.exit(1)


def main(argv):
    if len(argv) not in (3, 4):
        print(__doc__)
        sys.exit(2)
    src, patch = argv[1], argv[2]
    dst = argv[3] if len(argv) == 4 else os.path.splitext(src)[0] + '_new.pkg'
    if os.path.abspath(dst) == os.path.abspath(src):
        die('الناتج لازم يكون ملف مختلف عن الأصلي')

    with open(patch, 'rb') as f:
        hd = f.read(84)
        if len(hd) < 84 or hd[:8] != MAGIC:
            die('الملف ده مش .pkgpatch من الأداة')
        length = struct.unpack_from('>I', hd, 12)[0]
        sha_old, sha_new = hd[16:48], hd[48:80]
        count = struct.unpack_from('>I', hd, 80)[0]
        recs = []
        for _ in range(count):
            r = f.read(12)
            if len(r) < 12:
                die('ملف الـpatch ناقص')
            hi, start, ln = struct.unpack('>III', r)
            if hi or start + ln > length:
                die('ملف الـpatch فيه مدى غلط')
            data = f.read(ln)
            if len(data) != ln:
                die('ملف الـpatch ناقص')
            recs.append((start, data))
        if f.read(1):
            die('فيه بيانات زيادة آخر ملف الـpatch')

    if os.path.getsize(src) < length:
        die('الملف الأصلي أصغر من اللي الـpatch متعمل عليه — غالبًا ملف تاني')
    got, _ = sha_head(src, length)
    if got != sha_old:
        die('الملف ده مش هو الأصلي اللي الـpatch اتعمل عليه (الـSHA-256 مش متطابق) — محدّش لمس حاجة')

    need = os.path.getsize(src)
    free = shutil.disk_usage(os.path.dirname(os.path.abspath(dst)) or '.').free
    if free < need + (64 << 20):
        die('المساحة الفاضية مش كفاية: محتاج %.1f GB' % (need / 2**30))

    tmp = dst + '.part'
    try:
        print('بنسخ الأصلي… (%.1f GB)' % (need / 2**30))
        with open(src, 'rb') as a, open(tmp, 'wb') as b:
            shutil.copyfileobj(a, b, CHUNK)
        with open(tmp, 'r+b') as b:
            for start, data in recs:
                b.seek(start)
                b.write(data)
        got, n = sha_head(tmp, length)
        if n != length or got != sha_new:
            die('التحقق بعد التطبيق فشل — الناتج اتمسح')
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    os.replace(tmp, dst)
    print('✓ تمام: %s (%d منطقة اتعدّلت، SHA-256 متطابق)' % (dst, len(recs)))


if __name__ == '__main__':
    main(sys.argv)
