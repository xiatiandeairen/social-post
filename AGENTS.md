# social-post

十个只能按名字调用的 skill（X 五个、Reddit 一个、YouTube 一个、小红书两个、跨平台把关一个）加它们共用的脚本 `tools/`：给用户的 X、Reddit、YouTube、小红书账号准备内容，记下发出的内容和数据。

## 职责范围

准备能直接发出的文字、图和视频，并记下发出后的结果，归这里；任何会改动平台上内容的动作不归。

- 负责：
  - `social-x`：X 的总台，登记、看数据、建议用哪个，把用户给的素材收进经验手册；X 五个 skill 共用的规则 `common.md`、卡口 `references/review.md` 和脚本也在这里
  - `social-x-trend`：找热点，做出一条带视频或图的主帖
  - `social-x-reply`：找新帖写回复，处理评论
  - `social-x-promote`：推广用户的产品
  - `social-x-write`：把用户想说的写成帖子或 thread
  - `social-reddit`：Reddit 的帖子和回复，按版块规则对照，挑值得回复的帖子，把用户给的素材收进经验手册；卡口在它的 `references/review.md`
  - `social-youtube`：YouTube 视频从选题做到能上传，把用户给的素材收进经验手册，自带录终端、念旁白、剪片、看片四个脚本；卡口在它的 `references/gate.md`
  - `social-xiaohongshu`：小红书的总台，建档、偏好、看各篇走到哪、发后记数据，把用户给的素材收进经验手册；小红书 skill 共用的规则和打分表在它的 `references/`
  - `social-xiaohongshu-post`：一篇小红书图文从选题、文案、做图到能发布，自带出图、导入"照片"两个脚本。以后做视频另开一个 skill，不混进来
  - `social-deputy`：方向定好之后，把一篇小红书或 X 做到能发布：立委托书、派读者和主编评审、代用户在中间拍板；怎么做内容照各平台 skill，它只管把关
  - `tools/`：几个 skill 共用的数据存取和近期工作素材；只服务一个平台的脚本放各自 skill 的 `scripts/`
- 不负责：
  - 发帖、上传视频、回复、点赞、投票、私信：归用户
  - 亲身经历和数字：归用户，没有就问，不编
  - `social-x-promote`、`social-x-write` 和 `social-reddit` 的核心观点：归用户；`social-x-trend`、`social-x-reply` 的角度和梗由 agent 出，用户发出去就算认可
  - 产品卖给谁、主打什么：归用户或 `market-it`，`social-x-promote` 只在没有现成结论时补一句并请用户确认
  - 录产品演示：归 `demo-reel`
  - 读平台的工具（`twitter` 命令行、`agent-reach` 等）：归各自项目，读不到时请用户贴内容
  - 备份数据目录：归用户，这里只在本地提交

## 完成标准

`python3 -m unittest discover -s tests` 全过才算完成。改了某个 skill 的文字（`SKILL.md`、`common.md`、`references/`、`voices/`）时，另把它 `evals/scenarios.md` 里相关的场景改前改后各跑一遍，结果追加到该文件的"运行记录"；`social-youtube`、`social-xiaohongshu`、`social-xiaohongshu-post`、`social-deputy` 的场景在 `evals/evals.json`，用 `skill-eval` 或子 agent 跑。

## 硬约束

- 仓库是公开的，个人数据一律不进仓库，按 XDG 分类存放：内容和记录在 data（`python3 tools/data.py dir`），偏好和设置在 config（`~/.config/social-post/`），能重新生成的在 cache（`~/.cache/social-post/`）。每个平台，以及跨平台的 `social-deputy`（文件夹叫 `deputy/`），在三处各用自己的文件夹。Reddit 没有设置，账号的事实和说话方式在 data 的 `profile.md`（`tests/test_tools.py` 的 `Repo` 按文件名，以及 `deputy/`、`samples/` 文件夹名检查，写进别的文件里的查不出）。
- 对外平台只读：skill 不发帖、点赞、投票、回复、私信，只用读取工具的读命令（`xread.py` 只拼读命令，有测试；skill 文字里的约束无检查）；`recent_work.py` 只跑只读的 `git`、`gh` 命令（无检查）。
- `data.py save` 只在数据目录里 `init`、`add`、`commit`，不推送；`youtube/` 下的声音、录像、成片不提交（有测试）。不推送这条无检查（建议在 `tests/test_tools.py` 的 `Data` 用例里给数据仓库配一个 remote，断言 save 后 remote 没有新提交）。
- `data.py save --only <文件夹>` 只提交那个平台或 `deputy` 的目录；不带 `--only` 提交全部，别的会话没写完的也会一起进去，所以 skill 里都要带（有测试）。
- 图里的拍摄位置去不掉就不导入"照片"；测试只对着假的"照片"程序跑，绝不碰用户的图库（有测试）。
- 脚本只输出事实，能不能用、怎么写的判断写在 `SKILL.md`（无检查）。

