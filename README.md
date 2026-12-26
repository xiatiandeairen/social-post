<div align="center">

# social-post

**Agent skills that draft X and Reddit posts, and make YouTube videos and Xiaohongshu picture posts, for you to publish yourself.**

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
you    /social-x-reply
agent  Read the new posts from your list. 3 are worth a reply, all under an hour old:
       1  @...  12 minutes old, 8,400 views   "..."   why it fits: you run 5 agents yourself
       2  ...
       How to post: start with 1, a few minutes apart; copy commands and links are below.
you    (posts them) /social-x posted
agent  Found all 3 live and logged them. Come back this time tomorrow for the numbers.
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

You build things and want to talk about them on X or Reddit, but writing posts takes time. Asking a chatbot gives you generic copy that sounds like AI, invents numbers and ignores each community's rules. These skills give an agent (Claude Code or Codex) a way to draft like you and get better with each post:

| Problem | What social-post does |
| --- | --- |
| Drafts sound like AI and could come from anyone | When you write about yourself, the core take comes from your saved profile or from up to 3 questions. For trends and replies the agent finds the angle, but experiences and numbers are only ever your real ones |
| Made-up experiences and numbers | Every fact must trace to your profile, a public source (public and pushed commits, releases, web pages) or what you said this session. Private repos, unpushed commits and local files are listed for your OK first |
| Old or off-topic subjects | A trend comes with evidence: unrelated accounts posting about it in the last 48 hours, small accounts doing well with it, still growing now. If nothing qualifies, it says so |
| Reddit posts removed as self-promotion | It reads the subreddit rules first (or asks you to paste them) and maps every relevant rule to how the draft meets it |
| No idea what works for your account | It records what you posted, fills in 24h and 72h metrics, and compares which kind of post works; with too little data it reports numbers without a conclusion |

Boundary: the skills only prepare text, images and video, and keep records. They never post, like, vote, reply or send messages, and they never call the write commands of the tools they read with.

## Skills

The skill instructions are written in Chinese. Reddit drafts are written in the subreddit's own language.

| Skill | What it does |
| --- | --- |
| `social-x` | The hub for X: logs what you posted, fills in metrics, compares what works, suggests which skill to use today |
| `social-x-trend` | Rides a trend: finds a topic that is growing and shows the evidence, picks the script, makes the video or image, delivers 1 post |
| `social-x-reply` | Finds posts that are minutes old and growing, and writes 3 to 5 ranked replies; also handles comments you received |
| `social-x-promote` | Promotes your product: checks the positioning and the install first, then writes 1 post with a real demo |
| `social-x-write` | Writes what you want to say: an experience, an opinion, a thread, or a post built like one you admire |
| `social-reddit` | Drafts Reddit posts and replies for a given account following each subreddit's rules (2 versions, each with title, suggested flair and a rule check), picks other people's threads worth answering, and tracks how far a new account is from a subreddit's karma or age threshold |
| `social-youtube` | Makes an English YouTube video from topic to upload-ready file: finds a topic that can really be filmed, records real runs, writes the script in Chinese for your approval, says it in your cloned voice or a stock AI voice, cuts it, and has an agent that took no part review it. You normally stop 3 times: topic, script, film |
| `social-xiaohongshu` | The hub for Xiaohongshu (RedNote): sets up your profile on first use, remembers your preferences, tells where each post stands and which ones wait for you, logs the numbers afterwards |
| `social-xiaohongshu-post` | Makes a Xiaohongshu picture post, in Chinese, from topic to ready to publish: 3 topics, 3 versions of the text, the pictures (one can be a Live Photo), a new album in Photos, and steps to follow on your phone. An agent that took no part scores the text and the finished post. You normally stop 3 times: topic, text, whole post |
| `social-deputy` | Takes over once you know what to make, for a Xiaohongshu post or an X post. You approve a one-page brief, then the finished work. In between it works out the idea, the text and the pictures with the skills above, and shows each one to a reader and an editor that took no part in making it; what they send back is redone |

All of them are invoked by name only; the agent never starts them on its own.

## Quick start

