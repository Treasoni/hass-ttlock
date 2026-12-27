# 在 Home Assistant Container 中接入通通锁

本文适用于已经用 Docker 运行 Home Assistant（HA）的用户。完成后，你可以在 HA 查看门锁状态，手动上锁、开锁，并把门锁放到仪表盘。**只用云端控制和轮询时，HA 需要能访问通通锁云服务，无需向公网开放 HA。**

## 1. 先在手机上验证远程开锁

通通锁云端通过**配套网关**或**锁内置的 Wi-Fi** 下发指令。只有手机靠近才能开锁的设备，需要先确认能否接入网关。具体要求见[通通锁官方接入指南](https://cnopen.ttlock.com/document-pages/userGuide/getStarted)。

> 以下测试会实际开锁。请只操作你有权管理的门锁，在门旁测试，准备好备用开门方式。每次测试后都要核实门已关好、锁已锁上。

1. 用门锁管理员账号登录通通锁 App，添加门锁。使用网关时，在同一账号下按 App 提示添加网关，确认网关在线且能发现这把锁。内置 Wi-Fi 的门锁则先完成联网。
2. 打开手机蓝牙，靠近门锁，在 App 中选择这把锁，进入 **设置 → 远程开锁**，开启并等待设置成功。多把锁需要逐一设置。
3. 暂时关闭手机蓝牙和 Wi-Fi，通过移动网络在 App 中远程开锁，再上锁。确认锁有实际动作后恢复手机设置。

如果第 3 步失败，先检查网关、门锁联网状态和远程开锁权限。手机靠近时能用蓝牙开锁，仍不足以证明云端可用。

## 2. 申请同一区域的开发者应用

中国区账号使用[中国区开放平台](https://cnopen.ttlock.com/manager)，国际区账号使用[国际区开放平台](https://euopen.ttlock.com/manager)。**门锁 App 账号、开发者应用、HA 登录时选择的区域必须一致。**

在对应平台注册开发者账号，进入管理中心申请应用，按页面要求填写实际用途。审核通过后，从应用详情获取凭据。请区分[两种账号的用途](https://cnopen.ttlock.com/document-pages/example/FAQ)。

| HA 提示 | 填写内容 |
| --- | --- |
| 应用凭据（Application Credentials） | 应用详情中的 `Client ID` 和 `Client Secret`。如需名称，可填 `TTLock 中国区` |
| 登录 TTLock（Username / Password） | 能在手机 App 中看到门锁的账号及其登录密码。开发者网站的密码只用于登录开放平台 |

只在自己的 HA 界面输入凭据。不要把密码、密钥、令牌、回调网址或 HA 的配置备份放进项目仓库。

## 3. 选择一个安装来源

[hacs.json](../hacs.json) 声明的最低 HA 版本为 `2026.10.0`。已有原版用户请先看第 8 节。首次发版前，候选包仅供隔离测试。中国区和国际区的实测情况以各版说明为准。

### 正式版与 HACS

1. 在[本仓库的发布页](https://github.com/Treasoni/hass-ttlock/releases)确认有正式版及 `ttlock.zip`，先备份 HA。没有正式版时请勿把默认开发分支当作稳定版。
2. 打开 HACS 右上角菜单 → [自定义存储库](https://www.hacs.xyz/docs/faq/custom_repositories/)，地址填 `https://github.com/Treasoni/hass-ttlock`，类别选 **Integration（集成）**。核对仓库归属后下载正式版本并重启 HA。
3. 手动安装时，把同一份压缩包解压到 HA 配置目录下的 `custom_components/ttlock/`，确保 `manifest.json` 直接位于此目录。选择一种更新方式即可。新用户重启后进入第 4 节。

### 开发版手动安装

先备份 HA 配置。在 **Docker 宿主机** 上运行以下命令，先用第一条找出 HA 容器名，再把后续命令中的 `homeassistant` 换成实际名称。

```sh
docker ps --format '{{.Names}}  {{.Image}}'
docker inspect --format '{{json .Mounts}}' homeassistant
```

检查挂载信息中是否有 `Destination` 为 `/config` 的持久目录或卷。如果没有，请先参照 [HA Container 安装文档](https://www.home-assistant.io/installation/linux/)确认配置存放位置，避免重建容器时丢失改动。

在配置目录之外下载代码。已经有本分支源码的用户，直接进入仓库根目录即可。

```sh
git clone --branch develop --single-branch https://github.com/Treasoni/hass-ttlock.git
cd hass-ttlock
git rev-parse --short HEAD
```

记下最后一条命令输出的 Git 提交号。以下首次安装命令适用于 Linux 宿主机的 Bash。若目标目录已存在，命令会停止，请转到文末的更新与回退步骤。

```sh
docker exec homeassistant sh -c 'test ! -e /config/custom_components/ttlock && mkdir -p /config/custom_components' &&
docker cp ./custom_components/ttlock homeassistant:/config/custom_components/ &&
docker exec homeassistant test -f /config/custom_components/ttlock/manifest.json &&
docker restart homeassistant
```

如果 [`docker cp`](https://docs.docker.com/reference/cli/docker/container/cp/) 无法写入挂载目录，或者你想用文件管理器安装，可在分支页面选择 **Code → Download ZIP**。解压后只复制 `custom_components/ttlock` 整个目录到挂载的 HA 配置目录下的 `custom_components`，再重启容器。两种方式都应得到 `/config/custom_components/ttlock/manifest.json`，中间只有一层 `ttlock`。

## 4. 在 HA 添加 TTLock

1. 等 HA 重新启动，进入 **设置 → 设备与服务 → 添加集成**，搜索 **TTLock**。
2. 按第 2 节填写应用凭据。若 HA 已保存过凭据，选择与当前区域匹配的应用。
3. 在 **Region** 里，中国区用户要把默认的 **EU / International** 改为 **China**。填入手机 App 账号与密码，提交。
4. 出现 Webhook 地址时可以直接提交完成设置，稍后再注册回调。在 TTLock 集成页打开设备列表，应能找到目标门锁及其 `lock.*` 实体。

进入 **设置 → 设备与服务 → TTLock → 配置**，如需只使用云端读取状态，取消勾选 **Read locks over Bluetooth**，保存。其余选项建议先保留默认值。

| 选项 | 默认间隔 | 更新内容 |
| --- | --- | --- |
| Poll interval | 30 分钟 | 锁是否已上锁 |
| Detail refresh interval | 6 小时 | 电量、名称、网关信号等详情 |

## 5. 验证控制并添加仪表盘

在门锁的设备页打开锁实体，点齿轮复制实体 ID。把下文的 `lock.front_door` 全部替换成实际 ID。先核对门锁位置，再在 **开发者工具 → 动作 → YAML 模式** 中运行一次状态刷新。

```yaml
action: ttlock.update_state
target:
  entity_id: lock.front_door
```

在现场满足第 1 节的安全条件后，将上例中的 `ttlock.update_state` 改成 `lock.unlock`，执行一次并确认实际开锁。随后改成 `lock.lock`，执行并确认重新上锁。可用的[门锁动作](https://www.home-assistant.io/integrations/lock/)使用相同的目标格式。

**验收标准**是门锁确实完成动作，HA 中该实体的状态也随之变化。状态滞后时可再刷新一次，避免频繁调用消耗 API 配额。锁舌状态和门扇是否关好是两件事，离开前请现场确认。

在可编辑的仪表盘中选择 **编辑 → 添加卡片 → 手动**，粘贴以下[实体卡片](https://www.home-assistant.io/dashboards/entities/)配置并保存。请只向获准操作该门锁的用户提供控制权限。

```yaml
type: entities
title: 门锁
show_header_toggle: false
entities:
  - entity: lock.front_door
    name: 入户门
```

## 6. 可选配置 Webhook 推送

看到 **Register your TTLock webhook URL** 时，表示 HA 还没收到有效推送。**这个提醒本身不会阻止主动开关锁，也不会引起 `-4043`。** 只用定时轮询可以暂时保留提醒，但 App 等其他渠道产生的变化可能要等到下次轮询才显示。

如果希望尽快收到开锁事件，可按以下步骤配置[锁记录回调](https://cnopen.ttlock.com/document-pages/cloud/lockRecord/notify)。

1. 在 **TTLock → 配置** 中复制当前完整的 Webhook URL。仅在已有安全的公网 HTTPS 回调地址时继续。内网地址或要求先登录的页面无法供通通锁服务器直接访问。
2. 中国区请直接打开[中国区开放平台](https://cnopen.ttlock.com/manager)，即使 HA 的提示链接打开了其他区域。进入 **管理中心 → 应用详情**，把网址填入 **回调地址（Callback URL）** 并保存。一个应用共用一个地址，修改前确认没有其他系统依赖原地址。
3. 确认门锁管理员账号已通过这个应用登录集成。在现场用手机 App 开锁、复锁，查看 HA 是否收到事件。首次收到有效记录后，注册回调的提醒应消失。自动闭锁等事件可能没有推送，仍需保留轮询。

请把完整回调地址当作密钥保管。没有合适的 HTTPS 地址时，保留轮询即可，无需为此关闭 HA 登录保护。参阅 [HA 安全配置](https://www.home-assistant.io/docs/configuration/securing/)。

## 7. 按现象排查

| 现象 | 先检查什么 |
| --- | --- |
| 搜不到 TTLock | 检查 HA 版本、`manifest.json` 所在层级和容器是否已重启。刷新浏览器后仍无结果，查看 **设置 → 系统 → 日志** 中的 `ttlock` 加载错误 |
| 提示 Client ID 无效 | 核对区域、应用审核状态及成对的 ID 和 Secret。在 **设置 → 设备与服务 → 右上角菜单 → [应用凭据](https://www.home-assistant.io/integrations/application_credentials/)** 检查是否选用了旧应用 |
| 密码错误或登录后没有门锁 | 用相同账号登录手机 App，检查能否看到目标门锁。核对 HA 中所选区域和共享电子钥匙的有效期 |
| 开锁返回 `-4043` 或提示不支持该操作 | 按[通通锁官方建议](https://cnopen.ttlock.com/document-pages/cloud/gateway/unlock)，让管理员靠近门锁用蓝牙检查 **远程开锁**，换锁或重新添加后尤其需要复查。共享门锁还要为该电子钥匙开启远程权限，确认未冻结、未过期。重做第 1 节的移动网络测试，再试 HA。仍失败时核实型号和固件是否支持该操作 |
| 门锁不可用或操作超时 | 先在 App 检查网关是否在线、与门锁距离是否合适，或 Wi-Fi 锁是否在线，再重新加载集成。若提示时间错误，检查宿主机时钟同步 |
| 能控制但状态更新慢 | 用 `ttlock.update_state` 单次核对。若已配置推送，核对当前回调地址、管理员账号和开发者应用，参阅[官方常见问题](https://cnopen.ttlock.com/document-pages/example/FAQ) |

需要提交问题时，提供 HA 版本、安装时记下的 Git 提交号、失败动作及错误码。公开截图或诊断文件前，遮盖账号、设备标识、门锁记录、凭据和回调地址。

## 8. 更新与回退

原版和本仓库共用 `ttlock` 目录。迁移前建立[可恢复的 HA 备份](https://www.home-assistant.io/common-tasks/general/backups/)，保存原版安装包，记下实体 ID、自动化引用和更新来源。**不要删除 HA 中的 TTLock 配置条目或应用凭据**。删除最后一个账号条目可能清除共享云回调。

切换来源时先停止旧仓库对目录的管理，再安装本仓库版本。不要装好新版后再通过旧仓库卸载。若 HACS 阻止切换或要求删除已配置的集成，先停止操作，保留原版并查阅本版迁移说明。首次切换路径以隔离环境验收结果为准。安装后确认只有一个来源，原实体、网关、自动化、状态和事件回调仍正常。

HACS 用户在同一来源内可以[选择上一正式版](https://www.hacs.xyz/docs/use/repositories/dashboard/#downloading-a-specific-version-of-a-repository)重新下载并重启。如果发布说明标明旧版无法读取新配置，需按说明恢复升级前的兼容备份。恢复所选范围会影响备份之后的修改。恢复后复查账号授权和外部回调。

手动安装的用户按以下步骤处理。

1. **备份。** 记录当前提交号，备份 HA 配置。把旧的 `ttlock` 目录另存到仓库和 `custom_components` 之外的私有位置。若原来由 HACS 管理，先确认后续只用一种方式更新。
2. **更新。** 在新的目录取得目标版本源码。将旧 `ttlock` 目录完整移出 `custom_components`，按第 3 节复制新版并重启，避免新旧文件混用。按第 5 节复查实体和实际动作。
3. **回退。** 如果新版加载或控制异常，将新版目录移出，恢复备份的旧 `ttlock` 目录，重启容器并复查。若配置也有变更，再评估是否需要恢复对应的 HA 备份。
