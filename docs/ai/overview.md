# 项目概览

## 用途

`hass-ttlock` 是 Home Assistant 的自定义集成，域名为 `ttlock`。门锁通过通通锁网关或内置 Wi-Fi 接收云端控制指令。中国区和国际区使用各自的账号和开发者应用。

## 使用入口

安装和验证门锁请看[中文云端接入教程](../guide-zh-CN.md)。只需将 `custom_components/ttlock` 安装到 Home Assistant 的配置目录。下列开发工具只供维护者使用。

## 配置 Codex 和 Claude Code

项目使用 [Agent-Template-Kits](https://github.com/Treasoni/Agent-Template-Kits/tree/df8a024d9360f719f7a75d925e684ca89ac8e38f) 和锁定版本的 Rulesync。先审阅 [Hook 配置](../../.ai/hooks.jsonc)及其脚本，只在可信的项目副本中启用。新克隆的项目在根目录执行以下命令，需要 Python 3.10 或更高版本。Windows 可将 `python3` 替换为 `py -3`。

```sh
python3 .ai/agent.py sync
python3 .ai/agent.py doctor
python3 .ai/agent.py check
```

首次同步可能下载并校验 Rulesync。检查通过后重载客户端。后续修改共享规则时先用 `python3 .ai/agent.py preview` 查看差异。具体流程见[同步指南](../../.ai/guides/sync.md)、[任务表](tasks.md)和[进度](progress.md)。

## 在 GitHub 上手动运行检查

打开 [Actions → Lint & Test](https://github.com/Treasoni/hass-ttlock/actions/workflows/lint_test.yml)，选择 **Run workflow**，确认分支为 `develop` 或要验证的其他分支，再点击 **Run workflow**。手动和推送触发使用同一套检查。

在运行详情核对提交号、静态检查、HACS、Hassfest、完整测试、迁移和维护脚本测试。打开 **Tests (Python 3.14) → Run tests** 查看通过数量和覆盖率。合并请求只生成报告。本仓库可信的 `develop` 和 `main` 运行通过独立任务上传 Codecov。参阅[维护指南](../maintenance.md)了解每周检查及发版步骤。

## 提交前检查

共享规则放在 `.ai/`，本地笔记放在 `private/`。会话启动时会读取 `.learnings/`，请勿写入凭据。Home Assistant 运行数据和真实诊断包应保存在仓库外。文档、示例和截图不得包含账号、密钥、回调地址、门锁标识或开门记录。

用 `git status --short --untracked-files=all` 和 `git diff --cached` 核对文件及内容。用 `git check-ignore -v -- 文件路径` 检查某个未跟踪文件命中的忽略规则。已跟踪的文件（例如 `.vscode/settings.json`）仍会显示个人改动，提交前需单独复查。
