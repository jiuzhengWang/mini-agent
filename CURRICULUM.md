# mini-agent 教学大纲（commit by commit）

这个仓库是**参考答案**。学习方式是：你自己开一个全新的空仓库，按照下面的顺序，
每一步自己写代码、自己跑通、自己提交。卡住太久（比如 30 分钟）再 `git checkout`
本仓库对应的 commit 对照。**不要提前偷看后面的 commit。**

每个 commit 都要满足三个条件才允许提交：

1. 代码能跑（每个 commit 都是一个可运行的里程碑）；
2. 你能用自己的话解释这次新增了什么、为什么；
3. commit message 写清楚：`类型: 一句话总结`（如 `feat: add bash tool`）。

## git 速查

```bash
git init -b main      # 新建仓库
git status            # 现在有什么改动？
git add -A            # 暂存全部改动
git commit -m "..."   # 提交
git log --oneline     # 回顾历史
git diff              # 还没暂存的改动
git checkout <hash>   # 穿越到某个历史 commit 看看
```

原则：**一个 commit 只做一件事**，且提交时项目是能跑的。`.env`（密钥）永远不进 git。

---

## Commit 1 — `chore: init project with uv`

- 目标：项目骨架。`uv init`，删掉多余的 `src/` 布局，留一个打印 hello 的 `main.py`。
- 新概念：uv 项目管理（`pyproject.toml`、`uv.lock`、`.venv`）；`.gitignore`。
- 验证：`uv run python main.py` 打印 hello。
- 自查：为什么 `.venv/` 和 `__pycache__/` 要进 `.gitignore`？`uv.lock` 为什么要提交？

## Commit 2 — `feat: load API config from .env`

- 目标：`uv add python-dotenv`；写 `.env.example`；程序启动时检查 key 是否配置，只报告 set / NOT SET。
- 新概念：密钥管理。API key 是密码，**绝不打印、绝不提交**。`.env` 进 `.gitignore`，`.env.example`（空值模板）进 git。
- 验证：没有 key 时程序给出清晰报错；把 key 写进 `.env` 或 export 后显示 set。
- 自查：`load_dotenv()` 不覆盖已存在的环境变量，这有什么好处？

## Commit 3 — `feat: ask DeepSeek a question`

- 目标：`uv add openai`；OpenAI SDK 指向 DeepSeek 的 base URL；命令行给一个问题，打印回答。
- 新概念：消息结构 `{"role": "user", "content": ...}`；一次请求-响应。
- 验证：`uv run python main.py "用一句话解释什么是 API"`。
- 自查：DeepSeek 为什么能用 OpenAI 的 SDK？（API 兼容）

## Commit 4 — `feat: multi-turn chat with memory (REPL)`

- 目标：不带参数时进入交互循环；维护一个 `messages` 列表，每轮把全部历史发给 API。
- 新概念：**LLM API 是无状态的**——"记忆"就是你每次重发历史。`role` 有 system / user / assistant / tool 四种。
- 验证：告诉它你的名字，下一轮问"我叫什么？"，它应该记得。
- 自查：聊 100 轮后会怎样？（token 爆炸 + 撞上下文上限——这就是后面"进阶方向"里上下文压缩要解决的问题）

## Commit 5 — `feat: agent loop with terminal tool`（高光时刻）

- 目标：新建 `tools.py`，定义 `bash` 工具的 JSON schema；`main.py` 改成循环：
  问模型 → 模型返回 tool_calls → 执行 → 把结果以 `{"role": "tool", "tool_call_id": ...}` 追加 → 再问，
  直到模型不再调工具、直接回答。加 `MAX_STEPS` 保险。
- 新概念：function calling 协议；**ReAct 循环**；工具的错误要变成"观察"返回给模型，而不是让程序崩溃。
- 验证：`uv run python main.py "用终端看看当前目录有什么文件"` —— 它应该自己调 `ls` 再回答。
- 自查：`tool_call_id` 是干什么的？为什么模型答非所问时不要急着改代码、先打印消息列表？

## Commit 6 — `feat: platform-aware system prompt`

- 目标：加 system 消息，注入 OS、shell、工作目录、日期。
- 新概念：system prompt 是"常驻指令"。模型不知道自己在哪台机器上——macOS 和 Linux 的命令不一样。
  工业界惯例：Claude Code、Codex CLI 的 system prompt 里都有这一坨环境信息。
- 验证：问"我在什么系统上？"，它不运行任何命令就能答对。
- 自查：为什么日期也要注入？（训练数据有截止时间；"今天"对模型来说本来是个谜）

## Commit 7 — `feat: read and write file tools`

- 目标：加 `read_file` / `write_file`；路径解析后必须落在启动目录内（path jail）。
- 新概念：工具设计 = 接口设计。写文件专用工具比 bash heredoc 可靠（不用转义）；**最小权限**。
- 验证：让它"写一个打印你好的 hello.py 并运行它"。
- 自查：`../../etc/passwd` 这种路径为什么必须挡掉？

## Commit 8 — `feat: search the web with Serper`

- 目标：`uv add requests`；加 `web_search` 工具，POST `https://google.serper.dev/search`。
- 新概念：工具 = 给模型接外挂能力；模型有知识截止，搜索让它能回答"今天"的问题。
- 验证：问一个本周发生的新闻，它应该搜索后答对。
- 自查：API 报错（401、超时）时为什么要返回错误文本而不是抛异常？

## Commit 9 — `feat: safety guardrails`