## 先问人

- 改 data、config 的布局或字段（目录结构、`posts.jsonl`、`settings.md`、`voices.json`、`lines.json`、`post.md`、`checks.md`、`x/playbook.md`、`xiaohongshu/playbook.md`、`reddit/playbook.md`、`youtube/playbook.md`、`source.md`）：用户已有的数据在 XDG 目录里，不会跟着改。

## 做什么读什么

| 任务 | 读 |
| --- | --- |
| 改某个 skill 的行为 | 该 skill 的 `SKILL.md`、`evals/scenarios.md`（`social-youtube`、`social-deputy` 和小红书两个是 `evals/evals.json`） |
| 改 X 五个 skill 都要守的规则 | `social-x/common.md`，改完五个 skill 的场景都受影响 |
| 改小红书 skill 都要守的规则、存储和进度 | `social-xiaohongshu/references/common.md` |
| 改小红书的打分 | `social-xiaohongshu/references/review.md` 和 `social-xiaohongshu-post/SKILL.md` 的"打分"节，改完跑 `evals.json` 的 P2：已知好坏的三版要分得开 |
| 改小红书怎么收素材 | `social-xiaohongshu/SKILL.md` 的「收素材」。经验在用户 data 的 `xiaohongshu/playbook.md`，不在仓库里；各平台的收录规则各写各的，不共用 |
| 改 `social-deputy` 怎么评审、什么算好 | `social-deputy/references/`：`judge.md` 管怎么判，`xiaohongshu.md`、`x.md` 管平台标准。它不用小红书的打分表，那张只在单独用 `social-xiaohongshu-post` 时用。改完重新确认已知好坏分得开，再跑 `evals.json` 的 D2、D3 |
| 改 X 的卡口：怎么审、怎样算过 | `social-x/references/review.md`，改完重新确认已知好坏分得开，再跑 `social-x-write` 的 W6、`social-x-reply` 的 R4 |
| 改 Reddit 的卡口：怎么审、怎样算过 | `social-reddit/references/review.md`，改完重新确认坏稿拦得住、已发过的真帖放得过，再跑 R2、R4 |
| 改 YouTube 的卡口：怎么审、怎样算过 | `social-youtube/references/gate.md`。发给评审看的是 `review.md`，别把"里面有坏的"写进去。改完再跑 `evals.json` 的 Y5 |
| 改 X 的语气模板 | `social-x-write/voices/`。写法套路和经验在用户 data 的 `x/playbook.md`，不在仓库里；怎么收在 `social-x/SKILL.md` |
| 改脚本的参数、输出或退出码 | 脚本顶部的 docstring；调用方说明在 `social-x/common.md`、`social-reddit/SKILL.md` 的"数据"节、`social-youtube/references/making.md`；`social-xiaohongshu-post/references/making.md`；YouTube 的文件位置和格式在 `social-youtube/scripts/common.py` 开头 |
| 改 `say.py`、`watch.py` 的依赖 | 旁边的 `.lock`，改完跑 `uv lock --script <脚本>`，再真念一句：`torch` 换新版会念不出来 |

## 坑

- 跑场景时测试者读到了 `scenarios.md` 里的预期：结果不算独立，只把 `SKILL.md` 给测试者，不给场景文件。
- 移动 `tools/`、`social-x/` 或任何 skill 目录：各 `SKILL.md` 用 `$REPO`（skill 真实路径的上一级）找 `tools/`、`social-x/common.md` 和 `social-xiaohongshu/references/`，层级一变就找不到。`social-deputy` 还按路径读小红书和 X 各 skill 的 `SKILL.md`。
- 跑 `social-deputy` 的场景要带 `SOCIAL_POST_REPO=$PWD`：`skill-eval` 只复制这一个 skill，它要读的别的 skill 靠 `evals/files/setup.sh` 链过去。
