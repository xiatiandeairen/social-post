# x-post

个人用的 Claude Code / Codex skill：从真实热门 X 帖子里提炼套路，按指定语气写有真人感的帖子，发出后回填数据修正套路。

- 安装：把本仓库软链到 `~/.claude/skills/x-post`（Codex：`~/.codex/skills/x-post`），在会话里输入 `/x-post` 调用。
- 检查脚本：`python3 checks/lint.py --goal reply draft.txt`；测试：`python3 -m unittest discover -s checks`。
- 数据：`library/` 是收录的样本，`results/` 是自己发过的帖子数据。
