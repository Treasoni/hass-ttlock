# 项目架构

## 技术栈

集成使用 Home Assistant 配置流程和 Python 异步 API。开发环境需要 Python 3.14.2 或更高版本及 `uv`。依赖见 [pyproject.toml](../../pyproject.toml) 和 [uv.lock](../../uv.lock)。

## 目录与模块

- [集成代码](../../custom_components/ttlock)按模块平铺。`config_flow.py` 处理区域和登录，`api.py` 访问云端，`coordinator.py` 合并轮询和 Webhook 事件，`lock.py` 提供门锁实体。改动前阅读[架构说明](../architecture.md)与[术语表](../../CONTEXT.md)。
- [测试](../../tests)使用模拟 API。保留推送路径，不通过缩短轮询间隔代替回调。参阅[测试说明](../testing.md)。
- [共享开发规则](../../.ai/rules/00-project.md)生成两个客户端的受管区块。项目特有约束见 [AGENTS.md](../../AGENTS.md)。同步时保留区块外的手写内容。

## 扩展与验证

在 Linux 项目根目录运行 `uv sync --locked --dev`，再运行 `script/check`。它依次执行 Ruff 格式检查、Lint、ty 类型检查和 pytest。测试使用模拟数据，无需真实账号。

按[同步指南](../../.ai/guides/sync.md)配置客户端后，可运行 `python3 .ai/agent.py verify`。它先验证模板，再按 [verification.json](../../.ai/verification.json) 顺序运行上述四项检查。原生 Windows 的 pytest 限制见[已知问题](issues.md)。
