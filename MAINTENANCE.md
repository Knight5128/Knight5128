# 维护主页

- 换头像后，打开 [Refresh profile](https://github.com/Knight5128/Knight5128/actions/workflows/profile.yml)，选择 Run workflow，在 main 分支运行。也可等每天北京时间 09:17 的定时任务。GitHub 可能延迟调度。
- 修改 [stack.json](stack.json) 并提交到 main 即可刷新技术栈，最多六行。个人信息来自 GitHub 公开资料。项目链接和图片替代文字可在 README.md 修改。
- 公开仓库数包含派生仓库，Non-forks 排除派生仓库。Stars earned 和 Forks earned 仅汇总非派生公开仓库。热力图取自未登录状态可见的近一年贡献日历。
- 工作流只提交有变化的 assets/profile.png。若 GitHub 调整日历格式导致解析失败，保留上次成功生成的图片，检查 Actions 日志及 profile.py 中的 activity 函数。
- 本地复现需要 Python 3.10+、Pillow 和 DejaVu Sans Mono 或 Consolas。运行 `python -B -m unittest -v`、`python profile.py`。不同字体可能导致排版略有差异。
