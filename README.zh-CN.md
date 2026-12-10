# social-post

[English](README.md)

个人用的 Claude Code / Codex skill：替你准备社媒内容，由你自己发。每个平台一个 skill；这里的 skill 都不会替你发帖、点赞或回复。

| Skill | 做什么 |
| --- | --- |
| `social-x` | 给指定 X 账号写帖子、thread 和评论回复，从真实热门帖子里提炼套路，回填你发出帖子的数据 |
| `social-reddit` | 给指定 Reddit 账号写帖子和回复，按版块规则来；挑出值得去回复的别人的帖子 |

## 安装

把每个 skill 目录软链到 skills 目录，在会话里输入名字调用（比如 `/social-x`）：

```bash
ln -s "$PWD/social-x" ~/.claude/skills/social-x         # Codex：~/.codex/skills/
ln -s "$PWD/social-reddit" ~/.claude/skills/social-reddit
```

你自己的数据（样本库、已发帖子的数据）不放在这个公开仓库里，放在 `~/.local/share/social-post` 这个私有 git 仓库（可用 `$SOCIAL_POST_DATA` 改路径）。先建一个空的私有仓库并 clone 到那里，skill 每次写完数据会提交并推送：

```bash
git clone <你的私有数据仓库> ~/.local/share/social-post
```

## 目录

- `social-x/`：X 的 skill，含套路和语气档案。
- `social-reddit/`：Reddit 的 skill；版块规则现读（读不到就请你贴），不建样本库。
- `tools/recent_work.py`：列出你最近的提交、tag 和发版，并标出每个仓库公开还是私有，所有 skill 共用。
- `tools/data.py`：给出数据目录并保存（提交并推送），所有 skill 共用。
- 测试：`python3 -m unittest discover -s tests`。