- 目标：危险命令（`rm -rf`、`sudo`……）执行前必须问人类，stdin 不是终端时一律拒绝。
- 新概念：human-in-the-loop；正则黑名单很脆弱（故意保持简单，课堂上讨论它的局限——真正的隔离要靠容器）。
- 验证：让它 `rm -rf` 某个目录，应该被拦下，agent 恢复并给出安全替代方案。
- 自查：攻击者能绕过 `"rm -rf" in command` 这种检查吗？（能，比如变量拼接。所以这只是第一道门）

## Commit 10 — `feat: track token usage and cost`

- 目标：每次 API 调用后累加 `response.usage`，逐步打印，结束打印总量和估算成本。
- 新概念：API 按 token 计费；agent 循环会让 token 消耗翻倍增长（每轮都要重发全部历史）。
- 验证：跑任意任务，看到 `[step N] tokens: ...` 和 `[usage] total: ...`。
- 自查：为什么第 N 轮的 input tokens 比第 1 轮多很多？

## Commit 11 — `docs: README and curriculum`

- 目标：写 README：项目是什么、怎么跑、架构图、commit 表。记录一次漂亮的 demo。
- 新概念：README 是项目的门面（申请、开源都一样）；好的工程要能被陌生人 5 分钟跑起来。

## 毕业任务（capstone）

不做任何提示工程，直接给 agent 一个完整任务：

```bash
uv run python main.py "在 scratch/todo/ 下用 uv init --vcs none 创建一个命令行 todo 项目：
实现 add/list/done 子命令，写 pytest 测试并跑通"
```

参考实现里 agent 用 9 步完成：建项目、写代码、写 8 个测试、跑通、还自己手动验证了一遍 CLI。

## 进阶方向（学完可以接着做）

- 流式输出（`stream=True`），体验打字机效果；
- 上下文压缩：历史太长时让模型自己总结旧消息；
- 技能文件：把"怎么提交代码"写进 `SKILL.md`，做一个 `invoke_skill` 工具按需加载；
- 把 bash 工具塞进 Docker 容器里跑，真正的沙箱；
- 给 `tools.py` 写单元测试。

## 后记：Commit 12–14

- **Commit 12**（`docs: how to share and replay the commit history`）：本文档附录，
  讲三种分发这份参考答案的方式。
- **Commit 13**（`fix: smooth line editing in the REPL`）：一个真实 bug 的修复。
  症状：REPL 里输入中文后按退格，字其实删掉了，但屏幕不重绘，看起来没删。
  排查：macOS 上 Python 自带的 `readline` 模块实际是 **libedit**，它对多字节字符
  的编辑显示有已知 bug。第一选择是换 GNU readline（`gnureadline` 包），但它的
  编译 wheel 在本机配置的 PyPI 镜像上拿不到（403）——镜像对这种按平台编译的
  wheel 支持不全。最终方案：换成纯 Python 的 **prompt_toolkit**，由它在用户空间
  接管行编辑和渲染，绕开 libedit，也不依赖编译 wheel。讨论题：为什么纯 Python 包
  （py3-none-any 单一 wheel）比编译包（每个平台一个 wheel）在镜像源上更可靠？
- **Commit 14**（`docs: add Jupyter tutorial notebook`）：`tutorial.ipynb`，
  每节课对应一个 commit，概念说明 + 可直接运行的代码，输出已经执行好，
  在 GitHub 上直接可读。运行：`uv run jupyter notebook tutorial.ipynb`。

---

## 附录：参考答案（commit 序列）怎么分发和使用

三种方式，按推荐程度排序：

### 方式 A：git bundle —— 整个仓库打包成一个文件（推荐）

老师侧生成一次：

```bash
git bundle create mini-agent.bundle --all
```

学生侧像 clone 普通仓库一样使用，然后**按 commit 逐步穿越**：

```bash
git clone mini-agent.bundle mini-agent
cd mini-agent
git log --oneline        # 看全部里程碑
git checkout 89198ad     # 穿越到第 1 步，跑一跑、读一读
git show 16b1de8         # 看第 2 步的完整 diff
git checkout main        # 回到最新
```

适合：发邮件 / 网盘 / U 盘，无需任何 git 服务器。挂到 GitHub 私有仓库同理（`git clone` 后操作相同）。

### 方式 B：format-patch —— 每个 commit 一个 patch 文件，逐个 apply

老师侧：

```bash
git format-patch --root -o mini-agent-patches/
# 得到 0001-chore-init-project-with-uv.patch ... 0012-*.patch
```

学生侧逐个应用（每应用一个，项目就停在那个可运行的里程碑）：

```bash
git init -b main mini-agent && cd mini-agent
git am ../mini-agent-patches/0001-*.patch   # 第 1 步：跑一跑
git am ../mini-agent-patches/0002-*.patch   # 第 2 步：再跑一跑
# ... 或者一次性全部应用：git am ../mini-agent-patches/*.patch
```

`git am` 会保留原始的 commit message 和作者信息。patch 文件本身是可读文本
（commit message + 完整 diff），即使不 apply，按编号逐个阅读也是很好的讲义。
注意：`git am` 需要先配置 `git config user.name / user.email`。

### 方式 C：GitHub 私有仓库

```bash
gh repo create mini-agent --private --source=. --push
```

学生 clone 后按方式 A 的 checkout 流程使用。适合长期维护、迭代课程。

### 给学生的使用规则

- **练习模式**（默认）：学生开自己的空仓库，照 CURRICULUM.md 手写每一步、自己提交；
  卡住时才查参考答案（checkout 对应 commit 或用 `git show` 看 diff）。
- **搭建模式**（快速过一遍）：用方式 B 逐个 `git am`，每步跑一下里程碑命令，
  重点读每步的 diff，理解"这一步为什么加这些代码"。
