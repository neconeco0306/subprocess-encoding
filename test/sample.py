import subprocess, sys, shutil
import subprocess as sp
from subprocess import run, PIPE, check_output as co
subprocess.run(["git", "log"], capture_output=True, text=True)  # utf-8
sp.check_output(["C:\\x\\Git.EXE", "log"], universal_newlines=True)  # utf-8
run(("node", "x"), stdout=PIPE, text=True, encoding=None)  # utf-8
co([shutil.which("gh"), "pr"], text=True)  # utf-8
subprocess.run(["日本語", "あ"], input="あ", text=True); subprocess.run(["rg", "あ"], capture_output=True, text=True)  # unknown utf-8
def f(cmd):
    subprocess.run(cmd, capture_output=True, text=True)  # unknown
def g():
    cmd = ["tasklist"] + ["/fo", "csv"]
    subprocess.run(cmd, capture_output=True, text=True)  # console
    subprocess.Popen([sys.executable, "-c", "1"], stdout=subprocess.PIPE, text=True)  # python
    subprocess.getoutput("git log")  # unknown
    subprocess.run("git log | sort", shell=True, capture_output=True, text=True)  # unknown
subprocess.run(
    ["git", "status"],
    stdout=subprocess.PIPE,
    text=True,
)  # line 17 utf-8
subprocess.run(["git", "log"], capture_output=True, text=True, encoding="utf-8")
subprocess.run(["git", "log"], capture_output=True)
subprocess.run(["git", "log"], text=True)
subprocess.run(["git", "log"], capture_output=True, text=False)
subprocess.run(["git", "log"], capture_output=True, text=True, **{"encoding": "utf-8"})
subprocess.run(["git", "log"], capture_output=True, text=True)  # subprocess-encoding-ok
class run2:
    def run(self, *a, **k): pass
run2().run(["git"], capture_output=True, text=True)
subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)  # utf-8
subprocess.run(["node", "--version"], capture_output=True, text=True)
K = dict(capture_output=True)
def h(cmd=None):
    if cmd is None: cmd = ["git", "log"]
    return subprocess.run(cmd, capture_output=True, text=True)  # unknown
for c in (["cmd", "/c", "dir"], ["tasklist"]): subprocess.run(c, capture_output=True, text=True)  # unknown
c2, y = ["powershell", "x"], 1
subprocess.run(c2, capture_output=True, text=True)  # unknown
g1 = ["git", "log"]
def i():
    global g1
    g1 = ["tasklist"]
def j(): subprocess.run(g1, capture_output=True, text=True)  # unknown
def l(*g2): subprocess.run(g2, capture_output=True, text=True)  # unknown
g3 = ["git", "log"]; g3.insert(0, "powershell")
subprocess.run(g3, capture_output=True, text=True)  # unknown
subprocess.run(["git", "log"], executable="powershell", capture_output=True, text=True)  # unknown
subprocess.run(["git" + "-foo", "x"], capture_output=True, text=True)  # unknown
subprocess.run([f"node{y}", "x"], capture_output=True, text=True)  # unknown
subprocess.run(["uv", "run", "pytest"], capture_output=True, text=True)  # unknown
subprocess.run(["docker", "exec", "x", "ls"], capture_output=True, text=True)  # unknown
subprocess.run(["cmd", "/c", "git", "log"], capture_output=True, text=True)  # unknown
subprocess.run(["cmd", "/c", "dir"], capture_output=True, text=True)  # console
subprocess.run(["powershell", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8; ls"], capture_output=True, text=True)  # unknown
subprocess.run(["icacls", "x"], capture_output=True, text=True)  # oem
subprocess.run(["attrib", "x"], capture_output=True, text=True)  # ansi
subprocess.run(["wsl", "--list"], capture_output=True, text=True)  # utf-16
subprocess.run(["wsl", "ls"], capture_output=True, text=True)  # unknown
subprocess.run(["git", "log"], capture_output=True, errors=None)
def sh(*cmd): return subprocess.run(cmd, capture_output=True, text=True)  # utf-8
sh("git", "log"); sh("gh", "pr"); sh("git", "--version")
def sh2(cmd): return subprocess.run(list(cmd), capture_output=True, text=True)  # unknown
sh2(["git", "log"]); sh2(["tasklist"])
class A:
    def go(self, cmd, n): return subprocess.run(cmd, capture_output=True, text=True)  # utf-8
    def use(self): self.go(["git", "log"], 1)
GIT = ["git", "-C", "x"]
subprocess.run([*GIT, "log"], capture_output=True, text=True); subprocess.run("git log -1".split(), capture_output=True, text=True)  # utf-8 utf-8
c3 = ["git", "log"]; c3 += ["-1"]; c3.append("x")
subprocess.run(c3, capture_output=True, text=1)  # utf-8
def sh3(cmd):
    cmd.insert(0, "powershell")
    return subprocess.run(cmd, capture_output=True, text=True)  # unknown
sh3(["git", "log"])
M1 = ["git", "log"]; M2 = ["git", "log"]; M3 = ["git", "log"]
def ch():
    M1[0] = "tasklist"; al = M2; al.insert(0, "x")
def m(): subprocess.run(M1, capture_output=True, text=True); subprocess.run(M2, capture_output=True, text=True); subprocess.run(M3, capture_output=True, text=True)  # unknown unknown utf-8
im = ["git"]
from settings import im
subprocess.run(im, capture_output=True, text=True)  # unknown
class B:
    def go2(self, cmd): return subprocess.run(cmd, capture_output=True, text=True)  # unknown
    def use(self): self.go2(["git", "log"])
B().go2(["tasklist"])
def sh4(cmd): return subprocess.run(cmd, capture_output=True, text=True)  # unknown
sh4(["git", "log"]); list(map(sh4, [["tasklist"]]))
subprocess.run(["docker", y, "box", "ls"], capture_output=True, text=True); subprocess.run(["uv", "-q", y], capture_output=True, text=True)  # unknown unknown
def ex(exe=None): return subprocess.run([exe or "git", "log"], capture_output=True, text=True)  # unknown
subprocess.run(["git", "submodule", "foreach", "python x.py"], capture_output=True, text=True)  # unknown
subprocess.run(["cmd", "/c", "type", "x"], capture_output=True, text=True)  # unknown
subprocess.run(["java", "-Dstdout.encoding=UTF-8", "X"], capture_output=True, text=True)  # unknown
subprocess.run(["powershell", "-Command", "git log"], capture_output=True, text=True)  # unknown
subprocess.run(["powershell", "-NoProfile", "-Command", f"(Get-ChildItem '{y}').Name"], capture_output=True, text=True)  # console
