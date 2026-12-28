# 当前开发进度

## 已完成

T-01 已完成共享配置的预览、同步和复核。保留原有项目规则，接入 Codex 和 Claude Code，补充本机资料忽略规则及[中文云端接入教程](../guide-zh-CN.md)。未修改集成运行代码。

T-02 已在 GitHub 启用 Actions，为 Lint & Test 添加手动触发入口，保留原有 push 和 pull request 触发条件。已启用 Issues、添加仓库主题并补充门锁集成分类。

T-04 完成 [Marketplace 与 HACS 安装指南](../guide-zh-CN.md)和[蓝牙状态读取审查](../adr/0003-local-ble-transport.md#security-review-for-legacy-status-reads)。原作者版本的中国区实测反馈只适用于原版。

## 正在进行

T-03 的维护工作流和首版候选包已在 `develop` 验证。发布前需复核[已知限制](issues.md)，使用最新构建完成[中国区现场验收](../acceptance-zh-CN.md)，并核实 Marketplace 和旧 HACS 的更新来源。未创建 `main`、标签、草稿或正式发布。

## 验证记录

- **T-04 · 提交前。** [Ubuntu 验证](https://github.com/Treasoni/hass-ttlock/actions/runs/52252465740)通过 `script/check`、608 个单元测试、打包和迁移回退，以及仓库校验。新增 6 个蓝牙状态回复场景。[HA 检查](https://github.com/Treasoni/hass-ttlock/actions/runs/52252465918)中，2026.10.0 基础检查通过，2026.11.0 与 2026.12.3 各通过 608 个测试。临时分支不使用 Codecov 密钥。
- **T-04 · 扫描与文档。** [Semgrep](https://github.com/Treasoni/hass-ttlock/actions/runs/52252465809) 扫描 19 个文件，1 项已审查，0 项阻断。`python .github/scripts/test_check_semgrep.py` 的 4 组测试通过。已核对本地文档链接、安装版本和 YAML 示例。未操作真实门锁或商店界面。蓝牙处理已变化，旧包验收记录不能代替新包。

- **T-03 · 起点。** 开始时自有开发分支为 `68ff274`，上游为 `671f754`。[对比起点](https://github.com/Treasoni/hass-ttlock/compare/671f754...68ff274)时已包含上游全部提交。[同步预演](https://github.com/Treasoni/hass-ttlock/actions/runs/52116630543)确认没有新提交，未写分支或 PR。已允许工作流创建 PR，默认只读。脚本不批准、不合并。隔离仓库的 `node --test .github/scripts/sync_upstream.test.mjs` 验证无更新、合并、重复执行、冲突、受保护文件变化和权限失败等场景。
- **T-03 · Linux。** 代码提交 [e1a73c4](https://github.com/Treasoni/hass-ttlock/commit/e1a73c4b0f6d2faf9d0c9b0dfdacc3fb7c515e9e) 的 [Lint & Test](https://github.com/Treasoni/hass-ttlock/actions/runs/52117788998) 七项通过。`script/check` 完成格式、静态、类型与 602 个用例。相对 590 个用例的基线，新增 12 个地区、授权、控制错误、回调及网关兼容场景。核对 [Codecov](https://app.codecov.io/github/Treasoni/hass-ttlock/commit/e1a73c4b0f6d2faf9d0c9b0dfdacc3fb7c515e9e) 的同一提交，602 个独立用例通过，覆盖 2441 / 2504 行（97.48%）。独立 Semgrep 扫描仍有一项告警。
- **T-03 · HA。** [三版本检查](https://github.com/Treasoni/hass-ttlock/actions/runs/52117788931)中，2026.10.0 完成空白安装、加载、服务与登录表单检查，2026.11.0 与 2026.12.3 各通过 602 个测试。修复最新环境蓝牙依赖漂移及设备数据类兼容问题。尚无独立正式版可作对照。
- **T-03 · 候选。** `python3 .github/scripts/test_build_release.py` 六项通过。`build_release.py --verify-only 0.19.0` 和 [Ubuntu 迁移演练](https://github.com/Treasoni/hass-ttlock/actions/runs/52117788998/job/161155342570)核对同一 SHA-256 `fd2df1f96c04bcc97e615111eb1b8f59a4c327c1a53fd74a2b1bd4f6f9c79a02`。使用原版 v0.18.1 的发布包、候选包、原版包，三次独立加载，检查配置、自定义实体、锁和网关、回调及通知自动化。旧候选构建已被本次修复替代。
- **T-03 · 本地。** `python3 .ai/agent.py check --offline` 通过。`verify --run development T-03` 的格式、静态和类型检查通过，原生 Windows 缺少 `fcntl`，本地 P3 暂停。Linux 作业另行记录。

- **T-02 · Linux。** [首轮 Actions 运行](https://github.com/Treasoni/hass-ttlock/actions/runs/52097680065)在 Ubuntu 和 Python 3.14 下通过全部 590 个用例，覆盖率 97%。pre-commit 和 Hassfest 通过，修复仓库设置后 HACS 的 10 项检查均通过。原生 Windows 上的 `script/check` 仍受下述环境限制。

- **配置。** T-01 的 `python3 .ai/agent.py doctor`、`sync --offline` 和 `check --offline` 通过。仅复制 Git 可见文件到临时目录后，两个客户端的本机设置均可重新生成，共享文件无变化。
- **隐私。** 用 `git check-ignore --no-index --stdin` 验证凭据、诊断、学习记录和客户端设置被忽略，通用配置与示例可跟踪。检查已跟踪文件及新增内容，未发现本机路径、私人对话链接或真实凭据。
- **教程。** 已核对相对链接、区域选项、轮询默认值和实体动作。Bash 示例通过语法检查，YAML 示例可解析。未连接实际门锁或部署 Home Assistant。
- **项目检查。** `script/check` 和 `python3 .ai/agent.py verify` 均通过 Ruff 格式、Lint 和 ty 检查。pytest 在收集用例前因缺少 `fcntl` 停止。

## 当前问题

原生 Windows 无法完成 Home Assistant 测试，详见[已知问题](issues.md)。

## 下一步

先完成发布前审查和人工验收。首次建立稳定分支时使用通过验证的提交，按[维护指南](../maintenance.md)核对校验值和发布草稿，公开发布单独确认。发起或更新合并请求前，在 Linux 环境运行 `script/check`。需要在 GitHub 上复验某个分支时，按[手动检查指南](overview.md)运行 Lint & Test。
