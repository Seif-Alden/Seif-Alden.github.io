# اختبار apply_pkg_patch.py: نسخة، تعديل مباشر، undo، رفض الملف الغلط، واسترجاع تلقائي لو التحقق فشل
import hashlib, os, struct, subprocess, sys, tempfile
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'apply_pkg_patch.py')
def run(*a): return subprocess.run([sys.executable, S, *a], capture_output=True, text=True)
def mkpatch(path, orig, length, regions, break_sha=False):
    new = bytearray(orig[:length])
    for st, d in regions: new[st:st + len(d)] = d
    sha_old, sha_new = hashlib.sha256(orig[:length]).digest(), bytearray(hashlib.sha256(bytes(new)).digest())
    if break_sha: sha_new[0] ^= 255
    b = b'PKGPAT01' + struct.pack('>I', 1) + struct.pack('>I', length) + sha_old + bytes(sha_new) + struct.pack('>I', len(regions))
    for st, d in regions: b += struct.pack('>III', 0, st, len(d)) + d
    open(path, 'wb').write(b); return bytes(new)
ok = True
def check(name, cond):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + name)
with tempfile.TemporaryDirectory() as t:
    p = lambda n: os.path.join(t, n)
    orig = os.urandom(3 << 20) + b'tail' * 1000; length = 2 << 20
    open(p('o.pkg'), 'wb').write(orig)
    regs = [(10, b'A' * 100), (5000, b'B' * 300), (length - 50, b'C' * 50)]
    expect = mkpatch(p('g.pkgpatch'), orig, length, regs) + orig[length:]
    r = run(p('o.pkg'), p('g.pkgpatch'), p('c.pkg')); check('copy mode', r.returncode == 0 and open(p('c.pkg'), 'rb').read() == expect and open(p('o.pkg'), 'rb').read() == orig)
    open(p('w.pkg'), 'wb').write(orig)
    r = run('--in-place', p('w.pkg'), p('g.pkgpatch')); check('in-place', r.returncode == 0 and open(p('w.pkg'), 'rb').read() == expect and os.path.exists(p('w.pkg.undo')))
    check('second apply refused', run('--in-place', p('w.pkg'), p('g.pkgpatch')).returncode != 0)
    r = run('--undo', p('w.pkg')); check('undo restores original', r.returncode == 0 and open(p('w.pkg'), 'rb').read() == orig and not os.path.exists(p('w.pkg.undo')))
    open(p('x.pkg'), 'wb').write(os.urandom(3 << 20)); x = open(p('x.pkg'), 'rb').read()
    r = run('--in-place', p('x.pkg'), p('g.pkgpatch')); check('wrong file refused and untouched', r.returncode != 0 and open(p('x.pkg'), 'rb').read() == x)
    mkpatch(p('bad.pkgpatch'), orig, length, regs, break_sha=True); open(p('f.pkg'), 'wb').write(orig)
    r = run('--in-place', p('f.pkg'), p('bad.pkgpatch')); check('verify failure -> auto restore', r.returncode != 0 and open(p('f.pkg'), 'rb').read() == orig and not os.path.exists(p('f.pkg.undo')))
    open(p('m.pkg'), 'wb').write(orig); run('--in-place', p('m.pkg'), p('g.pkgpatch'))
    d = bytearray(open(p('m.pkg'), 'rb').read()); d[300] ^= 1; open(p('m.pkg'), 'wb').write(d)
    check('undo refused if file changed since', run('--undo', p('m.pkg')).returncode != 0 and os.path.exists(p('m.pkg.undo')))
sys.exit(0 if ok else 1)
