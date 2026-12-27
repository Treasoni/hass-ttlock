# 已知问题

## 待验证

**T-01 · 原生 Windows 无法加载 Home Assistant 测试插件。** 运行 `uv run --locked pytest` 时，`homeassistant.runner` 导入 Unix 模块 `fcntl` 失败，尚未收集用例。完整测试需在 Linux 环境运行 `script/check`。不要跳过插件或关闭严格检查来掩盖此问题。

## 已处理

**T-02 · HACS 仓库校验失败。** 首次推送后，HACS 报告 Issues 未启用、缺少仓库主题。在 GitHub 启用 Issues，添加 `home-assistant` 和 `ttlock` 主题后，重跑通过。另在集成清单中补充门锁与门禁分类。

**T-01 · 模板脚本与项目格式规则冲突。** 让项目的 Ruff、ty 和 pre-commit 跳过由模板管理的 `.ai/`。模板使用 `python3 .ai/agent.py check` 单独验证。门锁源码和测试仍使用原有检查规则。
