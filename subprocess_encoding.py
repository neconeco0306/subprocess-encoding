#!/usr/bin/env python3
"""subprocess-encoding: find Python subprocess calls that read text without saying which encoding.

  python3 subprocess_encoding.py PATH ...        exit 1 if something is found, 2 on a usage error or an unread file
  python3 subprocess_encoding.py --all PATH      also list calls to Python and to programs that it does not know
  python3 subprocess_encoding.py --json PATH     always lists all
  python3 subprocess_encoding.py --tests PATH    also read tests
Folders such as build, dist, vendor, venv and node_modules are skipped. Reads the code only. Runs nothing. Ignore a call with a comment on its first line: subprocess-encoding-ok
"""
import ast, json, os, re, sys, tokenize
__version__ = '0.1.0'
SKIP = {'node_modules', '.git', 'dist', 'build', 'vendor', 'third_party', '__pycache__', '.venv', 'venv', 'site-packages', '.tox', '.nox'}
TEST = re.compile(r'(^|[/_.-])(tests?|conftest|fixtures?)([/_.-]|$)', re.I)
# Measured on Windows: facts/programs.py
KIND = {p: k for k, ps in {
    'utf-8': 'git gh node cargo rustc go gofmt jq docker kubectl helm aws netsh rg fd terraform uv ruff ffprobe ffmpeg pandoc',
    'console': 'cmd powershell pwsh tasklist taskkill reg where whoami systeminfo fsutil',
    'oem': 'icacls robocopy findstr',
    'ansi': 'openssl az java attrib tree fc',
    'utf-16': 'wsl',
}.items() for p in ps.split()}
RUNS_OTHERS = {'go': {'run', 'test', 'generate', 'tool'}, 'cargo': {'run', 'test', 'bench'}, 'docker': {'run', 'exec', 'compose', 'logs'}, 'kubectl': {'exec', 'logs', 'run'}, 'aws': {'ssm'}, 'uv': {'run', 'tool'}, 'terraform': {'console'}}
BUILTIN = set('dir echo type ver set vol assoc ftype path cd'.split())
PYTHON = re.compile(r'^(python[\d.]*|pythonw|py|pip[\d.]*|pytest)$')
FUNCS = {'run', 'Popen', 'check_output', 'call', 'check_call', 'getoutput', 'getstatusoutput'}
SAY = {
    'utf-8': 'Writes UTF-8. Wrong on Windows with Python 3.14 and older. Use encoding="utf-8".',
    'console': 'On Windows it writes in the code page of the console. Python 3.15 reads UTF-8 and can lose the whole output, older versions read the ANSI code page. See "Console programs" in the README.',
    'oem': 'On Windows it always writes in the OEM code page. Use encoding="oem" (Windows only).',
    'ansi': 'On Windows it writes in the ANSI code page. Python 3.15 reads UTF-8 and can lose the whole output. Use encoding="locale" (Python 3.10 and later).',
    'utf-16': 'The messages of wsl.exe itself are UTF-16. Use encoding="utf-16-le".',
    'python': 'With the same Python this works for the characters of the ANSI code page. For all characters use encoding="utf-8" AND set PYTHONUTF8=1 in env for the child. encoding alone breaks it on Windows with Python 3.14 and older.',
    'unknown': 'The right encoding is the one that this program writes. Measure it, or see the table in the README.',
}

def const(n): return n.value if isinstance(n, ast.Constant) and isinstance(n.value, str) else None
def words(node):
    """The parts of a command: strings, None for a part that is not known, or None if nothing is known"""
    if isinstance(node, (ast.List, ast.Tuple)): return [e if isinstance(e, ast.Starred) else const(e) if const(e) is not None else e for e in node.elts]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        l = words(node.left) if not isinstance(node.left, ast.Constant) else None
        return None if l is None else l + (words(node.right) or [node.right])
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'split' and not node.args and const(node.func.value): return const(node.func.value).split()
    if const(node): return const(node).split()
    return None

