"""Which bytes does each program write for the é of an argument it does not understand? Run on Windows."""
import json, os, shutil, subprocess, sys, tempfile
for k in [k for k in os.environ if k.startswith('PYTHON')]: del os.environ[k]      # aws and az are Python programs
sys.stdout.reconfigure(encoding='utf-8'); print('Windows', sys.getwindowsversion())
W = 'café'; d = tempfile.mkdtemp(); f = os.path.join(d, W + '.txt'); open(f, 'w').close(); u = os.path.join(d, 'u.txt'); open(u, 'wb').write(('x ' + W).encode()); m = os.path.join(d, 'none-' + W)
C = {'git': ['checkout', W], 'gh': [W], 'node': [m], 'deno': [W], 'cargo': [W], 'rustc': [m], 'go': [W], 'gofmt': [m], 'rg': ['x', m], 'fd': ['x', m], 'jq': ['.', m], 'docker': [W], 'kubectl': [W],
     'helm': [W], 'terraform': [W], 'uv': [W], 'ruff': [W], 'ffprobe': [m], 'ffmpeg': ['-i', m], 'pandoc': [m], 'openssl': [W], 'curl': ['-sS', 'file:///' + m], 'aws': [W], 'az': [W], 'java': [W],
     'cmd type': ['/c', 'type', u], 'findstr text': ['x', u], 'cmd': ['/c', 'dir', '/b', d], 'powershell': ['-NoProfile', '-Command', f"(Get-ChildItem '{d}').Name"], 'pwsh': ['-NoProfile', '-Command', f"(Get-ChildItem '{d}').Name"],
     'tasklist': ['/' + W], 'taskkill': ['/IM', W], 'reg': ['query', 'HKCU\\' + W], 'reg add': ['add', 'HKCU\\Software\\' + W, '/f'], 'reg read': ['query', 'HKCU\\Software', '/f', W, '/k'], 'sc': [W], 'net': ['user', W], 'icacls': [f], 'attrib': [f], 'where': [d + ':*.txt'], 'whoami': ['/' + W], 'netsh': [W],
     'schtasks': ['/query', '/tn', W], 'systeminfo': ['/' + W], 'ipconfig': ['/' + W], 'fsutil': [W], 'certutil': ['-hashfile', f], 'robocopy': [d, m, '/L'], 'tree': [d, '/f'], 'findstr': ['/m', 'x', m], 'fc': [f, m], 'wsl': ['--' + W]}
for n, a in C.items():
    p = shutil.which(n.split()[0])
    if not p: print(f'{n:13} not installed'); continue
    try: r = subprocess.run([p, *a], capture_output=True, timeout=20, stdin=subprocess.DEVNULL); b = r.stdout + r.stderr
    except Exception as e: print(f'{n:13} {type(e).__name__}'); continue
    k = [t for t, x in (('utf-8', b'caf\xc3\xa9'), ('oem437', b'caf\x82'), ('cp1252', b'caf\xe9'), ('utf-16', W.encode('utf-16-le')), ('no accent', b'cafe'), ('utf-16 text', b'\0e\0')) if x in b]
    print(f'{n:13} {",".join(k) or "not shown"}   {os.path.splitext(p)[1]}  {b[:50]!r}' + ('' if k else ' ...'))
