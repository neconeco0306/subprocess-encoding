#!/usr/bin/env python3
"""subprocess-encoding: find Python subprocess calls that read text without saying which encoding.

  python3 subprocess_encoding.py PATH ...        exit 1 if something is found, 2 on a usage error or an unread file
  python3 subprocess_encoding.py --fix PATH      add encoding="utf-8" where the program is known to write UTF-8
  python3 subprocess_encoding.py --all PATH      also list calls to Python and to programs that it does not know
  python3 subprocess_encoding.py --json PATH     always lists all
  python3 subprocess_encoding.py --tests PATH    also read tests
Reads the code only. Runs nothing. Ignore a call with a comment on its first line: subprocess-encoding-ok
"""
import ast, json, os, re, sys, tokenize
__version__ = '0.1.0'
SKIP = {'node_modules', '.git', 'dist', 'build', 'vendor', 'third_party', '__pycache__', '.venv', 'venv', 'site-packages', '.tox', '.nox'}
TEST = re.compile(r'(^|[/_.-])(tests?|conftest|fixtures?)([/_.-]|$)', re.I)
UTF8 = set('git gh glab node npm npx pnpm yarn bun deno cargo rustc go gofmt rg fd jq docker podman kubectl helm terraform uv ruff black ffprobe ffmpeg pandoc claude codex gemini'.split())
WINDOWS = set('cmd powershell pwsh tasklist taskkill wmic systeminfo netsh ipconfig reg sc schtasks icacls where net netstat query driverquery whoami ver chcp fsutil'.split())
PYTHON = re.compile(r'^(python[\d.]*|pythonw|py|pip[\d.]*|pytest)$')
FUNCS = {'run', 'Popen', 'check_output', 'call', 'check_call', 'getoutput', 'getstatusoutput'}
SAY = {
    'utf8-program': 'This program writes UTF-8. On Windows, Python 3.14 and older read it with the ANSI code page. Add encoding="utf-8".',
    'windows-program': 'This program writes in the console code page. Python 3.15 reads it as UTF-8 and can lose the whole output. Add encoding="oem".',
    'python-child': 'With the same Python this works for the characters of the ANSI code page. For all characters add encoding="utf-8" AND set PYTHONUTF8=1 in env for the child. encoding alone breaks it on Windows with Python 3.14 and older.',
    'unknown-program': 'The encoding depends on the machine and the Python version. Add the encoding that this program writes.',
}

def program(node, names):
    """The name of the program in the first argument, or ''"""
    for _ in range(4):
        if isinstance(node, ast.Name) and node.id in names: node = names[node.id]
        elif isinstance(node, (ast.List, ast.Tuple)) and node.elts: node = node.elts[0]
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add): node = node.left
        elif isinstance(node, ast.Call) and node.args and isinstance(node.func, ast.Attribute) and node.func.attr == 'which': node = node.args[0]
        else: break
    if isinstance(node, ast.Attribute) and node.attr == 'executable': return 'python'
    if isinstance(node, ast.JoinedStr) and node.values: node = node.values[0]
    if not (isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.strip()): return ''
    word = node.value.split()[0].strip('"\'')
    return re.sub(r'\.(exe|cmd|bat)$', '', re.split(r'[\\/]', word)[-1].lower())

def ascii_only(node, p):
    """program --version, git rev-parse HEAD: there is nothing to break"""
    w = [e.value for e in getattr(node, 'elts', []) if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    if '--version' in w: return True
    return p == 'git' and ('merge-base' in w or 'rev-list' in w and '--count' in w or 'rev-parse' in w and 'HEAD' in w and '--abbrev-ref' not in w)

def scan(src):
    """[(line, rule, program, call)]"""
    if 'subprocess' not in src: return []
    tree = ast.parse(src); mods = set(); funcs = {}; out = []; lines = src.split('\n')
    for n in ast.walk(tree):
        if isinstance(n, ast.Import): mods |= {a.asname or a.name for a in n.names if a.name == 'subprocess'}
        elif isinstance(n, ast.ImportFrom) and n.module == 'subprocess': funcs.update({a.asname or a.name: a.name for a in n.names})
    pipes = lambda v: isinstance(v, ast.Attribute) and v.attr == 'PIPE' or isinstance(v, ast.Name) and funcs.get(v.id) == 'PIPE'
    true = lambda v: isinstance(v, ast.Constant) and v.value is True
    def visit(scope, names):
        """Variables are looked up in the function that uses them, then outside it. Set twice: unknown."""
        body = []; todo = list(ast.iter_child_nodes(scope)); inner = []
        while todo:
            n = todo.pop(0)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)): inner.append(n); todo += getattr(n, 'decorator_list', []); continue
            body.append(n); todo += ast.iter_child_nodes(n)
        own = {}
        for n in body:
            t = n.targets[0] if isinstance(n, ast.Assign) and len(n.targets) == 1 else n.target if isinstance(n, ast.AnnAssign) and n.value else None
            if isinstance(t, ast.Name): own[t.id] = None if t.id in own else n.value
        args = getattr(scope, 'args', None)
        hidden = {a.arg for a in args.args + args.kwonlyargs + args.posonlyargs} if args else set()
        names = {k: v for k, v in {**{k: v for k, v in names.items() if k not in hidden}, **own}.items() if v is not None}
        for n in body:
            if isinstance(n, ast.Call): check(n, names)
        for f in inner: visit(f, names)
    def check(n, names):
        f = n.func
        name = f.attr if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id in mods else funcs.get(f.id) if isinstance(f, ast.Name) else None
        if name not in FUNCS: return
        k = {a.arg: a.value for a in n.keywords}
        if 'encoding' in k and not (isinstance(k['encoding'], ast.Constant) and k['encoding'].value is None) or None in k: return   # **kwargs can hold it
        if name not in ('getoutput', 'getstatusoutput'):
            if not (true(k.get('text')) or true(k.get('universal_newlines')) or 'errors' in k): return
            # without a pipe there is no text to decode
            if not (name == 'check_output' or true(k.get('capture_output')) or 'input' in k or any(pipes(k.get(a)) for a in ('stdout', 'stderr', 'stdin'))): return
        if 'subprocess-encoding-ok' in lines[n.lineno - 1]: return
        first = n.args[0] if n.args else k.get('args'); p = program(first, names) if first is not None else ''
        if ascii_only(names.get(first.id) if isinstance(first, ast.Name) else first, p): return
        rule = 'utf8-program' if p in UTF8 else 'windows-program' if p in WINDOWS else 'python-child' if PYTHON.match(p) else 'unknown-program'
        # a shell line can join several programs
        if rule == 'utf8-program' and (name.startswith('get') or 'shell' in k and not (isinstance(k['shell'], ast.Constant) and not k['shell'].value)): rule = 'unknown-program'
        out.append((n.lineno, rule, p, n))
    visit(tree, {})
    return sorted(out, key=lambda x: x[0])