class Scope:
    """Names with one plain assignment. Everything else (parameters, loops, a second value, cmd.insert) is not known."""
    def __init__(self, node, outer):
        self.node, self.outer, self.inner, self.nodes, self.vals, self.bad = node, outer, [], [], {}, set()
        a = getattr(node, 'args', None); self.params = [x.arg for x in a.posonlyargs + a.args] if a else []
        self.vararg = a.vararg.arg if a and a.vararg else None
        if a: self.bad |= set(self.params) | {x.arg for x in a.kwonlyargs} | {x.arg for x in (a.vararg, a.kwarg) if x}
        todo = list(ast.iter_child_nodes(node))
        while todo:
            n = todo.pop(0)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
                self.inner.append(n); self.bad.add(getattr(n, 'name', '')); continue
            self.nodes.append(n); todo += ast.iter_child_nodes(n)
        count = {}; plain = {}
        for n in self.nodes:
            if isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load): count[n.id] = count.get(n.id, 0) + 1
            elif isinstance(n, (ast.Global, ast.Nonlocal)): self.bad |= set(n.names)
            elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.attr in ('insert', 'pop', 'clear', 'remove', 'reverse', 'sort'): self.bad.add(n.func.value.id)
            elif isinstance(n, ast.Subscript) and not isinstance(n.ctx, ast.Load) and isinstance(n.value, ast.Name): self.bad.add(n.value.id)
            t = n.targets[0] if isinstance(n, ast.Assign) and len(n.targets) == 1 else n.target if isinstance(n, ast.AnnAssign) and n.value else None
            if isinstance(t, ast.Name): plain[t.id] = n.value
            if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name) and isinstance(n.op, ast.Add): count[n.target.id] = count.get(n.target.id, 0) - 1   # cmd += [...] keeps the program
        self.vals = {k: v for k, v in plain.items() if count.get(k) == 1 and k not in self.bad}; self.bad |= set(count) - set(self.vals)
    def get(self, name):
        s = self
        while s:
            if name in s.vals and not any(name in x for x in GLOBALS): return s.vals[name]
            if name in s.bad: return None
            s = s.outer
GLOBALS = []

def kind(node, scope):
    """(encoding class, program) of a command"""
    for _ in range(4):
        if isinstance(node, ast.Name): node = scope.get(node.id)
        else: break
    w = words(node) if node is not None else None
    if not w: return 'unknown', ''
    p = w[0]
    for _ in range(4):
        if isinstance(p, ast.Name): p = scope.get(p.id)
        elif isinstance(p, ast.Starred):
            v = scope.get(p.value.id) if isinstance(p.value, ast.Name) else None; v = words(v) if v is not None else None
            if not v: return 'unknown', ''
            w = v + w[1:]; p = w[0]
        elif isinstance(p, ast.Call) and isinstance(p.func, (ast.Attribute, ast.Name)) and (getattr(p.func, 'attr', '') or getattr(p.func, 'id', '')) == 'which' and p.args: p = p.args[0]
        elif isinstance(p, ast.BoolOp) and isinstance(p.op, ast.Or): p = p.values[-1]
        else: break
    if isinstance(p, ast.Attribute) and p.attr == 'executable': return 'python', 'python'
    p = const(p) if isinstance(p, ast.AST) else p
    if not p or not p.strip(): return 'unknown', ''
    p = re.sub(r'\.(exe|cmd|bat|com)$', '', re.split(r'[\\/]', p.strip())[-1].lower()); rest = w[1:]; text = [x for x in rest if isinstance(x, str)]
    if PYTHON.match(p): return 'python', p
    k = KIND.get(p, 'unknown')
    # nothing to break: --version, git rev-parse HEAD
    if '--version' in text or p == 'openssl' and 'rand' in text: return 'ascii', p
    if p == 'git' and ('merge-base' in text or 'rev-list' in text and '--count' in text or 'rev-parse' in text and 'HEAD' in text and '--abbrev-ref' not in text): return 'ascii', p
    if p in RUNS_OTHERS and (RUNS_OTHERS[p] & set(text) or not text): k = 'unknown'
    if p == 'git' and 'bash' in text: k = 'unknown'
    if p == 'cmd':
        x = [t for t in text if not t.startswith('/')]
        if not (x and x[0].split()[0].lower() in BUILTIN and rest and isinstance(rest[0], str)) or any(t.lower() in ('/u', '/a') for t in text) or any(c in t for t in x for c in '|&'): k = 'unknown'
    if p in ('powershell', 'pwsh') and (any('encoding' in t.lower() or 'chcp' in t.lower() for t in text) or any(not isinstance(x, str) and not isinstance(x, ast.JoinedStr) for x in rest)): k = 'unknown'
    if p == 'wsl' and not (text and text[0] in ('-l', '--list', '--status', '--version', '-v', '--help')): k = 'unknown'
    return k, p

