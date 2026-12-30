# subprocess-encoding

Finds Python `subprocess` calls that read text without saying which encoding, and tells you which encoding the program really writes on Windows.

日本語の説明は[下](#日本語)にあります。

```python
subprocess.run(["git", "log"], capture_output=True, text=True)
```

This works on Linux and macOS. On Windows it gives wrong characters with Python 3.14 and older. Python 3.15 made UTF-8 the default. That repairs git, but now programs such as `cmd` and `attrib` break, and `stdout` can be `None`: the whole output is lost.

So `encoding="utf-8"` everywhere is not the fix. I measured what each program writes on GitHub's Windows machines:

| Writes on Windows | Programs | Use |
|---|---|---|
| UTF-8 | git, gh, node, cargo, rustc, go, gofmt, docker, kubectl, helm, terraform, aws, uv, ruff, rg, fd, jq, ffmpeg, ffprobe, pandoc, netsh | `encoding="utf-8"` |
| Code page of the console | cmd (dir, ...), powershell, pwsh, tasklist, taskkill, reg, where, whoami, systeminfo, fsutil | `encoding=console_encoding()`, see below |
| OEM code page, always | icacls, robocopy, findstr | `encoding="oem"` |
| ANSI code page, always | attrib, tree, fc, java, openssl, az | `encoding="locale"` (Python 3.10 and later) |
| UTF-16 | wsl (its own messages, such as `wsl --list`) | `encoding="utf-16-le"` |
| Its own locale encoding | another Python | Nothing, or `encoding="utf-8"` together with `PYTHONUTF8=1` in `env` |

Reading `café` with `text=True` and no encoding, and with the encoding from the table, on console code page 437:

| | 3.12, none | 3.15, none | 3.12, table | 3.15, table |
|---|---|---|---|---|
| node | wrong | ok | ok | ok |
| cmd, powershell, where | wrong | wrong | ok | ok |
| icacls | wrong | wrong | ok | ok |
| attrib | ok | wrong | ok | ok |
| python | ok | ok | ok | ok |

For the Python child, `encoding="utf-8"` alone is wrong on 3.12. I ran the same test with code pages 932 and 65001 and with `日本語`. The encoding from the table was right in every case where the code page has the characters. A program cannot write a character that its code page does not have.

The scripts are in [facts/](facts), and GitHub Actions runs them. The programs were tested with one message each, mostly an error or a file name, in an English Windows with ANSI code page 1252. A program may write other messages in another way.

### Console programs

```python
import ctypes, sys

def console_encoding():
    if sys.platform != "win32":
        return "utf-8"
    k = ctypes.windll.kernel32
    return f"cp{k.GetConsoleOutputCP() or k.GetOEMCP()}"
```

## Use

One file, no dependencies, Python 3.9 or later. It reads your code and does not run it.

```sh
curl -O https://raw.githubusercontent.com/neconeco0306/subprocess-encoding/main/subprocess_encoding.py
python3 subprocess_encoding.py src
```

```
src/upload.py:132: git (utf-8)

utf-8: Writes UTF-8. Wrong on Windows with Python 3.14 and older. Use encoding="utf-8".

1 found in 212 files. 3 more call Python or a program that this tool does not know: use --all
```

- `--all` also lists calls to Python and to programs that it does not know. `--json` always lists them.
- `--tests` also reads tests.
- A comment with `subprocess-encoding-ok` on the first line of the call ignores it.
- Folders such as `build`, `dist`, `vendor`, `venv` and `node_modules` are skipped.
- The exit code is 1 when it finds something and 2 when a file could not be read.

It stays quiet when there is no text to break: no pipe, `git rev-parse HEAD`, or `--version`.

It does not change your code. An automatic fix is not safe: when you correct the encoding, look at where the text goes. If the next line writes it with `open(path, "w")` or passes it to another call, that place needs an encoding too. `git diff`, `git show` and `rg` print files as they are stored, so a file that is not UTF-8 raises an error. `errors="replace"` avoids that.

## Why not Ruff or Pylint

Their rule `unspecified-encoding` (PLW1514, W1514) covers `open()` and similar calls. In December 2026 the Ruff rule does not look at `subprocess`. Python's own `-X warn_default_encoding` does warn, but only for calls that run.

## How well it works

I ran it on 8,838 Python files of LiteLLM, Dify, Gradio, Open WebUI, Aider and other AI projects. It reported 31 calls and counted 34 more. In a review of an earlier version, an AI read 27 reported calls: none was wrong, 15 could break real text, and 12 had almost no effect, for example because the output was thrown away. Most of the calls are in build and maintenance scripts.

It follows a command into a variable, and one step into a helper function in the same file, such as `def run_cmd(cmd)`. It does not follow a helper in another file, `**kwargs`, `functools.partial` or `os.popen`.

## 日本語

Pythonの `subprocess` で、文字コードを書かずに出力を読んでいる所を探します。そして、相手のプログラムがWindowsで本当に出す文字コードを教えます。

Windowsでは、日本語が化けたり、出力が丸ごと消えたりします。Python 3.15で初期値がUTF-8に変わり、gitやnodeは正しく読めるようになりましたが、`cmd` や `attrib` などは読めないままか、新しく読めなくなりました。どこでも `utf-8` と書けばよいわけではないので、実際のWindowsで測った表を上に載せました。

`python3 subprocess_encoding.py 調べるフォルダ` で一覧が出ます。コードを読むだけで、実行も変更もしません。

---

Made with an AI assistant (Claude). MIT license.
