#!/usr/bin/env python3
"""
apply_pkg_patch.py — يطبّق ملف .pkgpatch (اللي بتطلّعه أداة تعديل PKG في «وضع الملفات الكبيرة»)
على ملف الـPKG الأصلي، مع التأكد بالـSHA-256 قبل وبعد.

التعديل المباشر على نفس الملف (من غير نسخ جيجات): بيحفظ الأول ملف undo صغير فيه البايتات الأصلية،
وبعدين يكتب التعديل جوه الملف نفسه ويتأكد، ولو حصل أي خطأ بيرجّع الأصلي لوحده.
    python apply_pkg_patch.py --in-place الاصلي.pkg الملف.pkgpatch   # بيعمل الاصلي.pkg.undo
    python apply_pkg_patch.py --undo الاصلي.pkg                      # يرجّع الملف زي ما كان

النسخة الآمنة (الأصلي مش بيتلمس، بيطلّع نسخة جديدة بحجم اللعبة):
    python apply_pkg_patch.py الاصلي.pkg الملف.pkgpatch [الناتج.pkg]
"""
import hashlib, os, shutil, struct, sys

MAGIC = b'PKGPAT01'
UMAGIC = b'PKGUND01'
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


def load_patch(patch):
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
    return length, sha_old, sha_new, recs


def write_regions(path, recs):
    with open(path, 'r+b') as b:
        for start, data in recs:
            b.seek(start)
            b.write(data)
        b.flush()
        os.fsync(b.fileno())


def apply_copy(src, patch, dst):
    length, sha_old, sha_new, recs = load_patch(patch)
    if os.path.abspath(dst) == os.path.abspath(src):
        die('الناتج لازم يكون ملف مختلف عن الأصلي')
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
        write_regions(tmp, recs)
        got, n = sha_head(tmp, length)
        if n != length or got != sha_new:
            die('التحقق بعد التطبيق فشل — الناتج اتمسح')
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    os.replace(tmp, dst)
    print('✓ تمام: %s (%d منطقة اتعدّلت، SHA-256 متطابق)' % (dst, len(recs)))


def load_undo(path):
    with open(path, 'rb') as f:
        hd = f.read(80)
        if len(hd) < 80 or hd[:8] != UMAGIC:
            die('ملف الـundo مش سليم')
        length = struct.unpack_from('>I', hd, 8)[0]
        sha_old, sha_new = hd[12:44], hd[44:76]
        count = struct.unpack_from('>I', hd, 76)[0]
        recs = []
        for _ in range(count):
            r = f.read(8)
            if len(r) < 8:
                die('ملف الـundo ناقص')
            start, ln = struct.unpack('>II', r)
            data = f.read(ln)
            if len(data) != ln:
                die('ملف الـundo ناقص')
            recs.append((start, data))
    return length, sha_old, sha_new, recs


def restore(src, undo):
    length, sha_old, sha_new, recs = load_undo(undo)
    write_regions(src, recs)
    got, n = sha_head(src, length)
    if n != length or got != sha_old:
        die('الاسترجاع ما نجحش بشكل كامل — متحذفش ملف الـundo: ' + undo)
    return length


def apply_in_place(src, patch):
    length, sha_old, sha_new, recs = load_patch(patch)
    undo = src + '.undo'
    if os.path.exists(undo):
        die('فيه ملف undo قديم (%s) — استرجع بيه الأول بـ --undo أو امسحه لو متأكد' % undo)
    if os.path.getsize(src) < length:
        die('الملف الأصلي أصغر من اللي الـpatch متعمل عليه — غالبًا ملف تاني')
    got, _ = sha_head(src, length)
    if got == sha_new:
        die('الملف ده متعدّل بالفعل بنفس الـpatch')
    if got != sha_old:
        die('الملف ده مش هو الأصلي اللي الـpatch اتعمل عليه (الـSHA-256 مش متطابق) — محدّش لمس حاجة')
    # 1) نحفظ البايتات الأصلية الأول (صغيرة) ونتأكد إنها اتكتبت
    tmp = undo + '.tmp'
    with open(src, 'rb') as f, open(tmp, 'wb') as u:
        u.write(UMAGIC + struct.pack('>I', length) + sha_old + sha_new + struct.pack('>I', len(recs)))
        for start, data in recs:
            f.seek(start)
            orig = f.read(len(data))
            u.write(struct.pack('>II', start, len(orig)) + orig)
        u.flush()
        os.fsync(u.fileno())
    os.replace(tmp, undo)
    # 2) نكتب التعديل جوه الملف نفسه ونتأكد، ولو فشل نرجّع
    try:
        write_regions(src, recs)
        got, n = sha_head(src, length)
        if n != length or got != sha_new:
            raise RuntimeError('التحقق بعد التطبيق فشل')
    except BaseException as e:
        print('✗ حصل خطأ (%s) — برجّع الأصلي من ملف الـundo…' % e)
        restore(src, undo)
        os.remove(undo)
        print('✓ الملف رجع زي ما كان')
        sys.exit(1)
    print('✓ تمام: %s اتعدّل مباشرة (%d منطقة، SHA-256 متطابق)' % (src, len(recs)))
    print('  لو عايز ترجّعه: python apply_pkg_patch.py --undo "%s"  (الملف: %s)' % (src, undo))


def undo_cmd(src):
    undo = src + '.undo'
    if not os.path.exists(undo):
        die('مفيش ملف undo جنب الملف ده: ' + undo)
    length, sha_old, sha_new, recs = load_undo(undo)
    got, n = sha_head(src, length)
    if got == sha_old:
        os.remove(undo)
        die('الملف أصلًا زي الأصلي — مسحت ملف الـundo')
    if got != sha_new:
        die('الملف اتغيّر بعد التعديل (مش هو اللي الـundo خاصه بيه) — محدّش لمس حاجة')
    restore(src, undo)
    os.remove(undo)
    print('✓ تمام: %s رجع زي الأصلي (SHA-256 متطابق)' % src)


def main(argv):
    a = argv[1:]
    if len(a) == 3 and a[0] == '--in-place':
        return apply_in_place(a[1], a[2])
    if len(a) == 2 and a[0] == '--undo':
        return undo_cmd(a[1])
    if len(a) in (2, 3) and not a[0].startswith('--'):
        dst = a[2] if len(a) == 3 else os.path.splitext(a[0])[0] + '_new.pkg'
        return apply_copy(a[0], a[1], dst)
    print(__doc__)
    sys.exit(2)


if __name__ == '__main__':
    main(sys.argv)
