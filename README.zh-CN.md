<div align="center">

# social-post

**替你写 X 和 Reddit 帖子草稿、做 YouTube 视频和小红书图文，由你自己发布的 agent skill。**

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
你     /social-x-reply
agent  读了名单里的新帖，3 条值得回，都是 1 小时内发的：
       1  @…  发了 12 分钟，8,400 次浏览   "……"   接得上的原因：你自己跑 5 个 agent
       2  ……
       怎么发：从第 1 条开始，每条隔几分钟；复制命令和原帖链接在下面。
你     （自己发完）/social-x 发了
agent  3 条都在线上找到，已登记。明天这时候来看数据。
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

你在做东西，想在 X 或 Reddit 上讲讲，但写帖子费时间；让聊天机器人写，出来的是一股 AI 味的套话，会编数字，也不管各个社区的规矩。这几个 skill 让 agent（Claude Code 或 Codex）照着你来写，并且越写越好：

| 问题 | social-post 怎么做 |
| --- | --- |
| 草稿一股 AI 味，谁都能发 | 写你自己的事时，核心观点来自已存的 profile，或先问你最多 3 个问题；蹭热点和回复时由 agent 出角度，但经历和数字只用你真实的 |
| 编造经历和数字 | 每条事实都能追到出处：你的 profile、公开来源（公开且已推送的提交、已发布的版本、公开网页）或你这次亲口说的；私有仓库、没推送的提交、本地文件先逐条列给你确认 |
| 话题过时或跑题 | 蹭热点时先给证据：最近 48 小时几个互不相关的账号在发、有小号也火、现在还在涨；没有够格的就直说，不硬凑 |
| Reddit 帖子被当成自我推广删掉 | 先读版块规则（读不到就请你贴），把相关的每条规则对照到草稿怎么满足 |
| 不知道什么写法对你的号有效 | 记下你发出的内容，回填 24 小时和 72 小时的数据；按内容类型比较哪类有效，数据太少时只报数字、不下结论 |

边界：skill 只准备文字、图和视频，并做记录。从不发帖、点赞、投票、回复或私信，也不调用读取工具的任何写命令。

## Skill 一览

skill 的说明用中文写成。Reddit 草稿按版块用的语言写。

| Skill | 做什么 |
| --- | --- |
| `social-x` | X 的总台：登记发出的内容、回填数据、比较哪类有效、建议今天用哪个 |
| `social-x-trend` | 蹭热度：找出正在涨的话题并给证据，定剧本，做视频或图，交 1 条主帖 |
| `social-x-reply` | 找刚发、正在涨的帖子，写好 3～5 条排好序的回复；也处理别人给你的评论 |
| `social-x-promote` | 推广你的产品：先确认定位和安装走得通，再写 1 条带真实演示的帖子 |
| `social-x-write` | 写你想说的：经历、观点、素材、thread，或模仿某条帖子的结构 |
| `social-reddit` | 给指定 Reddit 账号按版块规则写帖子和回复（每次 2 版，各附标题、建议的 flair 和规则对照），挑出值得去回复的别人的帖子，并报出新号离版块的 karma 或注册时长门槛还差多少 |
| `social-youtube` | 把一条英文 YouTube 视频从选题做到能上传：找真能拍出来的题，录真实运行，先写中文稿给你审，用你的克隆声或现成 AI 声念，剪成片，再让没参与的 agent 评审。你通常只停 3 次：选题、审稿、审片 |
| `social-xiaohongshu` | 小红书的总台：第一次用时建档，记住你的偏好，说出每篇走到哪、哪篇在等你，发后记数据 |
| `social-xiaohongshu-post` | 把一篇小红书图文从选题做到能发布：3 个题、3 版文案，出图（可以带一张实况图），放进"照片"的新相簿，再给一份照着就能发的步骤。文案和成品先由没参与的 agent 打分。你通常停 3 次：选题、文案、整篇 |
| `social-deputy` | 你定好做什么之后，把一篇小红书或 X 接过去做完。你批一页委托书，再验收成品；中间它用上面的 skill 想点子、写文案、做图，每一样都交给没参与制作的读者和主编看，打回的重做 |

所有 skill 都只能按名字调用，agent 不会自己启动它们。

## 快速开始

```bash
git clone https://github.com/xiatiandeairen/social-post.git
cd social-post
mkdir -p ~/.claude/skills
for s in social-x social-x-trend social-x-reply social-x-promote social-x-write social-reddit social-youtube social-xiaohongshu social-xiaohongshu-post social-deputy; do
  ln -s "$PWD/$s" ~/.claude/skills/$s      # Codex：~/.codex/skills/
done
```

