#!/usr/bin/env python3
"""Record a real terminal run, to be replayed in the film by a terminal emulator.

  record.py OUT.json --type "COMMAND" [--cwd DIR] [--max 120]         type one command into a clean shell, stop when it ends
  record.py OUT.json --seconds N [--keys KEYS.json] -- PROGRAM ARGS   a program that keeps running (a dashboard, a TUI)

--cols 100 --rows 27   terminal size. Set it before recording: resizing later breaks lines.
KEYS.json: [[seconds, "text"], ...], typed one character at a time.
OUT.json: cols, rows, events [[second, text], ...], command, cwd, recorded_at, exit_code, finished,
  private {"lines": how many, "at": [seconds]}. It is only replaced by a take that worked.
Prints one JSON line: last_output_s, exit_code, finished, private [[second, line], ...].
finished: the command or program ended by itself. exit_code null: still running when the recording stopped.
private: lines that show this machine's user name or home folder. Nothing else is searched for: look at the take.
Exit codes: 0 recorded (whatever the command's own exit_code), 1 not recorded: nothing was printed, the program could not start,
the folder does not exist, or --type did not end within --max. 2 wrong arguments, also a --type of more than one line.
"""
import argparse
import bisect
import codecs
import fcntl
import getpass
import json
import os
import pty
import re
import select
import signal
import struct
import sys
import termios
import time
from pathlib import Path

DONE = re.compile(r"\x1b\]133;D;(\d+)\x07")
OSC = r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)"  # a title or link; it ends with BEL or with ESC \
ANSI = re.compile(OSC + r"|\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b[()][A-Z0-9]|\r")
# No history: bash would cut the owner's ~/.bash_history to 500 lines, and "!" would paste old commands into the take.
SHELL = {"HISTFILE": "/dev/null", "PS1": r"\[\e[1;35m\]$\[\e[0m\] ", "PROMPT_COMMAND": r"printf '\e]133;D;%s\a' $?", "BASH_SILENCE_DEPRECATION_WARNING": "1"}

NEW_LINE = re.compile(r"\n|\x1b\[[0-9;]*[Hf]")  # a full-screen program moves the cursor instead of ending the line


def record(cmd, cwd, env, cols, rows, limit, keys, until_done):
    queue = [(t + i * 0.045, c) for t, text in keys for i, c in enumerate(text)]
    pid, fd = pty.fork()
    if pid == 0:
        try:
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
            os.chdir(cwd)
            os.execvpe(cmd[0], cmd, env)
        except OSError as e:
            os.write(2, f"{cmd[0]}: {e}".encode())
        os._exit(127)
    start, events, dec, code, stop = time.time(), [], codecs.getincrementaldecoder("utf8")("replace"), None, limit
    prompts, tail, ended = 0, "", False
    while (now := time.time() - start) < stop:
        while queue and now >= queue[0][0]:
            os.write(fd, queue.pop(0)[1].encode())
        if not select.select([fd], [], [], 0.02)[0]:
            continue
        try:
            d = os.read(fd, 65536)
        except OSError:
            d = b""
        if not d:
            ended = True
            break
        text = dec.decode(d)
        events.append([round(time.time() - start, 3), text])
        tail += text
        for m in DONE.finditer(tail) if until_done else ():
            tail = tail[m.end():]
            prompts += 1
            if prompts == 2:  # the first one is the shell starting
                code, stop = int(m[1]), min(limit, now + 0.4)
    if not until_done or (ended and code is None):  # the program, or a command that closed its shell
        time.sleep(0.05)
        gone, status = os.waitpid(pid, os.WNOHANG)
        code = os.waitstatus_to_exitcode(status) if gone else None
    for sig in (signal.SIGHUP, signal.SIGTERM):
        try:
            os.kill(pid, sig)
        except OSError:
            pass
    os.close(fd)
    return events, code


def private(events) -> list[list]:
    """[second, line] for each different line that names the user or the home folder."""
    needles, text = {str(Path.home()), getpass.getuser()}, "".join(e[1] for e in events)
    ends, n = [], 0
    for _, part in events:
        n += len(part)
        ends.append(n)
    seen, start = {}, 0
    for stop in [m.span() for m in NEW_LINE.finditer(text)] + [(len(text), len(text))]:
        line = ANSI.sub("", text[start:stop[0]].replace(" \r", "")).strip()  # " \r": bash wrapping a long command
        if any(x in line for x in needles):
            seen.setdefault(line[:160], events[min(bisect.bisect_left(ends, stop[0]), len(events) - 1)][0])
        start = stop[1]
    return [[at, line] for line, at in seen.items()]


def main(argv: list[str]) -> int:
    argv, program = (argv[:argv.index("--")], argv[argv.index("--") + 1:]) if "--" in argv else (argv, [])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--type")
    ap.add_argument("--seconds", type=float)
    ap.add_argument("--keys", type=Path)
    ap.add_argument("--cwd", type=Path, default=Path.cwd())
    ap.add_argument("--max", type=float, default=120)
    ap.add_argument("--cols", type=int, default=100)
    ap.add_argument("--rows", type=int, default=27)
    a = ap.parse_args(argv)
    if bool(a.type) == bool(program) or (program and not a.seconds):
        ap.error("give either --type COMMAND, or --seconds N -- PROGRAM")
    if a.type and re.search(r"[\r\n]", a.type.strip()):
        ap.error("--type takes one line; put more than one in a script file and type its name")
    if not a.cwd.is_dir():
        print(f"no folder {a.cwd}", file=sys.stderr)
        return 1
    # A coding agent's own variables change how some tools print.
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_CODE") and k not in ("CLAUDECODE", "AI_AGENT")}
    env |= {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
    if a.type:
        cmd, env, keys, limit = ["bash", "--norc", "--noprofile", "+H"], env | SHELL, [[0.8, a.type.strip() + "\r"]], a.max
    else:
        cmd, keys, limit = program, json.loads(a.keys.read_text()) if a.keys else [], a.seconds
    events, code = record(cmd, a.cwd, env, a.cols, a.rows, limit, keys, bool(a.type))
    finished = code is not None
    why = "nothing was printed" if not events else f"{program[0]} could not start" if program and code == 127 else \
        f"the command did not end within {a.max:g} s; give --max, or --seconds for one that keeps running" if a.type and not finished else ""
    if why:
        print(f"not recorded: {why}" + (f"; {a.out} is still the earlier take" if a.out.exists() else ""), file=sys.stderr)
        return 1
    seen, home = private(events), str(Path.home())
    take = {"cols": a.cols, "rows": a.rows, "command": a.type or " ".join(program), "cwd": str(a.cwd.resolve()).replace(home, "~", 1),
            "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "exit_code": code, "finished": finished,
            "private": {"lines": len(seen), "at": [x[0] for x in seen]}, "events": events}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    part = a.out.with_name(f".{a.out.name}.{os.getpid()}")
    part.write_text(json.dumps(take))
    part.replace(a.out)
    print(json.dumps({"last_output_s": events[-1][0], "exit_code": code, "finished": finished, "private": seen}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
