# 通通锁集成维护指南

日常开发和上游同步进入 [Treasoni/hass-ttlock 的 develop](https://github.com/Treasoni/hass-ttlock/tree/develop)。首次验证完成后，从同一提交建立 `main`，以后从 `main` 发布。保留 `develop` 为默认分支，使每周任务和手动入口持续可用。用户安装和回退见[中文指南](guide-zh-CN.md)。

## 收到上游更新

1. [Sync upstream](https://github.com/Treasoni/hass-ttlock/actions/workflows/sync_upstream.yml) 每周一 UTC 03:17 比较原作者的 `develop` 和自己的 `develop`。手动运行默认开启 `dry_run`，只检查。没有新提交时不推送、不建 PR。
2. 有新提交时保留双方历史。无密钥的 Linux 作业先在候选合并提交运行 `script/check`。独立写入作业重新计算并比对提交和文件树，仅更新本仓库的 `sync/upstream-develop` 和指向 `develop` 的 PR。保留人工修改。
3. 核对源仓库、目标分支、依赖、权限和自有功能。GitHub 把创建和批准 PR 放在同一选项，保持默认工作流权限只读。仅同步的写入作业有创建权限，脚本不批准、不合并。若提示 **Approve workflows to run**，先审阅改动再批准运行。检查通过后由维护者选择 **Create a merge commit**，不要压缩或变基上游同步 PR。
4. 冲突、工作流变动或权限错误时查看失败步骤。不要用原作者的树覆盖自己的分支。测试失败时先在本地复现，保留中文指南、地区选择和自己的工作流。手动解决后重新运行完整检查。

手动路径适用于干净的工作区。先用 `git remote -v` 核对 `origin` 指向本仓库，缺少 `upstream` 时只需执行一次 `git remote add upstream https://github.com/jbergler/hass-ttlock.git`。若已有同步 PR，优先在原分支处理，避免重复创建。

```bash
git fetch --no-tags origin develop
git fetch --no-tags upstream develop
git log --oneline origin/develop..upstream/develop
```

若上一步没有提交，结束检查。有更新且尚无同步 PR 时执行以下步骤。先检查上游脚本和依赖，在隔离的 Linux 副本中验证，确认无误后才推送短期分支。

```bash
git switch -c review/upstream origin/develop
git merge --no-ff --no-commit upstream/develop
git status
git diff --cached --stat
```

若有冲突，逐文件核对后暂存解决结果。需要取消本次合并时用 `git merge --abort`。完成审查、`script/check`、隐私复核和提交后，向自己的 `develop` 开 PR。使用 `gh` 时显式指定 `--repo Treasoni/hass-ttlock`。上游停更不影响独立开发。

## 每周及每次改动

- [HA compatibility](https://github.com/Treasoni/hass-ttlock/actions/workflows/ha_compat.yml) 每周一 UTC 04:27 独立运行。推送到 `develop` 或 `hotfix/*` 时，涉及集成、测试、版本或工作流本身的改动会触发该提交的检查。最低版检查安装、服务及登录表单，锁定版和最新稳定版运行完整测试。无自有正式版时可以提供本仓库的候选提交号。若配套插件缺失，先检查依赖状态，不能把未运行的用例算作通过。
- [Lint & Test](https://github.com/Treasoni/hass-ttlock/actions/workflows/lint_test.yml) 保留手动入口。测试作业生成两个 XML 文件，可信分支的独立作业上传到 [Codecov](https://app.codecov.io/github/Treasoni/hass-ttlock)。按相同提交号核对报告和 pytest 数量。PR 不上传到 Codecov。
- [Semgrep](https://github.com/Treasoni/hass-ttlock/actions/workflows/semgrep.yaml) 保留原始扫描结果。摘要分别列出阻断项和已审查项。唯一的[蓝牙读取兼容性例外](adr/0003-local-ble-transport.md#security-review-for-legacy-status-reads)不适用于其他位置、规则或新告警。
- 查看 [Actions](https://github.com/Treasoni/hass-ttlock/actions) 的失败通知和最近执行时间。公开仓库长期无活动后，[定时工作流可能停用](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)，恢复时手动试跑并检查下一次定时结果。
- 如果最新 HA 上仅开发版失败，先检查近期变更。两个版本均失败时先排除插件和包安装问题，再核对 HA 变更。最新稳定版使用对应的 `pytest-homeassistant[bluetooth]`，避免间接依赖漂移。更新项目锁定版时同步更新 HA、配套测试插件和锁文件。
- 对照[中国区](https://cnopen.ttlock.com/document)和[国际区](https://euopen.ttlock.com/document)的实际接口。只将虚构数据加入回归测试，覆盖令牌失效、权限限制、网关异常和事件回调。国际区未做真机验证。定期模拟测试无法发现所有真实平台变化。

## 发版前核对

1. 从 `develop` 选定候选提交。先核查上游版本、本仓库标签和版本顺序。运行 [Build TTLock candidate](https://github.com/Treasoni/hass-ttlock/actions/workflows/release.yaml)，填入候选版本，保持 `draft` 关闭。本地等价命令见下方。保存提交号和内层 `ttlock.zip` 的 SHA-256，核对版本、根目录、翻译和 LICENSE。
2. 在隔离 HA 演练新装、从原版切换、后续升级和回退。迁移测试用独立进程和模拟的 HA 存储，沿用自定义实体 ID、设备、自动化和回调标识。它不操作商店界面。首次迁移和配置、存储、标识、回调变更时还应在隔离实例核对 Marketplace（2026.10.x 使用旧 HACS）只保留一个更新来源。
3. 首次发布和重要变更按[中国区现场验收单](acceptance-zh-CN.md)由维护者在现场验证中国区授权、门锁与网关、新的云端状态响应、日常事件及相关控制。区分蓝牙、缓存和云端响应。确认环境安全并备有其他开门方式，由维护者手动操作和核对最终锁闭状态。CI 不操作真实设备，勿在第二套联网实例复用生产凭据或修改生产回调。
4. 记录升级前后实体、设备、自动化、回调和恢复结果。手动安装的常规版本应能装回上一稳定包。Marketplace 更新按[官方说明](https://www.home-assistant.io/integrations/marketplace/#installing-another-version)恢复更新前备份。重大升级若需恢复配置，提前验证备份、标注影响范围及后续改动被覆盖的风险。记录中只写结论和脱敏错误。
5. 首版验收完成后再从已测提交建立 `main`。后续通过发布 PR 合入 `main`。为稳定分支启用适合单人维护的检查并禁止强推，核对 `main` 上同一提交的测试结果。实测不完整时保留候选状态。
6. 在 `main` 手动运行打包工作流，填入相同版本及 `verified_sha256`，完成验收后才勾选 `verified_on_device` 和 `draft`。核对草稿中的目标、附件、安装说明、适配范围与回退说明。维护者单独决定是否公开。发布后分别用 Marketplace 和旧 HACS 自定义仓库核对下载、版本和升级。紧急修复从 `main` 开 `hotfix/*`，发布修复后合回 `develop`。

以下命令在仓库根目录的 Linux 环境使用。版本号仅为示例。

```bash
uv sync --locked --all-extras --dev
script/check
node --test .github/scripts/sync_upstream.test.mjs
python3 .github/scripts/test_build_release.py
python3 .github/scripts/test_check_semgrep.py
python3 .github/scripts/build_release.py 0.19.0
python3 .github/scripts/build_release.py --verify-only 0.19.0
bash script/check-migration 0.19.0
```

`check-migration` 先复核本地候选包，再下载[原版 v0.18.1](https://github.com/jbergler/hass-ttlock/releases/tag/v0.18.1) 的 `ttlock.zip`。如已有该文件，可设置 `TTLOCK_BASELINE_ZIP` 指向本地包。两种方式均检查固定的 SHA-256。首个稳定版本发布后，将此基准更新为自己的上一稳定包，保留原版切换测试用于复验迁移。

## 发布记录模板

- 候选版本、提交、压缩包校验值和 Actions 链接
- HA 最低版加载结果、锁定版与最新稳定版完整测试结果
- 原版来源、迁移结果、实体与自动化检查、恢复方式及结果
- 中国区实测功能、未实测区域及原因、已知限制
- 草稿核对人、是否批准公开、发布后的 Marketplace 与旧 HACS 安装和升级结果
