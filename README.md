# social-post

[中文](README.zh-CN.md)

Personal Claude Code / Codex skills that prepare social media content for you to post yourself. One skill per platform; nothing here posts, likes or replies on your behalf.

| Skill | What it does |
| --- | --- |
| `social-x` | Drafts X posts, threads and comment replies for a given account, learns patterns from real trending posts, and backfills metrics of what you posted |

## Install

Link each skill directory into your skills folder, then call it by name (for example `/social-x`):

```bash
ln -s "$PWD/social-x" ~/.claude/skills/social-x   # Codex: ~/.codex/skills/social-x
```

## Layout

- `social-x/`: the X skill, with its patterns, voices, sample library and posted-post results.
- `tools/recent_work.py`: lists your recent commits, tags and releases with each repo's visibility, shared by all skills.
- Tests: `python3 -m unittest discover -s tests`.
