"""Do the suggested encodings give the right text? Run on Windows with different console code pages. Exits 1 if one does not."""
import ctypes, os, subprocess, sys, tempfile

def console_encoding():
    k = ctypes.windll.kernel32
    return f"cp{k.GetConsoleOutputCP() or k.GetOEMCP()}"

page = ctypes.windll.kernel32.GetConsoleOutputCP(); bad = 0
def show(name, want, W, cmd, **k):
    global bad
    try: ok = W in (subprocess.run(cmd, capture_output=True, text=True, **k).stdout or '')
    except Exception: ok = False
    bad += want and not ok; print(f'{name:50} {"ok" if ok else "WRONG"}')
print('python', sys.version.split()[0], 'console code page', page)
for W in ('caf\u00e9', '\u65e5\u672c\u8a9e'):
    d = tempfile.mkdtemp(); f = os.path.join(d, W + '.txt'); open(f, 'w').write('x'); e = W.encode('unicode_escape').decode(); J = f'console.log("{e}")'; P = f'print("{e}")'; latin = W.isascii() or W[0] == 'c'
    print('--', ascii(W))
    show('utf-8    node, no encoding', False, W, ['node', '-e', J]); show('utf-8    node, encoding="utf-8"', True, W, ['node', '-e', J], encoding='utf-8')
    fits = True
    try: W.encode(console_encoding())
    except UnicodeEncodeError: fits = False      # this console code page has no such character: nothing can bring it back
    for n, c in (('cmd', ['cmd', '/c', 'dir', '/b', d]), ('powershell', ['powershell', '-NoProfile', '-Command', f"(Get-ChildItem '{d}').Name"]), ('where', ['where', d + ':*.txt'])):
        show(f'console  {n}, no encoding', False, W, c); show(f'console  {n}, encoding=console_encoding()', fits, W, c, encoding=console_encoding())
    show('oem      icacls, no encoding', False, W, ['icacls', f]); show('oem      icacls, encoding="oem"', latin, W, ['icacls', f], encoding='oem')
    show('ansi     attrib, no encoding', False, W, ['attrib', f]); show('ansi     attrib, encoding="locale"', latin, W, ['attrib', f], encoding='locale')
    if W.isascii() or 'caf' in W: show('ansi     tree, encoding="locale"', True, W, ['tree', d, '/f'], encoding='locale')
    show('python   no encoding', False, W, [sys.executable, '-c', P]); show('python   encoding="utf-8" alone', False, W, [sys.executable, '-c', P], encoding='utf-8')
    show('python   encoding="utf-8" and PYTHONUTF8=1', True, W, [sys.executable, '-c', P], encoding='utf-8', env=dict(os.environ, PYTHONUTF8='1'))
show('utf-16   wsl --help, no encoding', False, 'indows', ['wsl', '--help']); show('utf-16   wsl --help, encoding="utf-16-le"', True, 'indows', ['wsl', '--help'], encoding='utf-16-le')
sys.exit(bool(bad))
