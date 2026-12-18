#!/usr/bin/env python3
"""squeeze: keep big command output and big files out of the context window.

  squeeze.py run [--grep RE] [--head N] [--tail N] -- <command...>
      Runs the command. Short output is printed whole. Long output is saved
      to a log file and only a digest is printed: exit code, size, lines that
      look like errors/warnings (or lines matching --grep), head and tail.

  squeeze.py peek <file> [--grep RE] [--lines A-B]
      Small file: printed whole. Big file: size + structural outline
      (headings, classes, functions...) with line numbers, so you can then
      read only the range you need with --lines A-B.

  squeeze.py show <log> [--grep RE] [--lines A-B]
      Query a saved log (same as peek, for logs written by run).

Only the Python standard library is used.
"""
import os
import re
import subprocess
import sys
import time

LIMIT = int(os.environ.get("SQUEEZE_LIMIT", "4000"))  # bytes printed whole
MAX_MATCHES = 20
LINE_CUT = 300
LOG_DIR = os.environ.get(
    "SQUEEZE_DIR", os.path.join(os.path.expanduser("~"), ".cache", "token-saver")
)

ISSUE_RE = re.compile(
    r"(error|exception|traceback|fail(ed|ure)?|fatal|panic|warn(ing)?|"
    r"denied|not found|cannot|undefined|assert|오류|실패|경고)",
    re.I,
)
OUTLINE_RE = re.compile(
    r"^\s*(#{1,6}\s|(export\s+)?(default\s+)?(async\s+)?(def|class|function|"
    r"interface|type|enum|struct|impl|trait|fn|func|module|namespace)\b|"
    r"(export\s+)?(const|let|var)\s+\w+\s*=\s*(async\s*)?(\(|function)|"
    r"\[[^\]]+\]\s*$|[A-Za-z_][\w.-]*:\s*$|CREATE\s+TABLE|SELECT\b)",
    re.I,
)


def cut(line):
    line = line.rstrip("\n")
    return line if len(line) <= LINE_CUT else line[:LINE_CUT] + " …"


def numbered(lines, idxs):
    return "\n".join(f"{i + 1}: {cut(lines[i])}" for i in idxs)


def grep(lines, pattern):
    rx = re.compile(pattern, re.I)
    hits = [i for i, l in enumerate(lines) if rx.search(l)]
    out = numbered(lines, hits[:MAX_MATCHES])
    if len(hits) > MAX_MATCHES:
        out += f"\n… {len(hits) - MAX_MATCHES} more matches"
    return out or "(no matches)", len(hits)


def line_range(lines, spec):
    a, _, b = spec.partition("-")
    a = max(int(a), 1)
    b = min(int(b or a), len(lines))
    return numbered(lines, range(a - 1, b))


def arg(argv, name, default=None):
    if name in argv:
        i = argv.index(name)
        val = argv[i + 1]
        del argv[i : i + 2]
        return val
    return default


def cmd_run(argv):
    pattern = arg(argv, "--grep")
    head = int(arg(argv, "--head", "15"))
    tail = int(arg(argv, "--tail", "25"))
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    if not argv:
        sys.exit("usage: squeeze.py run [--grep RE] [--head N] [--tail N] -- <command>")
    cmd = argv[0] if len(argv) == 1 else subprocess.list2cmdline(argv)
    proc = subprocess.run(
        cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    )
    text = proc.stdout.decode("utf-8", "replace")
    size = len(text.encode())
    if size <= LIMIT:
        sys.stdout.write(text)
        print(f"[exit {proc.returncode}]")
        return proc.returncode
    os.makedirs(LOG_DIR, exist_ok=True)
    log = os.path.join(LOG_DIR, time.strftime("%Y%m%d-%H%M%S") + f"-{os.getpid()}.log")
    with open(log, "w", encoding="utf-8") as f:
        f.write(text)
    lines = text.splitlines()
    print(f"[exit {proc.returncode}] {size:,} B, {len(lines):,} lines -> full log: {log}")
    if pattern:
        out, n = grep(lines, pattern)
        print(f"--- lines matching /{pattern}/ ({n}) ---\n{out}")
    else:
        hits = [i for i, l in enumerate(lines) if ISSUE_RE.search(l)]
        if hits:
            print(f"--- error/warning-like lines ({len(hits)}) ---")
            print(numbered(lines, hits[:MAX_MATCHES]))
            if len(hits) > MAX_MATCHES:
                print(f"… {len(hits) - MAX_MATCHES} more")
    print(f"--- head ({head}) ---\n{numbered(lines, range(min(head, len(lines))))}")
    start = max(head, len(lines) - tail)
    if start < len(lines):
        print(f"--- tail ({len(lines) - start}) ---\n{numbered(lines, range(start, len(lines)))}")
    print(f"[more: squeeze.py show {log} --grep RE | --lines A-B]")
    return proc.returncode


def cmd_peek(argv):
    pattern = arg(argv, "--grep")
    rng = arg(argv, "--lines")
    if not argv:
        sys.exit("usage: squeeze.py peek <file> [--grep RE] [--lines A-B]")
    path = argv[0]
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    lines = text.splitlines()
    if rng:
        print(line_range(lines, rng))
        return 0
    if pattern:
        out, n = grep(lines, pattern)
        print(f"{path}: {n} matches for /{pattern}/\n{out}")
        return 0
    size = len(text.encode())
    if size <= LIMIT:
        print(numbered(lines, range(len(lines))))
        return 0
    idxs = [i for i, l in enumerate(lines) if OUTLINE_RE.search(l)]
    print(f"{path}: {size:,} B, {len(lines):,} lines. Outline ({len(idxs)} entries):")
    step = max(1, len(idxs) // 80)
    print(numbered(lines, idxs[::step][:80]) or "(no outline; use --grep or --lines)")
    print(f"[read a part: squeeze.py peek {path} --lines A-B | --grep RE]")
    return 0


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("run", "peek", "show"):
        print(__doc__)
        return 2
    sub, argv = sys.argv[1], sys.argv[2:]
    return cmd_run(argv) if sub == "run" else cmd_peek(argv)


if __name__ == "__main__":
    sys.exit(main() or 0)
