# subprocess-encoding

Finds Python `subprocess` calls that read text without saying which encoding, and fixes the ones where the answer is known.

日本語の説明は[下](#日本語)にあります。

```python
subprocess.run(["git", "log"], capture_output=True, text=True)
```

This works on Linux and macOS. On Windows it depends on the program and on the Python version. I measured it on GitHub's Windows machines, with the console set to the Japanese code page 932 and output that contains `café 日本語`:

| Program | Python 3.12 | Python 3.15 |
|---|---|---|
| `git log`, `node` | wrong characters | correct |
| `cmd /c dir`, `powershell` | wrong characters | `stdout` is `None`: the whole output is lost |

Python 3.15 made UTF-8 the default. That repairs the first row and breaks the second one. So `encoding="utf-8"` everywhere is not the fix:

| Program | Fix |
|---|---|
| Writes UTF-8: git, gh, node, npm, cargo, docker, ... | `encoding="utf-8"` |
| Windows console program: cmd, powershell, tasklist, ... | `encoding="oem"` |
| Another Python | Nothing, or `encoding="utf-8"` together with `PYTHONUTF8=1` in `env`. `encoding="utf-8"` alone breaks it on Python 3.14 and older |

[facts/](facts) has the scripts, and the [facts workflow](.github/workflows/facts.yml) runs them. The fixes were checked with `café` on code page 437.

## Use

One file, no dependencies, Python 3.9 or later. It reads your code and does not run it.

```sh
curl -O https://raw.githubusercontent.com/neconeco0306/subprocess-encoding/main/subprocess_encoding.py
python3 subprocess_encoding.py src
python3 subprocess_encoding.py --fix src
```

```
src/upload.py:132: utf8-program (git)

utf8-program: This program writes UTF-8. On Windows, Python 3.14 and older read it with the ANSI code page. Add encoding="utf-8".

1 found in 212 files. 3 more call Python or a program that this tool does not know: use --all
```

- `--fix` adds `encoding="utf-8"` for programs that write UTF-8. It changes nothing else.
- `--all` also lists calls to Python and to programs that it does not know. `--json` always lists them.
- `--tests` also reads tests.
- A comment with `subprocess-encoding-ok` on the first line of the call ignores it.
- The exit code is 1 when it finds something and 2 when a file could not be read.

It stays quiet when there is no text to break: no pipe, `git rev-parse HEAD`, or `--version`.

## Why not Ruff or Pylint

Their rule `unspecified-encoding` (PLW1514, W1514) covers `open()` and similar calls. In December 2026 the Ruff rule does not look at `subprocess`. Python's own `-X warn_default_encoding` does warn, but only for calls that run.

## How well it works

I ran it on 8,838 Python files of LiteLLM, Dify, Gradio, Open WebUI, Aider and other AI projects. It reported 27 calls in 21 files, all to programs that write UTF-8, and left 39 more behind `--all`. On copies of those 21 files, `--fix` added the argument to the 27 calls and changed no other byte. Most of these calls are in build and maintenance scripts, so the effect is on developers who use Windows.

It does not follow a command that comes from another function, or `**kwargs`. A program can also write something other than its usual encoding: `git show` prints a file as it is stored.

## 日本語

Pythonの `subprocess` で、文字コードを書かずに出力を読んでいる所を探して直します。Windowsでは、日本語が化けたり、出力が丸ごと消えたりします。

Python 3.15で初期値がUTF-8に変わりました。gitやnodeの出力は正しく読めるようになりましたが、日本語の設定の `cmd` や `powershell` の出力は、逆に読めなくなります。だから、どこでも `utf-8` と書けばよいわけではありません。この道具は、相手のプログラムごとに直し方を分けます。

`python3 subprocess_encoding.py 調べるフォルダ` で一覧、`--fix` で、確かな所だけ直します。

---

Made with an AI assistant (Claude). MIT license.
