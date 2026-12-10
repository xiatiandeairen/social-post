# social-post

[中文](README.zh-CN.md)

Personal Claude Code / Codex skills that prepare social media content for you to post yourself. One skill per platform; nothing here posts, likes or replies on your behalf.

| Skill | What it does |
| --- | --- |
| `social-x` | Drafts X posts, threads and comment replies for a given account, learns patterns from real trending posts, and backfills metrics of what you posted |
| `social-reddit` | Drafts Reddit posts and replies for a given account following each subreddit's rules, and picks other people's threads worth answering |

## Install

Link each skill directory into your skills folder, then call it by name (for example `/social-x`):

```bash
ln -s "$PWD/social-x" ~/.claude/skills/social-x         # Codex: ~/.codex/skills/
ln -s "$PWD/social-reddit" ~/.claude/skills/social-reddit
```

Your own data (sample library, posted-post metrics) lives outside this public repo, in a private git repo at `~/.local/share/social-post` (override with `$SOCIAL_POST_DATA`). Create an empty private repo and clone it there; the skills commit and push to it after each write:

```bash
git clone <your private data repo> ~/.local/share/social-post
```

## Layout

- `social-x/`: the X skill, with its patterns and voices.
- `social-reddit/`: the Reddit skill; it reads subreddit rules live (or asks you to paste them) instead of keeping a sample library.
- `tools/recent_work.py`: lists your recent commits, tags and releases with each repo's visibility, shared by all skills.
- `tools/data.py`: prints the data directory and saves it (commit and push), shared by all skills.
- Tests: `python3 -m unittest discover -s tests`.