然后在会话里输入 `/social-x`、`/social-reddit`、`/social-youtube` 或 `/social-xiaohongshu`，说清写给哪个号、想做什么。第一次用时 skill 会建好你的数据目录（见[你的数据](#你的数据)），并问它还不知道的信息。

## 安装

### 环境要求

- Python 3.10 及以上和 `git`：辅助脚本和本地数据仓库要用。
- 已登录的 [`gh`](https://cli.github.com/)：区分仓库公开还是私有，以及 `recent_work.py` 的 `remote` 模式。
- `social-x` 系列：找新帖要一个已登录的 `twitter` 命令行读取工具（用到 `feed`、`list`、`user`、`user-posts`、`tweet`）。单条公开帖子的数据和回复走第三方服务 `api.fxtwitter.com`，不用登录。建一个 X List 放你关注的人，每次就只用你的账号读一次，不用逐个读。
- `social-x` 系列做视频时，agent 用你机器上已有的工具。
- `social-youtube`：Apple 芯片的 Mac、[`uv`](https://docs.astral.sh/uv/)、`node` 22 及以上、`ffmpeg`、Google Chrome。第一次运行会下载几 GB 的语音依赖和模型，以及固定版本的 xterm.js。
- `social-xiaohongshu-post`：Mac、Google Chrome、`node` 22 及以上；做动图还要 `ffmpeg`，放进"照片"还要 Xcode 命令行工具（`swift`）。第一次出图会下载约 15 MB 的思源黑体。找同类笔记要一个能读小红书的工具（例如 `agent-reach`），用你自己登录的小号；没有也能用，只是选题会标明没有证据。
- `social-reddit`：agent 手上任何能读 Reddit 的工具（比如 `agent-reach` 或浏览器工具）。Reddit 常拦自动访问，读不到时 skill 不重试，改为请你贴内容。

### 链接 skill

按[快速开始](#快速开始)把每个 skill 目录软链到 agent 的 skills 目录。X 的五个 skill 共用 `social-x/common.md` 和里面的脚本；小红书的两个要一起装。`social-deputy` 直接读这个仓库里 X 和小红书的 skill，它们装没装都行。软链要指向这个仓库里的目录：skill 靠解开软链找到旁边共用的文件。

## 用法

你说什么，skill 做什么：

| 你说 | 会发生什么 |
| --- | --- |
| `/social-x`（不说别的） | 报出这个号的状况：到点的数据、新评论、待发草稿、粉丝数，再建议今天用哪个命令 |
| `/social-x-trend` | 不用给任何东西：热点和证据，1 条主帖，视频或图；没有够格的热点就直说 |
| `/social-x-reply` | 3～5 条回复，按值得发的程度排，各附原帖发了多久、多少浏览 |
| `/social-x-promote <产品>` | 第一次先请你确认一句定位；然后 1 条帖子、演示素材、放链接的第一条回复 |
| `/social-x-write` "写写我……" | 2 版不同切入点的草稿；私有来源先问你能不能用 |
| `/social-x-reply` "我帖子下有条评论：……" | 读原帖上下文，按你的语气写好回复；挑衅、引战或广告，告诉你它的判断，由你决定 |
| `/social-x` "发了" | 核对线上版本，把草稿移进已发记录，草稿原文和最终版都留着，再保存 |
| `/social-x` "收录这个"（附链接、截图、文字，或你自己的一条经验） | 原样存下，对照一手来源核实，站得住的收进经验手册，告诉你哪些没收、为什么 |
| `/social-reddit` "把我的项目发到 Reddit，目标带用户" | 问版块，或推荐 2～3 个并给理由；读规则和热帖（读不到就请你贴），然后给 2 版草稿，附逐条规则对照 |
| `/social-reddit` "收录这个"（附链接、截图、文字，或你自己的一条经验） | 原样存下，核实里面的说法，站得住的收进 Reddit 经验手册，只管一个版块的记进那个版块，告诉你哪些没收、为什么 |
| `/social-youtube` | 开一条新视频：给 2～3 个题，每个都已经拍了一个真实画面。选题、稿子、成片三处停下等你 |
| `/social-youtube 继续` | 从草稿和文件里看出每条没做完的视频走到哪、缺什么，再接着做最近那条 |
| `/social-youtube` "收录这个"（附链接、截图、文字、你自己的一句经验，或某条发布后的数据） | 原样存好，核实里面的说法，站得住的并进你的 YouTube 经验手册，说清哪些没收、为什么 |
| `/social-youtube` "看看这个视频行不行"（附视频文件） | 观众会不会看完、从哪里想走，哪句不可信，最该先改的 3 处 |
| `/social-xiaohongshu`（不说别的） | 列出没发完的各篇走到哪、哪篇在等你；第一次用先问几个问题建档 |
| `/social-xiaohongshu` "做一篇……" | 3 个题选 1 个，3 版文案选 1 版，做好图给你看整篇，最后给发布步骤 |
| `/social-xiaohongshu` "收录这个"（附链接、截图、文字，或你自己的一条经验） | 原样存下，核实里面的说法，站得住的收进小红书经验手册，告诉你哪些没收、为什么 |
| `/social-xiaohongshu`（附后台截图） | 记下这篇的数据，说哪里好、哪里差，下一篇重点改哪一处 |
| `/social-deputy` "做一条 X，讲……，给……看" | 先给一份委托书请你批：平台、给谁看、讲哪一件事、想让他做什么、能用什么素材。然后是成品，附最强和最弱的一处、你最可能不同意的一个决定 |
| `/social-deputy` "继续" | 没做完的每件一行：到哪一步、要不要你做事；再接着做最近那件 |
| "最近 r/... 有什么我能答的？" | 挑出 3 个左右你能用亲身经历回答的帖子，各附链接、为什么适合你答、一份回复草稿 |

### 辅助脚本

skill 会调用它们，你也可以自己跑。脚本只给事实，判断交给 agent。

```bash
python3 tools/data.py dir                         # 输出数据目录
python3 tools/data.py save -m "chore: log v2"     # 把数据目录的改动提交进它的本地 git 仓库；--only x 只提交一个文件夹
python3 tools/data.py due                         # 列出还没补数据的已发内容，和读不出的记录
python3 tools/recent_work.py local --root DIR     # DIR 下各 git 仓库最近的提交和 tag，带是否公开、是否已推送
python3 tools/recent_work.py remote               # 你在 GitHub 上各仓库最近的提交和发版
python3 social-x/scripts/xlen.py FILE             # 按 X 的规则算字数
python3 social-x/scripts/xread.py hot --list ID   # X List 里最近 48 小时的帖子，涨得快的在前
python3 social-x/scripts/xread.py post LINK       # 单条帖子的浏览、作者粉丝数和回复，不用登录
social-youtube/scripts/record.py OUT.json --type "CMD"   # 录一次真实的终端运行，放进片子里重放
social-youtube/scripts/say.py VIDEO               # 用这条视频的声音念台词，再逐句反听
social-youtube/scripts/cut.py VIDEO               # 按旁白画出画面，合成视频
social-youtube/scripts/watch.py FILE OUTDIR       # 把视频变成图和文字，标出空屏、静止、没声音的时段
social-xiaohongshu-post/scripts/shoot PAGE.html -o DIR     # 把网页出成小红书的图，报出被截断的字和实际用到的字体
social-xiaohongshu-post/scripts/to-photos ALBUM IMAGE...   # 去掉拍摄位置，放进"照片"的一个新相簿
```

`xlen.py` 把链接算 23，中日韩和全角字符算 2：

```console
$ printf 'Six agents on one Mac, and I spend more time stopping them from fighting than writing specs. Anyone else? https://github.com/xiatiandeairen/agent-quay' | python3 social-x/scripts/xlen.py
129/280 -
```

退出码：

| 脚本 | 退出码 | 含义 |
| --- | --- | --- |
| `data.py` | 0 / 1 | 完成，有要补的或读不出的也算 / 改动没存进去，或 `due` 给的文件夹不存在（会打印错误） |
| `recent_work.py` | 0 / 2 | 完成 / 用法错误，或 `remote` 模式下 `gh` 不可用 |
| `xlen.py` | 0 / 1 / 2 | 算完了，超没超都算 / 文件读不了 / 用法错误 |
| `xread.py` | 0 / 1 / 2 | 至少读到一个来源（没读到的列在 `failed`，各来源条数在 `read`）/ 一个都没读到 / 用法错误 |
| `record.py`、`say.py`、`cut.py`、`watch.py` | 0 / 1 / 2 | 完成 / 没做成，之前的文件还在 / 用法错误 |
| `shoot`、`to-photos` | 0 / 1 | 完成 / 没做成，原因在 stderr |

## 你的数据

你的数据不放在这个公开仓库里。内容和记录放在 `$SOCIAL_POST_DATA`，没设时放 `$XDG_DATA_HOME/social-post`（默认 `~/.local/share/social-post`）。每个 skill 只碰自己平台的目录；`social-deputy` 有自己的，也按它照做的平台 skill 写平台的目录：

```text
x/
  accounts/<账号>/
    profile.md      # 事实和观点（一条一行，带日期和出处）、说话方式
    ideas.md        # 选题池
    drafts.md       # 还没发的草稿；发出的移走，放弃的删掉
    posts.jsonl     # 发出的每条一行：来自哪个命令、草稿原文、最终版、24h/72h 数据、一行复盘
    followers.jsonl # 每天一行粉丝数
  trend/<日期-名字>/  # 每条视频或图的剧本、源码和成片（成片不进 git）
  promote/<产品>.md   # 定位、限制、用过的角度
  write/<日期-名字>/  # 自己写的每条帖子的素材、源码和成片
  playbook.md         # 经验手册：X 上怎么做有效，每条带依据；写稿时参考，评审时拿来判稿
  sources/<日期-名字>/  # 你给的一份素材：原图、原文和核实结果
reddit/
  accounts/<账号>/      # profile、ideas、drafts、posts
  subs/<版块>.md        # 版块规则（带日期和来源）、发帖门槛、热帖里有效的标题写法
  playbook.md           # 经验手册：Reddit 上怎么做有效，每条带依据；写稿时参考，评审时拿来判稿
  sources/<日期-名字>/  # 你给的素材：原文，和核实的结果
youtube/
  about.md  topics.md  posts.jsonl   # 你的经历和观点、题库、已发布的视频
  playbook.md                        # 经验手册：YouTube 上怎么做有效，每条带依据；写稿时参考，评审时拿来判稿
  sources/<日期-名字>/               # 你给的素材：原件，和核实的结果
  voices/                            # 你的参考录音（不进 git）
  <编号-名字>/                       # 一条视频：草稿、台词、终端录制、画面、评审、成片（声音和成片不进 git）
xiaohongshu/
  ideas.md  checks.md  posts.jsonl   # 题库和你的真事、你打回过的要求、已发布的笔记和数据
  playbook.md                        # 经验手册：小红书上怎么做有效，每条带依据；写稿时参考，打分时拿来判稿
  sources/<日期-名字>/               # 你给的素材：原文，和核实的结果
  posts/<日期-名字>/                 # 一篇：选题、文案、分数，source/ 里的网页，images/ 里的成品图
deputy/
  <日期>-<名字>.md                   # 一件活：你批的委托书、读者和主编说了什么、替你定了什么
  samples/<平台>.md                  # 好的和不好的作品，各附原因；你改过、打回过什么
```

X、YouTube 和小红书的偏好设置放在 `$XDG_CONFIG_HOME/social-post/<平台>/`（默认 `~/.config`），能重新生成的文件放在 `$XDG_CACHE_HOME/social-post/<平台>/`（默认 `~/.cache`）。

这个目录是一个本地 git 仓库：skill 每次写完数据就提交一次，第一次保存时自动建仓库。skill 从不推送它；要不要备份、备份到哪里由你决定。

## 它会运行什么

- 只读：X 用 `twitter` 命令行（`feed`、`list`、`user`、`user-posts`、`tweet`），走你登录的账号；读单条公开帖子用 `api.fxtwitter.com`（不登录，对方能看到请求了哪条帖子）；Reddit 用 agent 手上的读取工具。不用任何写命令。
- `recent_work.py`：在你指定的目录里跑只读的 `git` 命令（`log`、`rev-list`、`remote get-url`、`for-each-ref`），以及只读的 `gh` 调用（`repo view`、`repo list`、`api`），给每个仓库标上公开、私有或其他。
- `data.py`：只在你的数据目录里跑 `git init`、`add`、`commit`。
- `social-youtube`：你让它录的程序；`ffmpeg`；不开窗口的 Google Chrome（画画面用）；在你的 Mac 上运行的语音模型。会从 PyPI 和 GitHub 下载依赖，从 Hugging Face 下载模型，从 npm 下载 xterm.js。你的声音不会上传。
- `social-xiaohongshu-post`：不开窗口的 Google Chrome（出图用）；`ffmpeg`；用 AppleScript 在"照片"里建一个新相簿并导入图片，不碰已有的相簿。字体从 GitHub 下载。
- 没有遥测。草稿和记录都留在你的机器上；文字只在你自己发出时才离开。

## 参与开发

- 提交改动前跑 `python3 -m unittest discover -s tests`：

  ```console
  $ python3 -m unittest discover -s tests
  .........................................
  ----------------------------------------------------------------------
  Ran 41 tests in 27.531s

  OK
  ```

- 改 skill 时，改前改后各跑一遍它 `evals/` 里的场景，记下每条是否达到预期。

## 许可证

可任选 [Apache License, Version 2.0](LICENSE-APACHE) 或 [MIT license](LICENSE-MIT)。