def scan(src):
    """[(line, class, program)]"""
    if 'subprocess' not in src: return []
    tree = ast.parse(src); mods = set(); funcs = {}; out = []; lines = src.split('\n'); scopes = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import): mods |= {a.asname or a.name for a in n.names if a.name == 'subprocess'}
        elif isinstance(n, ast.ImportFrom) and n.module == 'subprocess': funcs.update({a.asname or a.name: a.name for a in n.names})
    if funcs.pop('*', None): funcs.update({f: f for f in FUNCS | {'PIPE'}})
    GLOBALS[:] = [set(n.names) for n in ast.walk(tree) if isinstance(n, (ast.Global, ast.Nonlocal))]
    pipes = lambda v: isinstance(v, ast.Attribute) and v.attr == 'PIPE' or isinstance(v, ast.Name) and funcs.get(v.id) == 'PIPE'
    true = lambda v: isinstance(v, ast.Constant) and v.value in (True, 1) and v.value is not None
    def build(node, outer):
        s = Scope(node, outer); scopes.append(s)
        for f in s.inner: build(f, s if not isinstance(node, ast.ClassDef) else outer)
    build(tree, None)
    def callers(scope, first):
        """def run_cmd(cmd): the program is in the calls of run_cmd in this file, if they all agree"""
        f = scope.node; name = getattr(f, 'name', None); arg = None
        if not name or isinstance(f, ast.ClassDef): return None
        if isinstance(first, ast.Call) and getattr(first.func, 'id', '') in ('list', 'tuple') and len(first.args) == 1: first = first.args[0]
        if not isinstance(first, ast.Name) or any(isinstance(n, ast.Name) and n.id == first.id and not isinstance(n.ctx, ast.Load) for n in scope.nodes): return None
        star = first.id == scope.vararg
        if not star and first.id not in scope.params: return None
        i = len(scope.params) if star else scope.params.index(first.id); got = set()
        for s in scopes:
            for n in s.nodes:
                if not isinstance(n, ast.Call): continue
                method = isinstance(n.func, ast.Attribute) and n.func.attr == name and getattr(n.func.value, 'id', '') in ('self', 'cls')
                if not (method or isinstance(n.func, ast.Name) and n.func.id == name): continue
                j = i - bool(method and scope.params[:1] in (['self'], ['cls'])); kw = [k.value for k in n.keywords if k.arg == first.id]
                a = ast.Tuple(elts=n.args[j:]) if star else kw[0] if kw else n.args[j] if j < len(n.args) else None
                got.add(kind(a, s) if a is not None else ('unknown', ''))
        real = {g for g in got if g[0] != 'ascii'}
        return next(iter(got)) if got and not real else (next(iter(real))[0], '/'.join(sorted({g[1] for g in real}))) if len({g[0] for g in real}) == 1 else None
    for s in scopes:
        for n in s.nodes:
            if not isinstance(n, ast.Call): continue
            f = n.func
            name = f.attr if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id in mods else funcs.get(f.id) if isinstance(f, ast.Name) else None
            if name not in FUNCS: continue
            k = {a.arg: a.value for a in n.keywords}; none = lambda v: v is None or isinstance(v, ast.Constant) and v.value is None
            if not none(k.get('encoding')) or None in k: continue              # **kwargs can hold it
            shell = name.startswith('get')
            if not shell:
                if not (true(k.get('text')) or true(k.get('universal_newlines')) or not none(k.get('errors'))): continue
                # without a pipe there is no text to decode
                if not (name == 'check_output' or true(k.get('capture_output')) or 'input' in k or any(pipes(k.get(a)) for a in ('stdout', 'stderr', 'stdin'))): continue
                shell = 'shell' in k and not (isinstance(k['shell'], ast.Constant) and not k['shell'].value)
            if 'subprocess-encoding-ok' in lines[n.lineno - 1]: continue
            first = n.args[0] if n.args else k.get('args'); c, p = 'unknown', ''
            if not shell and 'executable' not in k and first is not None:      # a shell line can join several programs
                c, p = kind(first, s)
                if c == 'unknown' and not p: c, p = callers(s, first) or (c, p)
            if c != 'ascii': out.append((n.lineno, c, p))
    return sorted(out)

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
    bad = sorted(flags - {'--json', '--tests', '--all'}) + [p for p in paths if not os.path.exists(p)]
    if bad or not paths: print('subprocess-encoding: cannot use ' + ', '.join(bad or ['an empty path list']), file=sys.stderr); return 2
    n = 0; out = []; unread = []
    for f in files(paths, '--tests' in flags):
        n += 1
        try:
            with open(f, 'rb') as h: enc = tokenize.detect_encoding(h.readline)[0]; h.seek(0); raw = h.read()
            found = scan(raw.decode(enc).replace('\r\n', '\n').replace('\r', '\n'))
        except (OSError, SyntaxError, ValueError, RecursionError): unread.append(f); continue
        out += [dict(file=f, line=l, writes=r, program=p) for l, r, p in found]
    known = [h for h in out if '--all' in flags or h['writes'] not in ('unknown', 'python')]; rest = len(out) - len(known)
    if '--json' in flags: print(json.dumps(dict(files=n, unread=unread, findings=out), ensure_ascii=False, indent=1))
    else:
        for h in known: print(f"{h['file']}:{h['line']}: {h['program'] or '?'} ({h['writes']})")
        for r in sorted({h['writes'] for h in known}): print(f'\n{r}: {SAY[r]}')
        print(f"\n{len(known)} found in {n} files" + (f'. {rest} more call Python or a program that this tool does not know: use --all' if rest else '') + (f'\n{len(unread)} NOT CHECKED:\n  ' + '\n  '.join(unread) if unread else ''))
    return 1 if known else 2 if unread else 0
if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
