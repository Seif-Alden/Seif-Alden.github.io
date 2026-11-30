import io, json, sys; sys.path.insert(0, 'tests')
import verify; from PIL import Image
ok = True
def chk(c, m):
    global ok; print(('PASS ' if c else 'FAIL ') + m); ok &= bool(c)
for n, title, col in [('alpha', 'Title Alpha', (200, 30, 30)), ('beta', 'عنوان بيتا', (30, 30, 200))]:
    b = open(f'tests/fixtures/feat_{n}.pkg', 'rb').read(); k = verify.parse(b)
    chk(all(verify.checks(b, k).values()), n + ': كل الـhashes سليمة')
    e = [e for e in k['es'] if e['name'] == 'param.sfo'][0]; chk(title.encode() in b[e['off']:e['off'] + e['size']], n + ': الاسم من الـCSV')
    e = [e for e in k['es'] if e['name'] == 'icon0.png'][0]; im = Image.open(io.BytesIO(b[e['off']:e['off'] + e['size']])).convert('RGB')
    chk(max(abs(a - c) for a, c in zip(im.getpixel((10, 10)), col)) < 3, n + ': الأيقونة بتاعته هو (مش التانية)')
    chk(im.getpixel((235, 235)) == (255, 255, 255), n + ': اللوجو ظاهر تحت يمين')
j = json.load(open('tests/fixtures/good.json')); chk(j['param_sfo'].get('TITLE') and j['hashes_ok'], 'JSON: بيانات اللعبة اتصدّرت')
sys.exit(0 if ok else 1)
