# 已知问题

## 待验证

**T-03 · 发布前审查。** [Semgrep](https://github.com/Treasoni/hass-ttlock/actions/runs/52117792174) 报告上游已有的本地蓝牙协议实现存在一项告警，未关闭或忽略该规则。保留审查事项，不将单元测试通过解释为整体验收完成。

**T-03 · 实际环境。** 首次中国区现场验收、HACS 更新来源切换、首次定时执行和有更新时的线上 PR 仍待观察。国际区未接入真机。延迟到达的回调可能暂时影响显示，已有模拟用例核实下次轮询能够校正。

**T-01 · 原生 Windows 无法加载 Home Assistant 测试插件。** 运行 `uv run --locked pytest` 时，`homeassistant.runner` 导入 Unix 模块 `fcntl` 失败，尚未收集用例。完整测试需在 Linux 环境运行 `script/check`。不要跳过插件或关闭严格检查来掩盖此问题。

## 已处理

**T-03 · 最新 HA 测试初始化及设备信息。** 最新版使用同版测试插件的蓝牙扩展，与 HA 声明的依赖一致。新版本按属性操作 `DeviceInfo`，更新设备时用 `as_dict()` 省略未设置的字段，同时支持最低版的字典。保留严格警告和旧网关关联的回归测试。

**T-02 · HACS 仓库校验失败。** 首次推送后，HACS 报告 Issues 未启用、缺少仓库主题。在 GitHub 启用 Issues，添加 `home-assistant` 和 `ttlock` 主题后，重跑通过。另在集成清单中补充门锁与门禁分类。

**T-01 · 模板脚本与项目格式规则冲突。** 让项目的 Ruff、ty 和 pre-commit 跳过由模板管理的 `.ai/`。模板使用 `python3 .ai/agent.py check` 单独验证。门锁源码和测试仍使用原有检查规则。
