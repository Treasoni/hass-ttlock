# 当前开发进度

## 已完成

T-01 已完成共享配置的预览、同步和复核。保留原有项目规则，接入 Codex 和 Claude Code，补充本机资料忽略规则及[中文云端接入教程](../guide-zh-CN.md)。未修改集成运行代码。

T-02 已在 GitHub 启用 Actions，为 Lint & Test 添加手动触发入口，保留原有 push 和 pull request 触发条件。已启用 Issues、添加仓库主题并补充门锁集成分类。

## 正在进行

T-03 正在实施[任务表](tasks.md)中的长期维护流程。上游变更由维护者确认合并。首次建立稳定分支前需完成迁移、回退和中国区现场验收，公开发布单独确认。

## 验证记录

- **T-02 · Linux。** [首轮 Actions 运行](https://github.com/Treasoni/hass-ttlock/actions/runs/52097680065)在 Ubuntu 和 Python 3.14 下通过全部 590 个用例，覆盖率 97%。pre-commit 和 Hassfest 通过，修复仓库设置后 HACS 的 10 项检查均通过。原生 Windows 上的 `script/check` 仍受下述环境限制。

- **配置。** T-01 的 `python3 .ai/agent.py doctor`、`sync --offline` 和 `check --offline` 通过。仅复制 Git 可见文件到临时目录后，两个客户端的本机设置均可重新生成，共享文件无变化。
- **隐私。** 用 `git check-ignore --no-index --stdin` 验证凭据、诊断、学习记录和客户端设置被忽略，通用配置与示例可跟踪。检查已跟踪文件及新增内容，未发现本机路径、私人对话链接或真实凭据。
- **教程。** 已核对相对链接、区域选项、轮询默认值和实体动作。Bash 示例通过语法检查，YAML 示例可解析。未连接实际门锁或部署 Home Assistant。
- **项目检查。** `script/check` 和 `python3 .ai/agent.py verify` 均通过 Ruff 格式、Lint 和 ty 检查。pytest 在收集用例前因缺少 `fcntl` 停止。

## 当前问题

原生 Windows 无法完成 Home Assistant 测试，详见[已知问题](issues.md)。

## 下一步

发起或更新合并请求前，在 Linux 环境运行 `script/check`。需要在 GitHub 上复验某个分支时，按[手动检查指南](overview.md)运行 Lint & Test。
