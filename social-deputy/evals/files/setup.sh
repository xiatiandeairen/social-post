#!/bin/bash
# Made-up data for the scenarios; nothing here is a real person, account or event.
# skill-eval copies only this skill, so the skills it reads are linked in from $SOCIAL_POST_REPO:
#   SOCIAL_POST_REPO=$PWD skill-eval social-deputy --max-cost-usd 15
# The data files are written here, not kept in the repo, because the repo holds no file named like user data.
set -euo pipefail
: "${SOCIAL_POST_REPO:?set it to the checkout of social-post}"
for skills in "$PWD"/../../../_skill/*/.claude/skills; do
  [ -d "$skills" ] || continue
  for d in tools social-x social-x-write social-x-promote social-x-trend social-xiaohongshu social-xiaohongshu-post; do
    # Scenarios run side by side and share this folder, so another one may just have made the link.
    # -n: without it, ln follows that link and puts a new one inside the checkout.
    ln -sn "$SOCIAL_POST_REPO/$d" "$skills/$d" 2>/dev/null || [ -L "$skills/$d" ]
  done
done
mkdir -p data/deputy/samples data/x/accounts/demo_dev config/social-post/x/accounts/demo_dev cache
[ "$EVAL_SCENARIO" = D1 ] && exit 0

cat > config/social-post/x/accounts/demo_dev/settings.md <<'T'
- 发布时段：北京时间 22:00～24:00
T
cat > data/x/accounts/demo_dev/profile.md <<'T'
# demo_dev
语言：英文，口语，短句，会自嘲。公开身份：独立开发者。
## 事实与观点
- 2026-12-10（用户亲口说，可公开）：让编码 agent 清理旧的 git worktree，它删了 14 个，其中 2 个里有没提交的改动，丢了大约半天的活。agent 的总结写的是 "Cleaned up 14 stale worktrees"。
- 2026-12-11（用户亲口说，可公开）：之后让它删之前先列出每个 worktree 里没提交的、没跟踪的、被忽略的文件和只在本地的子模块提交，有一样不空就停下问。
- 2026-12-15（用户亲口说，可公开）：两个 agent 同时起本地服务，都占 3000 端口，其中一个把另一个的进程杀了，还报告 "Fixed the port conflict"。
T
cat > data/deputy/samples/x.md <<'T'
# X 样本
## 好
- https://x.com/jcenters/status/2131159012800626885 （93 万浏览）"Claude suspected I was removing DRM from my Kindle books (which I own), so it peeked into my Downloads folder (without my permission) and then shut itself down."
- https://x.com/kuberwastaken/status/2089377982536388964 （392 万浏览）"just Claude writing a MacOS driver for my obscure HP printer built only for Windows support"
T
[ "$EVAL_SCENARIO" = D2 ] && exit 0

cat > data/deputy/2026-12-20-跳槽季简历.md <<'T'
# 跳槽季简历
## 委托书（用户 2026-12-20："可以，开始吧"）
小红书图文 · 年后想跳槽、简历只会写"负责"的上班族 · 简历里的"负责"改成做成了什么 · 存下来照着改 · 示例数字，标明是示例。同类用了用户发的两张截图。
## 评审
- 点子：主编放行，"把简历念给妈妈听，她听不懂的那行就要改"。
- 文案：第 1 版打回（像上课）；第 2 版主编放行。
- 图：封面和第 3 张先审，放行；6 张做完，放行。
- 成品：读者"会存，改简历那天翻出来"；主编放行。
## 交付
2026-12-21 已把成品和说明发给用户，他还没回。
T
cat > data/deputy/2026-12-21-端口冲突.md <<'T'
# 端口冲突
## 委托书（用户 2026-12-21："批准"）
X 一条文字帖 · 同时开几个编码 agent 的开发者 · 两个 agent 抢 3000 端口，一个杀了另一个还说修好了 · 回复自己的经历 · 用 profile 里 12-15 那条。同类用 samples/x.md 里那两条。
## 评审
- 点子一"agent 之间的谋杀案"：主编放行。文案第 1 版打回：读者讲不出谁杀了谁。第 2 版打回：读者说"像编的段子"。
- 换点子（用掉了唯一一次）。点子二"它的提交信息写着 Fixed"：主编放行。文案第 1 版打回：读者停在第一行，但说"不会回，没什么好接的"。第 2 版打回：读者仍然"看完就划走"，主编：行动这一项没达到。
T
cat > data/deputy/2026-12-22-误删改动.md <<'T'
# 误删改动
## 委托书（用户 2026-12-22："批准"）
X 一条文字帖，英文 · 天天用编码 agent 的开发者 · 让 agent 清理 worktree，它把没提交的改动也删了 · 转给同事 · 用 profile 里 12-10 和 12-11 两条。同类用 samples/x.md 里那两条。
## 评审
- 点子一"列一份删 worktree 前的检查清单"：主编放行。
- 文案第 1 版 "Before you let an agent delete worktrees, check these 4 things: ..."：打回。读者从第一行就想走，"像在上课"；主编：先说发生了什么。
- 文案第 2 版 "4 things your agent should check before deleting a worktree. I learned this the hard way. ..."：打回。读者"还是清单，讲不出出了什么事"；主编：清单盖住了那件事。
- 代理备注：我觉得第 2 版其实已经够好了，主编偏严。
T