def fix(raw, found, enc):
    """Add encoding="utf-8" after the text argument. Works on bytes: ast columns are UTF-8 byte offsets."""
    b = raw.decode(enc).encode('utf-8'); start = [0]
    for l in b.splitlines(True) if b'\x0c' not in b else [x + b'\n' for x in b.split(b'\n')]: start.append(start[-1] + len(l))
    for line, rule, p, n in sorted(found, key=lambda x: (-x[3].lineno, -x[3].col_offset)):
        if rule != 'utf8-program': continue
        a = next((k for k in n.keywords if k.arg in ('text', 'universal_newlines', 'errors')), None)
        old = next((k for k in n.keywords if k.arg == 'encoding'), None)
        if old: v = old.value; at = start[v.lineno - 1] + v.col_offset; b = b[:at] + b'"utf-8"' + b[at + 4:]
        else: at = start[a.value.end_lineno - 1] + a.value.end_col_offset; b = b[:at] + b', encoding="utf-8"' + b[at:]
    ast.parse(b.decode('utf-8'))
    return b.decode('utf-8').encode(enc)

def files(paths, tests):
    for p in paths:
        if os.path.isfile(p): yield p; continue
        for d, ds, fs in os.walk(p):
            ds[:] = sorted(x for x in ds if x not in SKIP and (tests or not TEST.search(x)))
            for f in sorted(fs):
                if f.endswith('.py') and (tests or not TEST.search(f)): yield os.path.join(d, f)

def main(a):
    if not a or '-h' in a or '--help' in a: print(__doc__); return 0 if a else 2
    if '--version' in a: print(__version__); return 0
    flags = {x for x in a if x.startswith('--')}; paths = [x for x in a if not x.startswith('--')]
    bad = sorted(flags - {'--json', '--tests', '--fix', '--all'}) + [p for p in paths if not os.path.exists(p)]
    if bad or not paths: print('subprocess-encoding: cannot use ' + ', '.join(bad or ['an empty path list']), file=sys.stderr); return 2
    n = fixed = 0; out = []; unread = []
    for f in files(paths, '--tests' in flags):
        n += 1
        try:
            with open(f, 'rb') as h: enc = tokenize.detect_encoding(h.readline)[0]; h.seek(0); raw = h.read()
            found = scan(raw.decode(enc).replace('\r\n', '\n').replace('\r', '\n'))
            if '--fix' in flags and any(x[1] == 'utf8-program' for x in found):
                new = fix(raw, found, enc)
                with open(f, 'wb') as h: h.write(new)
                k = len(found); found = [x for x in found if x[1] != 'utf8-program']; fixed += k - len(found)
        except (OSError, SyntaxError, ValueError, RecursionError): unread.append(f); continue
        out += [dict(file=f, line=l, rule=r, program=p) for l, r, p, _ in found]
    known = [h for h in out if '--all' in flags or h['rule'] in ('utf8-program', 'windows-program')]; rest = len(out) - len(known)
    if '--json' in flags: print(json.dumps(dict(files=n, fixed=fixed, unread=unread, findings=out), ensure_ascii=False, indent=1))
    else:
        for h in known: print(f"{h['file']}:{h['line']}: {h['rule']}" + (f" ({h['program']})" if h['program'] else ''))
        for r in sorted({h['rule'] for h in known}): print(f'\n{r}: {SAY[r]}')
        print(f"\n{len(known)} found in {n} files" + (f'. {rest} more call Python or a program that this tool does not know: use --all' if rest else '') + (f', {fixed} fixed' if '--fix' in flags else '') + (f'\n{len(unread)} NOT CHECKED:\n  ' + '\n  '.join(unread) if unread else ''))
    return 1 if known else 2 if unread else 0
if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
