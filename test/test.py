import json, os, re, shutil, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(H, '..', 'subprocess_encoding.py'); S = os.path.join(H, 'sample.py'); bad = 0
def run(*a): r = subprocess.run([sys.executable, '-X', 'utf8', T, *a], capture_output=True, encoding='utf-8'); return r.returncode, r.stdout
def check(name, ok, *more):
    global bad; bad += not ok; print('ok ' if ok else 'NG ', name, *(more if not ok else ()))
R = '(?:utf-8|console|python|unknown|oem|ansi|utf-16)'
src = open(S, encoding='utf-8').read(); want = []
for i, l in enumerate(src.split('\n'), 1):
    m = re.search(r'# (?:line (\d+) )?((?:%s ?)+)$' % R, l)
    if m: want += [(int(m.group(1) or i), r) for r in m.group(2).split()]
c, o = run('--json', '--tests', S); got = [(x['line'], x['writes']) for x in json.loads(o)['findings']]
check('finds exactly the marked calls', sorted(got) == sorted(want) and c == 1, set(got) ^ set(want))
d = tempfile.mkdtemp()
for name, data in (('crlf', src.replace('\n', '\r\n').encode()), ('bom', b'\xef\xbb\xbf' + src.encode()), ('cp932', ('# coding: cp932\n' + src).encode('cp932')), ('cr and form feed', ('\x0c' + src).replace('\n', '\r').encode())):
    p = os.path.join(d, 'y.py'); open(p, 'wb').write(data)
    check(name, len(json.loads(run('--json', '--tests', p)[1])['findings']) == len(want))
p = os.path.join(d, 'x.py'); open(p, 'w').write('import subprocess\ndef x(:\n'); check('syntax error: exit 2 and listed', run(p)[0] == 2 and 'NOT CHECKED' in run(p)[1])
open(p, 'w').write('import subprocess\nsubprocess.run(x, capture_output=True, text=True)\n'); check('unknown program: exit 0, counted', run(p)[0] == 0 and '1 more' in run(p)[1] and run('--all', p)[0] == 1)
check('usage error', run('nothing-here')[0] == 2); shutil.rmtree(d); sys.exit(bool(bad))
