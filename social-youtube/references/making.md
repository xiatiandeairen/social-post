# 做片：脚本、画面、踩过的坑

## 脚本

在 `$REPO/social-youtube/scripts/` 下，参数、文件格式和退出码以 `--help` 和 `common.py` 开头为准。

| 要做的事 | 脚本 |
| --- | --- |
| 录一条命令，或一个一直开着的程序 | `record.py` |
| 按声音念台词，并反听每一句 | `say.py` |
| 看几张静帧、试一段、出整片 | `cut.py`（`--at`、`--out`） |
| 把视频变成图和文字，并找出空屏、静止、没声音 | `watch.py` |

- 第一次用 `say.py`、`watch.py` 要下载几 GB，中断了从头再来：放后台跑，不设短时限。Hugging Face 慢到几十 KB 每秒时，换 ModelScope 下，再用原站的校验值核对。
- 需要 Apple 芯片的 Mac、`uv`、`node`、`ffmpeg`、Chrome。缺了告诉用户装哪个。
- 先看静帧，再试开头，最后出整片。

## 画面

`assets/parts.js`、`parts.css` 是零件：终端回放、流程图、红圈、截图切片、场景切换。自己写 `film/film.html`（依次引入 `xterm.css`、`parts.css`，`xterm.js`、`data.js`、`parts.js`、`film.js`）和 `film/film.js`（调用 `play`）。要改零件时，把同名文件放进 `film/`。

- 每条片子固定的只有开头样式、配色和字体；主体按这条的内容重新设计。YouTube 不给看起来像模板批量做的内容分成（https://support.google.com/youtube/answer/1311392?hl=en ）。
- 默认风格，用户的 `preferences.md` 优先：开头 20～30 秒学 Fireship，纯黑底、粗体大字、2～3 秒一切、真实截图、自嘲；主体学 Cole Medin，一张流程图反复回到它，配真实操作和红圈。
- 封面先出图、缩小了再看：字容易被图挡住。

## 模型常犯的错

- 画面做成一堆字卡。能给真实界面、真实输出的，不用字代替。
- 标题承诺的东西讲得太晚。练手片到 1 分 37 秒才讲到。
- 嘴上说了，画面没给。
- 数字没有出处，或把没测的先写上一个数。
- 占位留在片子里。

## 录制

- 失败的画面在改代码之前录；漏了用 `git worktree` 回到那个提交补录，仍是真运行。
- 隔离：在项目的临时副本里做，断开远端；被拍的工具用独立的数据和配置目录，别人的任务才不会入镜。`aq status` 会列出全机任务，包括公司项目。
- 先在副本里编译一次再排期：有的项目第一次必编不过。
- 测数字前先看机器负载；机器忙时测的作废。
- 终端宽度和深浅主题录之前定好，录完再改会断行、看不清。
- 引用代码的画面会过期：录前重新核对原文和行号，草稿里记下提交号。
- 在 `aq` 任务里再调 `aq run` 不会排队，录不到排队的画面。
- 截图和界面会带出任务名、账号、设备号：用演示数据，画面上标 demo data。

## 旁白

- 命令名和缩写在 `say` 里写读法，`show` 里写原样，字幕用 `show`。
- 反听里 `same` 是 false 的，分清是念错还是拼写不同；念错就换个写法或 `--redo`。反听在句尾静音处会胡乱重复，不算念错。
- 念不准的关键词，用大字打在画面上，或换更好念的词。

## 剪片

- 近黑的画面转成 8 位会发绿，`render.mjs` 里已校正；换渲染方式时要比对静帧和成片的颜色。
- 借用别的录屏：它自带的字幕要裁掉，在淡出之前截断。
- 音效加完看 `watch.py` 的 `peak_db`，不到 0 才不会破音。

## 看同类视频

- 字幕读最接近的几条就够，抓多了 YouTube 会限流（HTTP 429）。
- `uvx yt-dlp -J <链接>` 给出公开数据：`view_count`、`channel_follower_count`、`like_count`、`comment_count`，有的视频还有 `heatmap`（哪一段被重看）。拿播放量和订阅数一起看，才知道小号能不能火。

## 发布前核对

- AI 披露按 YouTube 现在的说法判断（https://support.google.com/youtube/answer/14328491?hl=en ）：2026-12 时克隆自己的声音配音不需要披露，AI 生成的音乐需要，现成 AI 声没有明确说法。
- 上传后可以先设私享，等 YouTube 自己的版权检查出结果再公开（https://support.google.com/youtube/answer/57407?hl=en ）。
- 标题和封面可以各准备最多 3 个，交给 YouTube 的 A/B 测试按观看时长选（https://support.google.com/youtube/answer/16391400?hl=en ）。
