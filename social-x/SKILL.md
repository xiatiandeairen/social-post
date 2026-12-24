---
name: social-x
description: 手动调用：X 账号的总台：登记发出的内容、看数据、比较哪类有效、建议今天做什么；写内容用 social-x-trend、social-x-reply、social-x-promote、social-x-write。
disable-model-invocation: true
---

# social-x · 总台

管记录和判断，不写内容。先读同目录的 [common.md](common.md)（对本 skill 的安装路径跑 `realpath` 找到真实目录）。

用户要写内容时，指给他对应的命令；他已经把要求说清楚了，就直接读 `$REPO/<那个 skill>/SKILL.md` 照做，不让他重打一遍。

| 命令 | 什么时候用 |
| --- | --- |
| `/social-x-trend` | 不知道发什么，想蹭热度 |
| `/social-x-promote <产品>` | 推广自己的产品 |
| `/social-x-write` | 已经有想说的，或想换个路子 |
| `/social-x-reply` | 去别人的帖子下露脸，或有人评论了自己 |

## 用户说"发了"

用户读完知道哪几条已核对、哪几条没找到。

- 核对线上版本：主帖从 `user-posts` 里找；回复不在那里面，从草稿写的目标帖下找（`xread.py post <目标帖> --replies 100`，找不到再用 `twitter tweet <目标帖> -n 200 --json`），再没有就请用户贴链接。
- 对得上的，从 drafts.md 移进 posts.jsonl。每行：`kind`（post/reply）、`type`（trend/promote/write/reply，来自哪个命令）、`url`、`in_reply_to`（回复才有）、`posted_at`、`draft`（草稿原文）、`text`（线上版本，去掉开头的 `@对方` 和附件的 t.co 链接），以后再补 `metrics_24h`、`metrics_72h`、`review`。
- 顺手补漏：`user-posts` 里有、posts.jsonl 没有的主帖补记进去；早于第一条登记的不补。用户临时发的回复查不到，提醒他贴链接。

## 用户说"看数据"

用户读完知道哪类该多做、哪类该停，以及现在的数据够不够下结论。

- 用 `xread.py post` 一次读完所有到点的帖子，写回对应的行：满 24 小时写 `metrics_24h`，满 72 小时写 `metrics_72h` 和一行 `review`（为什么好或差）。错过时间点的，按实际读到的时刻写进 `review`，不冒充 24 或 72 小时的数据。
- 粉丝数每天在 followers.jsonl 记一行，读自己任意一条帖子就有。一天发好几条，分不清粉丝是谁带来的，只用来看每周趋势。
- 比哪类有效：先把主帖和回复分开，主帖按 `type` 比，回复只和回复比，两边的浏览来源不同，不能混。自己帖子下补出处、补链接的不算。每类不到 5 条时只报数字，不下结论（5 是假设）。
- 没到点的帖子也可以一起读来报现状，标明发了多久，不写回记录。旧记录里的 `goal` 不用管。
- 回复另看两点：发出时原帖已经多久（帖子编号里带时间，`posted_at` 减原帖时间）；有没有带视频。
- 有新评论就提醒，并说可以打 `/social-x-reply`。

## 用户什么都没说

开头几行报现状：到点该看数据的帖子（直接看掉）、新评论、待发草稿、粉丝数。然后按设置里的每周配比和这周已经发的，建议今天的主帖用哪个命令，一句理由。

提醒时间：主帖和视频白天做，回复等到设置里的发布时段再找，早找的到时已经旧了。

## 改设置

用户说要换名单、配比、时段、主推产品时，改 config 里的 settings.md，带日期。根据数据觉得名单该增删时，列出来由用户决定；X List 由用户自己在 X 里改。
