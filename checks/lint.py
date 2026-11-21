#!/usr/bin/env python3
"""检查一条 X 帖子草稿，或校验样本库。

  python3 checks/lint.py [--goal reach|resonance|reply|save] 文件...   每个文件一条草稿
  python3 checks/lint.py --validate-library                          校验 library/samples.jsonl
退出码：0 全部通过，1 有问题（逐条打印），2 用法错误。
"""
import json
import re
import sys
from pathlib import Path

LIMIT = 280
URL = re.compile(r"https?://\S+")
# 读起来像 AI 写的词句；命中一个就改写
AI_TELLS = [
    "here's the thing", "game-changer", "game changer", "delve", "in today's", "unlock the power",
    "let's dive", "dive into", "it's not just", "in conclusion", "elevate", "seamless", "leverage",
    "总而言之", "综上所述", "值得注意的是", "不仅仅是", "赋能", "深度解析", "让我们一起", "在当今",
    "首先，", "其次，", "最后，", "无论是", "一站式", "颠覆性",
]
GOALS = {"reach", "resonance", "reply", "save"}


def weighted_len(text: str) -> int:
    """X 的计数：链接算 23，中日韩字符和全角符号算 2，其余算 1。"""
    n = 0
    for part in re.split(r"(https?://\S+)", text):
        if URL.fullmatch(part or ""):
            n += 23
            continue
        for ch in part:
            o = ord(ch)
            n += 2 if (0x1100 <= o <= 0x115F or 0x2E80 <= o <= 0xA4CF or 0xAC00 <= o <= 0xD7A3
                       or 0xF900 <= o <= 0xFAFF or 0xFE30 <= o <= 0xFE4F or 0xFF00 <= o <= 0xFF60
                       or 0xFFE0 <= o <= 0xFFE6 or 0x1F300 <= o <= 0x1FAFF) else 1
    return n


def check_post(text: str, goal: str | None) -> list[str]:
    problems = []
    text = text.strip()
    if not text:
        return ["空帖子"]
    n = weighted_len(text)
    if n > LIMIT:
        problems.append(f"超长：{n} > {LIMIT}（按 X 计数），拆成 thread 或删减")
    low = text.lower()
    hits = [w for w in AI_TELLS if w in low]
    if hits:
        problems.append("AI 腔：" + "、".join(hits))
    if text.count("—") + text.count("——") >= 2:
        problems.append("破折号用了 2 处以上，读起来像 AI，换成句号或换行")
    first = text.splitlines()[0]
    if weighted_len(first) > 60:
        problems.append(f"首行太长（{weighted_len(first)}），钩子要在第一眼能读完的长度里")
    if len(re.findall(r"#\S+", text)) > 1:
        problems.append("话题标签超过 1 个")
    if goal == "reply":
        tail = text.splitlines()[-1]
        if not re.search(r"[?？]|吗|呢|吧|你会|你们|你选|agree|or not|what's your", tail, re.I):
            problems.append("目标是互动，但最后一行没有留给读者回答的问题或站队点")
    return problems


def validate_library(path: Path) -> list[str]:
    need = {"id", "author", "captured", "text", "metrics", "tags"}
    tag_keys = {"hook", "structure", "emotion", "cta", "media", "topic"}
    problems, ids = [], set()
    for i, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            s = json.loads(line)
        except json.JSONDecodeError as e:
            problems.append(f"第 {i} 行不是 JSON：{e}")
            continue
        missing = need - s.keys()
        if missing:
            problems.append(f"{s.get('id', f'第 {i} 行')} 缺字段：{sorted(missing)}")
        if s.get("id") in ids:
            problems.append(f"重复 id：{s['id']}")
        ids.add(s.get("id"))
        if not tag_keys <= set(s.get("tags", {})):
            problems.append(f"{s.get('id')} 标签不全：缺 {sorted(tag_keys - set(s.get('tags', {})))}")
        if "views" not in s.get("metrics", {}):
            problems.append(f"{s.get('id')} 没有浏览数")
    return problems


def main(argv: list[str]) -> int:
    if argv[:1] == ["--validate-library"]:
        lib = Path(__file__).resolve().parent.parent / "library" / "samples.jsonl"
        problems = validate_library(lib)
        for p in problems:
            print(p)
        print("library ok" if not problems else f"{len(problems)} problem(s)")
        return 1 if problems else 0
    goal = None
    if argv[:1] == ["--goal"]:
        if len(argv) < 2 or argv[1] not in GOALS:
            print(f"--goal 只能是 {sorted(GOALS)}", file=sys.stderr)
            return 2
        goal, argv = argv[1], argv[2:]
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    bad = 0
    for f in argv:
        problems = check_post(Path(f).read_text(), goal)
        status = "ok" if not problems else "FAIL"
        print(f"{f}: {status} ({weighted_len(Path(f).read_text().strip())}/{LIMIT})")
        for p in problems:
            print(f"  - {p}")
        bad += bool(problems)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
