import subprocess, sys, shutil
import subprocess as sp
from subprocess import run, PIPE, check_output as co
subprocess.run(["git", "log"], capture_output=True, text=True)  # utf8-program
sp.check_output(["C:\\x\\Git.EXE", "log"], universal_newlines=True)  # utf8-program
run(("node", "x"), stdout=PIPE, text=True, encoding=None)  # utf8-program
co([shutil.which("gh"), "pr"], text=True)  # utf8-program
subprocess.run(["日本語", "あ"], input="あ", text=True); subprocess.run(["rg", "あ"], capture_output=True, text=True)  # unknown-program utf8-program
def f(cmd):
    subprocess.run(cmd, capture_output=True, text=True)  # unknown-program
def g():
    cmd = ["tasklist"] + ["/fo", "csv"]
    subprocess.run(cmd, capture_output=True, text=True)  # windows-program
    subprocess.Popen([sys.executable, "-c", "1"], stdout=subprocess.PIPE, text=True)  # python-child
    subprocess.getoutput("git log")  # unknown-program
    subprocess.run("git log | sort", shell=True, capture_output=True, text=True)  # unknown-program
subprocess.run(
    ["git", "status"],
    stdout=subprocess.PIPE,
    text=True,
)  # line 17 utf8-program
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
subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)  # utf8-program
subprocess.run(["node", "--version"], capture_output=True, text=True)
