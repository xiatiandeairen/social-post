# social-post

[中文](README.zh-CN.md)

Personal Claude Code / Codex skills that prepare social media content for you to post yourself. One skill per platform; nothing here posts, likes or replies on your behalf.

| Skill | What it does |
| --- | --- |
| `social-x` | Drafts X posts, threads and comment replies for a given account, remembers your opinions and voice, and logs what you posted with its metrics |
| `social-reddit` | Drafts Reddit posts and replies for a given account following each subreddit's rules, and picks other people's threads worth answering |

## Install

Link each skill directory into your skills folder, then call it by name (for example `/social-x`):

```bash
ln -s "$PWD/social-x" ~/.claude/skills/social-x         # Codex: ~/.codex/skills/
ln -s "$PWD/social-reddit" ~/.claude/skills/social-reddit
```

Your own data lives outside this public repo, in a private git repo at `~/.local/share/social-post` (override with `$SOCIAL_POST_DATA`): one folder per platform (`x/`, `reddit/`), each with a folder per account holding your profile (facts, opinions, how you write), idea list, unsent drafts and posted items with their metrics. Each skill only touches its own platform's folder. Create an empty private repo and clone it there; the skills commit and push to it after each write:

```bash
git clone <your private data repo> ~/.local/share/social-post
```

## Layout

- `social-x/`: the X skill, with writing patterns and voice templates.
- `social-reddit/`: the Reddit skill; it reads subreddit rules (or asks you to paste them) and keeps them in the data repo.
- `tools/recent_work.py`: lists your recent commits, tags and releases with each repo's visibility, shared by all skills.
- `tools/data.py`: prints the data directory and saves it (commit and push), shared by all skills.
- Tests: `python3 -m unittest discover -s tests`.
