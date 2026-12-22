<div align="center">

# social-post

**Agent skills that draft X and Reddit posts for you to send yourself.**

Drafts built on your own opinions, voice and post history, ready to copy and paste.<br>
Nothing here posts, likes, votes or replies for you.

[![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-d97757)](#install)
[![Codex skill](https://img.shields.io/badge/Codex-skill-412991)](#install)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776ab?logo=python&logoColor=white)](#requirements)
[![License](https://img.shields.io/badge/license-MIT%20%2F%20Apache--2.0-blue)](#license)

English · [简体中文](README.zh-CN.md)

[Quick start](#quick-start) · [Usage](#usage) · [Your data](#your-data) · [What it runs](#what-it-runs)

</div>

<br>

```text
you    /social-x  Write one for my main account about running six agents at once. Goal: replies.
agent  Account: bio and last 20 posts read. Your post from yesterday passed 24h: metrics saved.
       2 drafts waiting. Your profile has no take on agent conflicts yet. Three questions:
       1. Which part of your setup do most people get wrong? ...
you    (answers)
agent  Added to profile: "..."
       10 angles scored on 4 questions; top 3 drafted:
       v1  score 7/8  241/280  source: a thread from 3h ago  why it can spread / risk
       v2  ...
       v3  ...
       Needs your OK before use: 1 commit from a private repo (listed below).
```

<sub>Illustrative exchange written from the skill instructions, not a recording; drafts are shortened. No real demo yet.</sub>

## Contents

- [Why social-post](#why-social-post)
- [Skills](#skills)
- [Quick start](#quick-start)
- [Install](#install)
- [Usage](#usage)
- [Your data](#your-data)
- [What it runs](#what-it-runs)
- [Contributing](#contributing)
- [License](#license)

## Why social-post

You build things and want to talk about them on X or Reddit, but writing posts takes time. Asking a chatbot gives you generic copy that sounds like AI, invents numbers and ignores each community's rules. These two skills give an agent (Claude Code or Codex) a way to draft like you and get better with each post:

| Problem | What social-post does |
| --- | --- |
| Drafts sound like AI and could come from anyone | The core take in every draft comes from you: from your saved profile, or from 1 to 3 questions it asks first. With no answer, it delivers only the questions |
| Made-up experiences and numbers | Every fact must trace to your profile, a public source (public and pushed commits, releases, web pages) or what you said this session. Private repos, unpushed commits and local files are listed for your OK first |
| Old or off-topic subjects | X topics come from what your readers discussed in the last 48 hours (your screenshots, your timeline with your consent, or your idea list) |
| Reddit posts removed as self-promotion | It reads the subreddit rules first (or asks you to paste them) and maps every relevant rule to how the draft meets it |
| No idea what works for your account | It records what you posted, fills in 24h and 72h metrics, and once there are 3 or more posts with metrics, explains each new draft using your own numbers and edits |

Boundary: the skills only prepare text and keep records. They never post, like, vote, reply or send messages, and they never call the write commands of the tools they read with.

## Skills

The skill instructions are written in Chinese. Reddit drafts are written in the subreddit's own language.

| Skill | What it does |
| --- | --- |
| `social-x` | Drafts X posts, threads and comment replies for a given account: 3 versions per request, each with its topic source, angle score, length and risk. Logs what you posted and its metrics |
| `social-reddit` | Drafts Reddit posts and replies for a given account following each subreddit's rules (2 versions, each with title, suggested flair and a rule check), picks other people's threads worth answering, and tracks how far a new account is from a subreddit's karma or age threshold |

Both are invoked by name only; the agent never starts them on its own.

## Quick start

```bash
git clone https://github.com/xiatiandeairen/social-post.git
cd social-post
ln -s "$PWD/social-x" ~/.claude/skills/social-x            # Codex: ~/.codex/skills/
ln -s "$PWD/social-reddit" ~/.claude/skills/social-reddit
```

Then in a session type `/social-x` or `/social-reddit` and say which account it is for and what you want. On first use the skill creates your data folder (see [Your data](#your-data)) and asks for what it does not know yet.

## Install

### Requirements

- Python 3.10 or later and `git`: for the helper scripts and the local data repo.
- [`gh`](https://cli.github.com/) logged in: to tell public repos from private ones, and for the `remote` mode of `recent_work.py`.
- For `social-x`: a `twitter` command-line reader (the skill uses `user`, `user-posts`, `tweet` and `feed`). Without it, the skill can still read a single public post and some of its replies from its link through `api.fxtwitter.com`, a third-party service; paste anything else yourself.
- For `social-reddit`: any Reddit reader the agent has (for example `agent-reach` or a browser tool). Reddit often blocks automated reads; the skill then asks you to paste the content instead of retrying.

### Link the skills

Link each skill directory into your agent's skills folder, as in [Quick start](#quick-start). Keep the links pointing into this checkout: the skills resolve the link to find the shared `tools/` folder next to them.

## Usage

What you say, and what the skill does:

| You say | What happens |
| --- | --- |
| `/social-x` (nothing else) | Reports the account's state: posts past 24h or 72h whose metrics it filled in, new comments with reply drafts, drafts waiting, ideas. Then asks what to do |
| "Write one about X for my main account, goal: replies" | Reads the account's bio and recent posts, asks for a fresh topic source and your take if missing, then gives 3 drafts with scores and sources |
| "Here's a comment on my post: ..." | Reads the original post for context, gives 2 reply drafts in your voice; for trolling or ads, tells you its judgment and lets you decide |
| "v2 is out, I changed the first line" | Moves the draft into the posted log, keeping both the draft and the final text, then saves |
| "Save this post" (with a screenshot or text) | Adds the original text to your reference materials |
| `/social-reddit` "Post my project to Reddit, goal: users" | Asks or recommends 2 to 3 subreddits with reasons, reads their rules and hot posts (or asks you to paste them), then gives 2 drafts with a rule-by-rule check |
| "Anything I can answer in r/... lately?" | Picks about 3 recent threads you can answer from experience, each with a link, why it fits you and a reply draft |

### Helper scripts

The skills call these; you can run them too. They report facts and leave the decisions to the agent.

```bash
python3 tools/data.py dir                         # print the data directory
python3 tools/data.py save -m "chore: log v2"     # commit changes in it to its local git repo
python3 tools/recent_work.py local --root DIR     # recent commits and tags of git repos under DIR, with visibility and pushed
python3 tools/recent_work.py remote               # recent commits and releases of your GitHub repos
python3 social-x/scripts/xlen.py FILE             # count a post the way X does
```

`xlen.py` counts a link as 23 and CJK or full-width characters as 2:

```console
$ printf 'Six agents on one Mac, and I spend more time stopping them from fighting than writing specs. Anyone else? https://github.com/xiatiandeairen/agent-quay' | python3 social-x/scripts/xlen.py
129/280 -
```

Exit codes:

| Script | Code | Meaning |
| --- | --- | --- |
| `data.py` | 0 / 1 | Done / the commit failed (error printed) |
| `recent_work.py` | 0 / 2 | Done / wrong usage, or `gh` not available in `remote` mode |
| `xlen.py` | 0 | Always (it only counts) |

## Your data

Your data lives outside this public repo, in `$SOCIAL_POST_DATA`, else `$XDG_DATA_HOME/social-post` (default `~/.local/share/social-post`). Each skill only touches its own platform's folder:

```text
x/
  accounts/<account>/
    profile.md      # facts and opinions (one per line, with date and source) and how you write
    ideas.md        # topic ideas
    drafts.md       # unsent drafts; posted ones move out, dropped ones are deleted
    posts.jsonl     # one line per posted item: draft, final text, goal, 24h/72h metrics, a one-line review
  materials.md      # posts you saved as references, original text only
reddit/
  accounts/<account>/   # same four files as above
  subs/<subreddit>.md   # rules (with date and source), posting thresholds, title patterns from hot posts
```

The folder is a local git repo: the skills commit to it after each write and create it on the first save. They never push it; whether and where you back it up is up to you.

## What it runs

- Reading only: the `twitter` CLI (`user`, `user-posts`, `tweet`, `feed`) for X, with `api.fxtwitter.com` as a fallback for single public posts (it sees which post was requested), and whatever Reddit reader the agent has. No write commands.
- `recent_work.py`: read-only `git` commands in the folders you name (`log`, `rev-list`, `remote get-url`, `for-each-ref`), and read-only `gh` calls (`repo view`, `repo list`, `api`) to label each repo public, private or other.
- `data.py`: `git init`, `add` and `commit` inside your data folder only.
- No telemetry. Drafts and records stay on your machine; text leaves it only when you post it yourself.

## Contributing

- Run `python3 -m unittest discover -s tests` before sending a change:

  ```console
  $ python3 -m unittest discover -s tests
  ........
  ----------------------------------------------------------------------
  Ran 8 tests in 0.944s

  OK
  ```

- When changing a skill, run the scenarios in its `evals/scenarios.md` before and after, and record whether each reached the expected behavior.

## License

Licensed under either of [Apache License, Version 2.0](LICENSE-APACHE) or [MIT license](LICENSE-MIT) at your option.
