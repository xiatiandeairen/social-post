# social-post

六个只能按名字调用的 skill（X 五个、Reddit 一个）加它们共用的脚本 `tools/`：给用户的 X、Reddit 账号准备内容，记下发出的内容和数据。

## 职责范围

准备能直接发出的文字、图和视频，并记下发出后的结果，归这里；任何会改动平台上内容的动作不归。

- 负责：
  - `social-x`：X 的总台，登记、看数据、建议用哪个；X 五个 skill 共用的规则 `common.md` 和脚本也在这里
  - `social-x-trend`：找热点，做出一条带视频或图的主帖
  - `social-x-reply`：找新帖写回复，处理评论
  - `social-x-promote`：推广用户的产品
  - `social-x-write`：把用户想说的写成帖子或 thread
  - `social-reddit`：Reddit 的帖子和回复，按版块规则对照，挑值得回复的帖子
  - `tools/`：两个 skill 共用的数据存取和近期工作素材；只服务 X 的脚本放 `social-x/scripts/`
- 不负责：
  - 发帖、回复、点赞、投票、私信：归用户
  - 亲身经历和数字：归用户，没有就问，不编
  - `social-x-promote`、`social-x-write` 和 `social-reddit` 的核心观点：归用户；`social-x-trend`、`social-x-reply` 的角度和梗由 agent 出，用户发出去就算认可
  - 产品卖给谁、主打什么：归用户或 `market-it`，`social-x-promote` 只在没有现成结论时补一句并请用户确认
  - 录产品演示：归 `demo-reel`
  - 读平台的工具（`twitter` 命令行、`agent-reach` 等）：归各自项目，读不到时请用户贴内容
  - 备份数据目录：归用户，这里只在本地提交

## 完成标准

`python3 -m unittest discover -s tests` 全过才算完成。改了某个 skill 的文字（`SKILL.md`、`common.md`、`patterns.md`、`voices/`）时，另把它 `evals/scenarios.md` 里相关的场景改前改后各跑一遍，结果追加到该文件的"运行记录"。

## 硬约束

- 仓库是公开的：用户的个人数据（profile、草稿、发帖记录、收录的素材、版块记录）只放在 `python3 tools/data.py dir` 给出的数据目录，不进仓库（`tests/test_tools.py` 的 `Repo` 按文件名检查，写进别的文件里的查不出）。
- 对外平台只读：skill 不发帖、点赞、投票、回复、私信，只用读取工具的读命令（`xread.py` 只拼读命令，有测试；skill 文字里的约束无检查）；`recent_work.py` 只跑只读的 `git`、`gh` 命令（无检查）。
- `data.py save` 只在数据目录里 `init`、`add`、`commit`，不推送（无检查；建议在 `tests/test_tools.py` 的 `Data` 用例里给数据仓库配一个 remote，断言 save 后 remote 没有新提交）。
- 脚本只输出事实，能不能用、怎么写的判断写在 `SKILL.md`（无检查）。

## 先问人

- 改数据目录的布局或记录字段（目录结构、`posts.jsonl` 的字段）：用户已有的数据在 XDG 目录里，不会跟着改。

## 做什么读什么

| 任务 | 读 |
| --- | --- |
| 改某个 skill 的行为 | 该 skill 的 `SKILL.md`、`evals/scenarios.md` |
| 改 X 五个 skill 都要守的规则 | `social-x/common.md`，改完五个 skill 的场景都受影响 |
| 改 X 的写法套路或语气模板 | `social-x-write/patterns.md`、`social-x-write/voices/` |
| 改脚本的参数、输出或退出码 | 脚本顶部的 docstring；调用方说明在 `social-x/common.md` 和 `social-reddit/SKILL.md` 的"数据"节 |

## 坑

- 跑场景时测试者读到了 `scenarios.md` 里的预期：结果不算独立，只把 `SKILL.md` 给测试者，不给场景文件。
- 移动 `tools/`、`social-x/` 或任何 skill 目录：各 `SKILL.md` 用 `$REPO`（skill 真实路径的上一级）找 `tools/` 和 `social-x/common.md`，层级一变就找不到。