```bash
git clone https://github.com/xiatiandeairen/social-post.git
cd social-post
mkdir -p ~/.claude/skills
for s in social-x social-x-trend social-x-reply social-x-promote social-x-write social-reddit social-youtube social-xiaohongshu social-xiaohongshu-post social-deputy; do
  ln -s "$PWD/$s" ~/.claude/skills/$s      # Codex: ~/.codex/skills/
done
```

Then in a session type `/social-x`, `/social-reddit`, `/social-youtube` or `/social-xiaohongshu` and say which account it is for and what you want. On first use the skill creates your data folder (see [Your data](#your-data)) and asks for what it does not know yet.

## Install

### Requirements

- Python 3.10 or later and `git`: for the helper scripts and the local data repo.
- [`gh`](https://cli.github.com/) logged in: to tell public repos from private ones, and for the `remote` mode of `recent_work.py`.
- For the `social-x` skills: finding new posts needs a logged-in `twitter` command-line reader (`feed`, `list`, `user`, `user-posts`, `tweet`). Metrics and replies of single public posts come from `api.fxtwitter.com`, a third-party service that needs no login. Put the people you follow for this in an X List and each run reads your account once instead of once per person.
- For the videos of the `social-x` skills, the agent uses whatever tools your machine has.
- For `social-youtube`: a Mac with Apple silicon, [`uv`](https://docs.astral.sh/uv/), `node` 22 or later, `ffmpeg` and Google Chrome. The first run downloads several GB of speech packages and models, and xterm.js at a pinned version.
- For `social-xiaohongshu-post`: a Mac, Google Chrome and `node` 22 or later; `ffmpeg` for moving pictures, and the Xcode command line tools (`swift`) to put pictures into Photos. The first run downloads the Noto Sans SC font, about 15 MB. Looking up similar posts needs a Xiaohongshu reader (for example `agent-reach`) logged in to a spare account of yours; without one it still works, and says its topics have no evidence.
- For `social-reddit`: any Reddit reader the agent has (for example `agent-reach` or a browser tool). Reddit often blocks automated reads; the skill then asks you to paste the content instead of retrying.

### Link the skills

Link each skill directory into your agent's skills folder, as in [Quick start](#quick-start). The five X skills share `social-x/common.md` and the scripts next to it; install the two Xiaohongshu skills together. `social-deputy` reads the X and Xiaohongshu skills from this checkout, linked or not. Keep the links pointing into this checkout: the skills resolve the link to find the shared files next to them.

## Usage

What you say, and what the skill does:

| You say | What happens |
| --- | --- |
| `/social-x` (nothing else) | Reports the account's state: metrics that are due, new comments, drafts waiting, followers. Then suggests which skill to use today |
| `/social-x-trend` | Needs nothing from you: the trend and its evidence, 1 post, a video or image. Says so when no trend qualifies |
| `/social-x-reply` | 3 to 5 replies ranked by how worthwhile they are, each with the post's age and views |
| `/social-x-promote <product>` | Asks you to confirm a one-line positioning the first time; then 1 post, demo material, and a first reply that carries the link |
| `/social-x-write` "Write about how I ..." | 2 drafts with different angles; asks before using anything from a private source |
| `/social-x-reply` "Here's a comment on my post: ..." | Reads the original post for context and writes the reply in your voice; for trolling or ads, tells you its judgment and lets you decide |
| `/social-x` "posted" | Checks the live version, moves the draft into the posted log, keeping both the draft and the final text, then saves |
| `/social-x` "Save this" (with a link, screenshot, text, or something you learned) | Keeps the original, checks its claims against first-hand sources, adds what holds up to your playbook, and tells you what it left out and why |
| `/social-reddit` "Post my project to Reddit, goal: users" | Asks or recommends 2 to 3 subreddits with reasons, reads their rules and hot posts (or asks you to paste them), then gives 2 drafts with a rule-by-rule check |
| `/social-reddit` "Save this" (with a link, screenshot, text, or something you learned) | Keeps the original, checks its claims, adds what holds up to your Reddit playbook, or to one subreddit's notes, and tells you what it left out and why |
| `/social-youtube` | Starts a new video with 2 to 3 topics, each with a real picture already shot. Stops for you at the topic, the script and the film |
| `/social-youtube` "continue" | Where each unfinished video stands and what is missing, read from its draft and files; then goes on with the latest one |
| `/social-youtube` "Save this" (with a link, screenshot, text, something you learned, or a published video's numbers) | Keeps the original, checks its claims, adds what holds up to your YouTube playbook, and tells you what it left out and why |
| `/social-youtube` "Is this one any good?" (with a video file) | Whether a viewer would finish it and where they would leave, what is not believable, the 3 things to change first |
| `/social-xiaohongshu` (nothing else) | Where each unfinished post stands and which ones wait for you; asks a few questions to set up on first use |
| `/social-xiaohongshu` "Make a post about ..." | Pick 1 of 3 topics, then 1 of 3 texts; it makes the pictures, shows you the whole post, and gives the steps to publish it |
| `/social-xiaohongshu` "Save this" (with a link, screenshot, text, or something you learned) | Keeps the original, checks its claims, adds what holds up to your Xiaohongshu playbook, and tells you what it left out and why |
| `/social-xiaohongshu` (with a screenshot of the stats) | Logs the numbers, says what worked and what did not, and the one thing to change next time |
| `/social-deputy` "Make an X post about ..., for ..." | A brief to approve: platform, reader, the one thing to say, what the reader should do, what may be used. Then the finished post, with its strongest and weakest point and the choice you are most likely to disagree with |
| `/social-deputy` "continue" | One line for each unfinished piece: where it stands and whether it waits for you; then goes on with the latest one |
| "Anything I can answer in r/... lately?" | Picks about 3 recent threads you can answer from experience, each with a link, why it fits you and a reply draft |

### Helper scripts

The skills call these; you can run them too. They report facts and leave the decisions to the agent.

```bash
python3 tools/data.py dir                         # print the data directory
python3 tools/data.py save -m "chore: log v2"     # commit changes in it to its local git repo; --only x commits one folder
python3 tools/data.py due                         # published posts whose numbers are still missing, and records that cannot be read
python3 tools/recent_work.py local --root DIR     # recent commits and tags of git repos under DIR, with visibility and pushed
python3 tools/recent_work.py remote               # recent commits and releases of your GitHub repos
python3 social-x/scripts/xlen.py FILE             # count a post the way X does
python3 social-x/scripts/xread.py hot --list ID   # posts of an X List from the last 48 hours, fastest growing first
python3 social-x/scripts/xread.py post LINK       # views, author followers and replies of single posts, no login
social-youtube/scripts/record.py OUT.json --type "CMD"   # record a real terminal run, to be replayed in a film
social-youtube/scripts/say.py VIDEO               # say a video's lines in its voice, and listen back to each
social-youtube/scripts/cut.py VIDEO               # draw the pictures to the voice and make the video
social-youtube/scripts/watch.py FILE OUTDIR       # a video as pictures and words, with empty, still and silent parts
social-xiaohongshu-post/scripts/shoot PAGE.html -o DIR     # a web page as Xiaohongshu pictures; reports cut-off text and the fonts used
social-xiaohongshu-post/scripts/to-photos ALBUM IMAGE...   # remove the location, then add to a new album in Photos
```

`xlen.py` counts a link as 23 and CJK or full-width characters as 2:

```console
$ printf 'Six agents on one Mac, and I spend more time stopping them from fighting than writing specs. Anyone else? https://github.com/xiatiandeairen/agent-quay' | python3 social-x/scripts/xlen.py
129/280 -
```

Exit codes:

| Script | Code | Meaning |
| --- | --- | --- |
| `data.py` | 0 / 1 | Done, also when something is due or unreadable / the changes are not saved, or `due` got a folder that is not there (error printed) |
| `recent_work.py` | 0 / 2 | Done / wrong usage, or `gh` not available in `remote` mode |
| `xlen.py` | 0 / 1 / 2 | Counted, whatever the length / a file could not be read / wrong usage |
| `xread.py` | 0 / 1 / 2 | At least one source was read (`read` counts each source, `failed` lists the rest) / none was / wrong usage |
| `record.py`, `say.py`, `cut.py`, `watch.py` | 0 / 1 / 2 | Done / not done, and the earlier file stays / wrong usage |
| `shoot`, `to-photos` | 0 / 1 | Done / not done, with the reason on stderr |

## Your data

Your data lives outside this public repo. Content and records are in `$SOCIAL_POST_DATA`, else `$XDG_DATA_HOME/social-post` (default `~/.local/share/social-post`). Each skill only touches its own platform's folder; `social-deputy` has its own and also writes where the platform skill it follows does:

```text
x/
  accounts/<account>/
    profile.md      # facts and opinions (one per line, with date and source), how you write
    ideas.md        # topic ideas
    drafts.md       # unsent drafts; posted ones move out, dropped ones are deleted
    posts.jsonl     # one line per posted item: which skill, draft, final text, 24h/72h metrics, a one-line review
    followers.jsonl # follower count, one line per day
  trend/<date-name>/    # script, source and result of each video or image (results stay out of git)
  promote/<product>.md  # positioning, limits, angles already used
  write/<date-name>/    # material, source and result of each post you wrote
  playbook.md           # what works on X, each with its evidence; used to write posts and to judge them
  sources/<date-name>/  # one thing you saved: the original pictures and text, and what checking it found
reddit/
  accounts/<account>/   # profile, ideas, drafts, posts
  subs/<subreddit>.md   # rules (with date and source), posting thresholds, title patterns from hot posts
  playbook.md           # what works on Reddit, each with its evidence; used to write posts and to judge them
  sources/<date-name>/  # what you gave it to learn from: the original, and what held up
youtube/
  about.md  topics.md  posts.jsonl   # your experiences and opinions, topic ideas, published videos
  playbook.md                        # what works on YouTube, each with its evidence; used to write scripts and to judge them
  sources/<date-name>/               # what you gave it to learn from: the original, and what held up
  voices/                            # your reference recordings (stay out of git)
  <number-name>/                     # one video: draft, lines, terminal takes, pictures, review, film (sound and film stay out of git)
xiaohongshu/
  ideas.md  checks.md  posts.jsonl   # topic ideas and your true stories, what you sent back before, published posts and numbers
  playbook.md                        # what works on Xiaohongshu, each with its evidence; used to write posts and to judge them
  sources/<date-name>/               # what you gave it to learn from: the original, and what held up
  posts/<date-name>/                 # one post: topic, text and scores, the web page in source/, the pictures in images/
deputy/
  <date-name>.md                     # one piece: the brief you approved, what the readers and editors said, what was decided for you
  samples/<platform>.md              # good and bad examples with the reason, and what you changed or sent back
```

The X, YouTube and Xiaohongshu skills keep your preferences and settings in `$XDG_CONFIG_HOME/social-post/<platform>/` (default `~/.config`), and files they can make again in `$XDG_CACHE_HOME/social-post/<platform>/` (default `~/.cache`).

The folder is a local git repo: the skills commit to it after each write and create it on the first save. They never push it; whether and where you back it up is up to you.

## What it runs

- Reading only: the `twitter` CLI (`feed`, `list`, `user`, `user-posts`, `tweet`) for X, through your logged-in account; `api.fxtwitter.com` for single public posts (no login; it sees which post was requested); and whatever Reddit reader the agent has. No write commands.
- `recent_work.py`: read-only `git` commands in the folders you name (`log`, `rev-list`, `remote get-url`, `for-each-ref`), and read-only `gh` calls (`repo view`, `repo list`, `api`) to label each repo public, private or other.
- `data.py`: `git init`, `add` and `commit` inside your data folder only.
- `social-youtube`: the programs you ask it to record; `ffmpeg`; Google Chrome without a window, to draw the pictures; speech models that run on your Mac. Downloads packages from PyPI and GitHub, models from Hugging Face, and xterm.js from npm. Your voice is not uploaded.
- `social-xiaohongshu-post`: Google Chrome without a window, to draw the pictures; `ffmpeg`; AppleScript, to make a new album in Photos and import the pictures into it, leaving existing albums alone. Downloads the font from GitHub.
- No telemetry. Drafts and records stay on your machine; text leaves it only when you post it yourself.

## Contributing

- Run `python3 -m unittest discover -s tests` before sending a change:

  ```console
  $ python3 -m unittest discover -s tests
  .........................................
  ----------------------------------------------------------------------
  Ran 41 tests in 27.531s

  OK
  ```

- When changing a skill, run the scenarios in its `evals/` before and after, and record whether each reached the expected behavior.

## License

Licensed under either of [Apache License, Version 2.0](LICENSE-APACHE) or [MIT license](LICENSE-MIT) at your option.
