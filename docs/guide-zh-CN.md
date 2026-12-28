# 在 Home Assistant Container 中接入通通锁

本文适用于已经用 Docker 运行 Home Assistant（HA）的用户。完成后，你可以在 HA 查看门锁状态，手动上锁、开锁，并把门锁放到仪表盘。**只用云端控制和轮询时，HA 需要能访问通通锁云服务，无需向公网开放 HA。**

如果你已经在用 [jbergler 的原版集成](https://github.com/jbergler/hass-ttlock)，请先看[更新与回退](#8-更新与回退)。原版已有中国区真机验证记录，本仓库的候选包仍待[现场验收](acceptance-zh-CN.md)。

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

本集成最低支持 **HA 2026.10.0**。安装前先[备份 HA](https://www.home-assistant.io/common-tasks/general/backups/)，再到[本仓库的发布页](https://github.com/Treasoni/hass-ttlock/releases)确认有兼容的正式版和附件 `ttlock.zip`。Marketplace 和 HACS 都按 [hacs.json](../hacs.json) 中的 [`zip_release` 和 `filename`](https://contributors.home-assistant.io/marketplace/reference/hacs-json/) 查找这个附件。首次正式发布前，候选包和开发分支只供隔离测试。

### HA 2026.11 及以上，使用内置 Marketplace

从 [HA 2026.11](https://www.home-assistant.io/blog/2026/11/04/release-202611/) 起，Container 也内置了 [Marketplace](https://www.home-assistant.io/integrations/marketplace/)，无需另装 HACS。

1. 打开 **设置 → Marketplace**。首次使用时阅读社区内容提示，确认接受后，点击右上角的 **Add from link**。
2. 添加自定义仓库需要连接 GitHub。按提示打开 GitHub 页面，输入设备授权码并确认。已连接的用户可跳过这一步。
3. 在 **GitHub link** 填入 `https://github.com/Treasoni/hass-ttlock`，点击 **Add**。如果提示选择 **Type**，选 **Integration** 后再点 **Add**。
4. 在列表中打开该仓库，确认维护者是 `Treasoni`，点击 **Install**，核对版本后确认安装。若直接进入配置页，接着按第 4 节填写。若提示重启，先重启 HA。

### HA 2026.10.x，使用旧版 HACS

已安装 HACS 的用户可继续用它。打开 **HACS → 右上角 ⋮ → [Custom repositories](https://www.hacs.xyz/docs/faq/custom_repositories/)**，添加 `https://github.com/Treasoni/hass-ttlock`，类型选 **Integration**。打开该仓库，点击 **Download** 下载正式版，重启 HA 后进入第 4 节。

### 手动安装正式版

所有受支持的版本都可以手动安装。下载发布附件 `ttlock.zip`，在 HA 配置目录下新建空的 `custom_components/ttlock/` 并将附件解压到其中。确认容器内的路径为 `/config/custom_components/ttlock/manifest.json`，再重启 HA 并进入第 4 节。若目录已存在，请先按第 8 节核对来源。

### 手动安装开发版，仅供隔离测试

在 **Docker 宿主机** 上运行以下命令，先用第一条找出 HA 容器名，再把后续命令中的 `homeassistant` 换成实际名称。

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

1. 如果 Marketplace 已打开 TTLock 配置页，直接继续。否则进入 **设置 → 设备与服务 → 添加集成**，搜索 **TTLock**。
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
| Marketplace 搜不到本仓库 | 按第 3 节用 **Add from link** 添加自定义仓库，检查 GitHub 连接和发布页的 `ttlock.zip`。只看名称可能选中原版 |
| 已安装但添加集成时搜不到 TTLock | 检查 HA 版本、`manifest.json` 所在层级及是否有重启提示。刷新浏览器后仍无结果，查看 **设置 → 系统 → 日志** 中的 `ttlock` 加载错误 |
| 提示 Client ID 无效 | 核对区域、应用审核状态及成对的 ID 和 Secret。在 **设置 → 设备与服务 → 右上角菜单 → [应用凭据](https://www.home-assistant.io/integrations/application_credentials/)** 检查是否选用了旧应用 |
| 密码错误或登录后没有门锁 | 用相同账号登录手机 App，检查能否看到目标门锁。核对 HA 中所选区域和共享电子钥匙的有效期 |
| 开锁返回 `-4043` 或提示不支持该操作 | 按[通通锁官方建议](https://cnopen.ttlock.com/document-pages/cloud/gateway/unlock)，让管理员靠近门锁用蓝牙检查 **远程开锁**，换锁或重新添加后尤其需要复查。共享门锁还要为该电子钥匙开启远程权限，确认未冻结、未过期。重做第 1 节的移动网络测试，再试 HA。仍失败时核实型号和固件是否支持该操作 |
| 门锁不可用或操作超时 | 先在 App 检查网关是否在线、与门锁距离是否合适，或 Wi-Fi 锁是否在线，再重新加载集成。若提示时间错误，检查宿主机时钟同步 |
| 能控制但状态更新慢 | 用 `ttlock.update_state` 单次核对。若已配置推送，核对当前回调地址、管理员账号和开发者应用，参阅[官方常见问题](https://cnopen.ttlock.com/document-pages/example/FAQ) |

需要提交问题时，提供 HA 版本、安装来源、集成版本或 Git 提交号、失败动作及错误码。请将原始诊断文件和日志留在本机。分享截图前遮盖账号、设备标识、门锁记录、凭据和回调地址。

## 8. 更新与回退

### 从 HACS 升级到 Marketplace

升级至 HA 2026.11 或更高版本后，HA 启动时会[自动迁移 HACS 已安装的内容](https://www.home-assistant.io/integrations/marketplace/#coming-from-hacs)。如果原来装的是 `jbergler/hass-ttlock`，迁移后仍由原仓库提供更新。只想继续用原版的用户，无需添加本仓库或重新配置 TTLock。

### 切换到本仓库

两个仓库的集成域都是 `ttlock`，使用同一个 `custom_components/ttlock/` 目录。切换前建立[可恢复的 HA 备份](https://www.home-assistant.io/common-tasks/general/backups/)，保存原版安装包，记下实体 ID、自动化引用和更新来源。**保留 HA 中的 TTLock 配置条目和应用凭据。** 删除最后一个账号条目可能清除共享云回调。

先在隔离环境按目标版本的迁移说明验证切换和回退。若 Marketplace 或 HACS 要求删除现有配置、提示目录冲突，或无法确认只有一个仓库管理此目录，请停止切换并保留原版。切勿在安装新版后再用旧来源卸载。切换后检查原实体、网关、自动化、状态和事件回调。

### 在同一来源更新或回退

- **Marketplace。** 保持 GitHub 连接以检查自定义仓库更新。在 **设置 → 更新** 查看发布说明，备份后安装并重启 HA。若需回退，按[官方建议](https://www.home-assistant.io/integrations/marketplace/#installing-another-version)恢复更新前的备份，避免用 **Install another version** 直接降级。
- **旧版 HACS。** 在同一仓库内下载兼容版本并重启。若需要[重新下载指定版本](https://www.hacs.xyz/docs/use/repositories/dashboard/#downloading-a-specific-version-of-a-repository)，先确认它可以读取现有配置，否则恢复对应的备份。

恢复备份会影响所选范围内备份之后的修改。恢复后复查账号授权和外部回调。

手动安装的用户按以下步骤处理。

1. **备份。** 记录当前版本或提交号，备份 HA 配置。把旧的 `ttlock` 目录另存到仓库和 `custom_components` 之外的私有位置。
2. **更新。** 将旧 `ttlock` 目录完整移出 `custom_components`，按第 3 节解压目标版本的 `ttlock.zip` 或在测试环境复制源码并重启，避免新旧文件混用。按第 5 节复查实体和实际动作。
3. **回退。** 如果新版加载或控制异常，将新版目录移出，恢复备份的旧 `ttlock` 目录，重启容器并复查。若配置也有变更，再评估是否需要恢复对应的 HA 备份。
