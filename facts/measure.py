"""What does each program write to a pipe on this machine? Run on Windows to see why one fix does not fit all."""
import locale, os, subprocess, sys, tempfile
W = 'café 日本語'
d = tempfile.mkdtemp(); env = dict(os.environ, GIT_AUTHOR_NAME='a', GIT_AUTHOR_EMAIL='a@example.com', GIT_COMMITTER_NAME='a', GIT_COMMITTER_EMAIL='a@example.com')
subprocess.run(['git', 'init', '-q', d], check=True)
open(os.path.join(d, 'm'), 'w', encoding='utf-8').write(W)
subprocess.run(['git', '-C', d, 'commit', '-q', '--allow-empty', '-F', os.path.join(d, 'm')], check=True, env=env)
open(os.path.join(d, W + '.txt'), 'w').close()
J = 'process.stdout.write("caf\\u00e9 \\u65e5\\u672c\\u8a9e")'; P = 'print("caf\\u00e9 \\u65e5\\u672c\\u8a9e", end="")'
C = {'git log': ['git', '-C', d, 'log', '-1', '--format=%s'], 'node': ['node', '-e', J], 'python': [sys.executable, '-c', P],
     'python, PYTHONUTF8=1': [sys.executable, '-X', 'utf8', '-c', P]}
if os.name == 'nt': C.update({'cmd dir': ['cmd', '/c', 'dir', '/b', d], 'powershell 5': ['powershell', '-NoProfile', '-Command', f"(Get-ChildItem '{d}' -Filter *.txt).Name"], 'pwsh 7': ['pwsh', '-NoProfile', '-Command', f"(Get-ChildItem '{d}' -Filter *.txt).Name"]})
print('python', sys.version.split()[0], '| locale', locale.getpreferredencoding(False), '| utf8 mode', sys.flags.utf8_mode)
for n, c in C.items():
    raw = subprocess.run(c, capture_output=True).stdout.strip()
    line = [x for x in raw.splitlines() if b'caf' in x]; raw = line[0] if line else raw
    enc = [e for e in ('utf-8', 'cp1252', 'cp932', 'cp437', *(['oem', 'ansi'] if os.name == 'nt' else [])) if (lambda: W in raw.decode(e, 'replace') or 'café' in raw.decode(e, 'replace'))()]
    try: t = subprocess.run(c, capture_output=True, text=True).stdout; r = 'ok' if t and W in t else 'WRONG ' + ascii(t)[:60]
    except Exception as e: r = type(e).__name__
    print(f'{n:22} text=True: {r:75} bytes {raw[:40]!r} readable as {enc}')
