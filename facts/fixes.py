"""Do the fixes that the tool suggests give the right text? Exits 1 if one does not."""
import os, subprocess, sys, tempfile
W = 'caf\u00e9'; d = tempfile.mkdtemp(); open(os.path.join(d, W + '.txt'), 'w').close(); bad = 0
P = 'print("caf\\u00e9")'; J = 'console.log("caf\\u00e9")'
def show(name, want, *a, **k):
    global bad
    try: ok = W in (subprocess.run(*a, capture_output=True, text=True, **k).stdout or '')
    except Exception: ok = False
    bad += want and not ok; print(f'{name:45} {"ok" if ok else "WRONG"}')
show('node, no encoding', False, ['node', '-e', J]); show('node, encoding="utf-8"', True, ['node', '-e', J], encoding='utf-8')
c = [sys.executable, '-c', P]
show('python, no encoding', False, c); show('python, encoding="utf-8" only', False, c, encoding='utf-8')
show('python, encoding="utf-8" and PYTHONUTF8=1', True, c, encoding='utf-8', env=dict(os.environ, PYTHONUTF8='1'))
if os.name == 'nt':
    for n, c in (('cmd', ['cmd', '/c', 'dir', '/b', d]), ('powershell', ['powershell', '-NoProfile', '-Command', f"(Get-ChildItem '{d}').Name"])):
        show(n + ', no encoding', False, c); show(n + ', encoding="utf-8"', False, c, encoding='utf-8'); show(n + ', encoding="oem"', True, c, encoding='oem')
sys.exit(bool(bad))
