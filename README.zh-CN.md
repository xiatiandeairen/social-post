<div align="center">

# social-post

**替你写 X 和 Reddit 帖子草稿、由你自己发出的 agent skill。**

草稿建立在你自己的观点、说话方式和发帖记录上，复制就能发。<br>
这里的 skill 都不会替你发帖、点赞、投票或回复。

[![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-d97757)](#安装)
[![Codex skill](https://img.shields.io/badge/Codex-skill-412991)](#安装)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776ab?logo=python&logoColor=white)](#环境要求)
[![License](https://img.shields.io/badge/license-MIT%20%2F%20Apache--2.0-blue)](#许可证)

[English](README.md) · 简体中文

[快速开始](#快速开始) · [用法](#用法) · [你的数据](#你的数据) · [它会运行什么](#它会运行什么)

</div>

<br>

```text
你     /social-x  给我的主号写一条同时跑 6 个 agent 的，目标互动。
agent  账号：已读简介和最近 20 条帖子。昨天那条已满 24 小时，数据已记下。
       有 2 条待发草稿。profile 里还没有你对 agent 互相打架的看法，先问三个问题：
       1. 你觉得大多数人的配置哪里做错了？……
你     （回答）
agent  已记入 profile："……"
       10 个角度按四问打分，写了得分最高的 3 个：
       v1  得分 7/8  241/280  热点出处：3 小时前的一条讨论  为什么能火 / 风险
       v2  ……
       v3  ……
       需要你确认的出处：1 个私有仓库里的提交（见下方）。
```

<sub>示意对话，按 skill 说明写成，不是录屏；草稿有删节。真实演示还没有。</sub>

## 目录

- [为什么需要 social-post](#为什么需要-social-post)
- [Skill 一览](#skill-一览)
- [快速开始](#快速开始)
- [安装](#安装)
- [用法](#用法)
- [你的数据](#你的数据)
- [它会运行什么](#它会运行什么)
- [参与开发](#参与开发)
- [许可证](#许可证)

## 为什么需要 social-post

你在做东西，想在 X 或 Reddit 上讲讲，但写帖子费时间；让聊天机器人写，出来的是一股 AI 味的套话，会编数字，也不管各个社区的规矩。这两个 skill 让 agent（Claude Code 或 Codex）照着你来写，并且越写越好：

| 问题 | social-post 怎么做 |
| --- | --- |
| 草稿一股 AI 味，谁都能发 | 每条草稿的核心观点来自你：来自已存的 profile，或先问你 1～3 个问题；你没回答时只交付问题 |
| 编造经历和数字 | 每条事实都能追到出处：你的 profile、公开来源（公开且已推送的提交、已发布的版本、公开网页）或你这次亲口说的；私有仓库、没推送的提交、本地文件先逐条列给你确认 |
| 话题过时或跑题 | X 的话题来自你的读者圈最近 48 小时真实在讨论的（你的截图、经你同意读的时间线、你的选题池） |
| Reddit 帖子被当成自我推广删掉 | 先读版块规则（读不到就请你贴），把相关的每条规则对照到草稿怎么满足 |
| 不知道什么写法对你的号有效 | 记下你发出的内容，回填 24 小时和 72 小时的数据；带数据的帖子满 3 条后，每版新草稿都用你自己的数据和改稿习惯说明为什么这么写 |

边界：skill 只准备文字、做记录。从不发帖、点赞、投票、回复或私信，也不调用读取工具的任何写命令。

## Skill 一览

skill 的说明用中文写成。Reddit 草稿按版块用的语言写。

| Skill | 做什么 |
| --- | --- |
| `social-x` | 给指定 X 账号写帖子、thread 和评论回复：每次 3 版，每版附热点出处、角度得分、字数和风险；记录发出的内容和数据 |
| `social-reddit` | 给指定 Reddit 账号按版块规则写帖子和回复（每次 2 版，各附标题、建议的 flair 和规则对照），挑出值得去回复的别人的帖子，并报出新号离版块的 karma 或注册时长门槛还差多少 |

两个 skill 都只能按名字调用，agent 不会自己启动它们。

## 快速开始

```bash
git clone https://github.com/xiatiandeairen/social-post.git
cd social-post
ln -s "$PWD/social-x" ~/.claude/skills/social-x            # Codex：~/.codex/skills/
ln -s "$PWD/social-reddit" ~/.claude/skills/social-reddit
```

然后在会话里输入 `/social-x` 或 `/social-reddit`，说清写给哪个号、想做什么。第一次用时 skill 会建好你的数据目录（见[你的数据](#你的数据)），并问它还不知道的信息。

## 安装

### 环境要求

- Python 3.10 及以上和 `git`：辅助脚本和本地数据仓库要用。
- 已登录的 [`gh`](https://cli.github.com/)：区分仓库公开还是私有，以及 `recent_work.py` 的 `remote` 模式。
- `social-x`：一个 `twitter` 命令行读取工具（skill 用到 `user`、`user-posts`、`tweet`、`feed`）。没有的话，给它链接，它仍能通过第三方服务 `api.fxtwitter.com` 读到单条公开帖子和部分回复；其余内容由你贴给它。
- `social-reddit`：agent 手上任何能读 Reddit 的工具（比如 `agent-reach` 或浏览器工具）。Reddit 常拦自动访问，读不到时 skill 不重试，改为请你贴内容。

### 链接 skill

按[快速开始](#快速开始)把每个 skill 目录软链到 agent 的 skills 目录。软链要指向这个仓库里的目录：skill 靠解开软链找到旁边共用的 `tools/`。

## 用法

你说什么，skill 做什么：

| 你说 | 会发生什么 |
| --- | --- |
| `/social-x`（不说别的） | 报出这个号的状况：满 24 小时或 72 小时、已回填数据的帖子，新评论和回复草稿，待发草稿，选题池；再问这次做什么 |
| "给主号写一条关于 X 的，目标互动" | 读这个号的简介和最近的帖子，缺热点来源和你的观点时先要，然后给 3 版带得分和出处的草稿 |
| "我帖子下有条评论：……" | 读原帖上下文，按你的语气给 2 版回复草稿；挑衅、引战或广告，告诉你它的判断，由你决定 |
| "v2 发了，改了第一句" | 把草稿移进已发记录，草稿原文和最终版都留着，再保存 |
| "收录这条"（附截图或原文） | 把原文追加到参考素材 |
| `/social-reddit` "把我的项目发到 Reddit，目标带用户" | 问版块，或推荐 2～3 个并给理由；读规则和热帖（读不到就请你贴），然后给 2 版草稿，附逐条规则对照 |
| "最近 r/... 有什么我能答的？" | 挑出 3 个左右你能用亲身经历回答的帖子，各附链接、为什么适合你答、一份回复草稿 |

### 辅助脚本

skill 会调用它们，你也可以自己跑。脚本只给事实，判断交给 agent。

```bash
python3 tools/data.py dir                         # 输出数据目录
python3 tools/data.py save -m "chore: log v2"     # 把数据目录的改动提交进它的本地 git 仓库
python3 tools/recent_work.py local --root DIR     # DIR 下各 git 仓库最近的提交和 tag，带是否公开、是否已推送
python3 tools/recent_work.py remote               # 你在 GitHub 上各仓库最近的提交和发版
python3 social-x/scripts/xlen.py FILE             # 按 X 的规则算字数
```

`xlen.py` 把链接算 23，中日韩和全角字符算 2：

```console
$ printf 'Six agents on one Mac, and I spend more time stopping them from fighting than writing specs. Anyone else? https://github.com/xiatiandeairen/agent-quay' | python3 social-x/scripts/xlen.py
129/280 -
```

退出码：

| 脚本 | 退出码 | 含义 |
| --- | --- | --- |
| `data.py` | 0 / 1 | 完成 / 提交失败（会打印错误） |
| `recent_work.py` | 0 / 2 | 完成 / 用法错误，或 `remote` 模式下 `gh` 不可用 |
| `xlen.py` | 0 | 总是 0（只算字数） |

## 你的数据

你的数据不放在这个公开仓库里，放在 `$SOCIAL_POST_DATA`，没设时放 `$XDG_DATA_HOME/social-post`（默认 `~/.local/share/social-post`）。每个 skill 只碰自己平台的目录：

```text
x/
  accounts/<账号>/
    profile.md      # 事实和观点（一条一行，带日期和出处）、说话方式
    ideas.md        # 选题池
    drafts.md       # 还没发的草稿；发出的移走，放弃的删掉
    posts.jsonl     # 发出的每条一行：草稿原文、最终版、目标、24h/72h 数据、一行复盘
  materials.md      # 你收录的参考帖子，只存原文
reddit/
  accounts/<账号>/      # 同上四个文件
  subs/<版块>.md        # 版块规则（带日期和来源）、发帖门槛、热帖里有效的标题写法
```

这个目录是一个本地 git 仓库：skill 每次写完数据就提交一次，第一次保存时自动建仓库。skill 从不推送它；要不要备份、备份到哪里由你决定。

## 它会运行什么

- 只读：X 用 `twitter` 命令行（`user`、`user-posts`、`tweet`、`feed`），读不到单条公开帖子时改用 `api.fxtwitter.com`（对方能看到请求了哪条帖子）；Reddit 用 agent 手上的读取工具。不用任何写命令。
- `recent_work.py`：在你指定的目录里跑只读的 `git` 命令（`log`、`rev-list`、`remote get-url`、`for-each-ref`），以及只读的 `gh` 调用（`repo view`、`repo list`、`api`），给每个仓库标上公开、私有或其他。
- `data.py`：只在你的数据目录里跑 `git init`、`add`、`commit`。
- 没有遥测。草稿和记录都留在你的机器上；文字只在你自己发出时才离开。

## 参与开发

- 提交改动前跑 `python3 -m unittest discover -s tests`：

  ```console
  $ python3 -m unittest discover -s tests
  ........
  ----------------------------------------------------------------------
  Ran 8 tests in 0.944s

  OK
  ```

- 改 skill 时，改前改后各跑一遍它的 `evals/scenarios.md` 里的场景，记下每条是否达到预期。

## 许可证

可任选 [Apache License, Version 2.0](LICENSE-APACHE) 或 [MIT license](LICENSE-MIT)。
