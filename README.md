# hass-ttlock

**[中文教程 · 在 Home Assistant 中接入通通锁云服务](docs/guide-zh-CN.md)**

使用 Docker 部署 Home Assistant 的用户，可以从这里开始。教程涵盖中国区开发者应用、网关配置、远程开关锁、仪表盘和 `-4043` 排障。HA 2026.11 起可使用内置 Marketplace，2026.10.x 用户仍可使用 HACS。两种版本都支持手动安装。

本仓库由 Treasoni 独立维护，基于 [Jonas Bergler 的原版集成](https://github.com/jbergler/hass-ttlock)。**已完成中国区真机验证的是原版，本仓库候选包仍待现场验收。** 首次正式发布前，请只在隔离环境中试用候选包。参阅[迁移与回退指南](docs/guide-zh-CN.md#8-更新与回退)和[维护指南](docs/maintenance.md)。

## About this integration

Home Assistant integration for TTLock-based locks. It uses the TTLock cloud for setup and control, and can read lock state directly over Bluetooth.

[Releases](https://github.com/Treasoni/hass-ttlock/releases) · [Test runs](https://github.com/Treasoni/hass-ttlock/actions/workflows/lint_test.yml) · [Coverage](https://app.codecov.io/github/Treasoni/hass-ttlock) · [Report an issue](https://github.com/Treasoni/hass-ttlock/issues/new/choose)

## Features

- Lock and unlock through a TTLock gateway or the lock's built-in Wi-Fi
- Read lock, battery, and supported door state over Home Assistant's Bluetooth
- Use an ESPHome Bluetooth proxy when the lock is not close to Home Assistant
- Receive near-real-time updates through a TTLock webhook
- Use locks shared from another TTLock account
- See gateway status and signal strength
- Manage passage mode, autolock, passcodes, IC cards, and fingerprints
- View lock records, the last operator, and the last trigger

Bluetooth reads are local, but Bluetooth control is not supported. Locking and unlocking still need a working cloud route through a TTLock gateway or the lock's built-in Wi-Fi.

## How updates reach Home Assistant

| Method | What it does | When it runs |
|---|---|---|
| Webhook | Sends lock events from TTLock to Home Assistant | Near real time when the callback URL works |
| Cloud polling | Checks lock state and refreshes lock details | State every 30 minutes and details every 6 hours by default |
| Bluetooth | Reads lock, battery, and supported door state directly | During state checks, plus every 5 minutes for a lock with no cloud route |

The polling intervals and Bluetooth setting are under **Settings > Devices & services > TTLock > Configure**. Webhooks are still the fastest update path for locks with a gateway or built-in Wi-Fi.

## What you need

| Goal | What you need |
|---|---|
| Set up the integration | A TTLock account and an approved TTLock Developer application |
| Lock or unlock from Home Assistant | A TTLock gateway or built-in Wi-Fi, with Remote unlock enabled |
| Get near-real-time updates | A webhook URL that TTLock can reach from the public internet |
| Read state over Bluetooth | A Home Assistant Bluetooth adapter or ESPHome Bluetooth proxy in range |
| Read a lock without a gateway or Wi-Fi | Bluetooth range for scheduled updates |

## Installation and setup

### Choose one installation source

Home Assistant **2026.10.0 or later** is required. Check [this fork's releases](https://github.com/Treasoni/hass-ttlock/releases) for a stable version with `ttlock.zip`. Both Marketplace and HACS read [hacs.json](hacs.json) to find the [ZIP release asset](https://contributors.home-assistant.io/marketplace/reference/hacs-json/). Until one is published, use candidates only in an isolated test instance.

**Already using the original integration?** Read [Updates and switching sources](#updates-and-switching-sources) first. For a new installation, [back up Home Assistant](https://www.home-assistant.io/common-tasks/general/backups/) and choose one method.

| Home Assistant version | How to install this fork |
|---|---|
| [2026.11 and later](https://www.home-assistant.io/blog/2026/11/04/release-202611/), including Container | Open **Settings > Marketplace > Add from link**. Connect GitHub when prompted. Enter `https://github.com/Treasoni/hass-ttlock` under **GitHub link** and select **Add**. If asked for a type, choose **Integration**. Open the repository, select **Install**, review the version and confirm. Follow any restart prompt. |
| 2026.10.x with HACS | In **HACS > ⋮ > [Custom repositories](https://www.hacs.xyz/docs/faq/custom_repositories/)**, add `https://github.com/Treasoni/hass-ttlock` as **Integration**. Download the stable release and restart Home Assistant. |
| Any supported version, manual installation | Extract the release asset `ttlock.zip` into an empty `custom_components/ttlock/` in the HA configuration folder. Check that `manifest.json` sits directly inside that directory and restart Home Assistant. |

### Create a TTLock Developer application

TTLock has separate EU/International and China clouds. Your TTLock account and Developer application must use the same cloud.

| Region | Developer portal |
|---|---|
| EU / International | [euopen.ttlock.com](https://euopen.ttlock.com/manager) |
| China | [cnopen.ttlock.com](https://cnopen.ttlock.com/manager) |

Accounts, Developer applications, and locks are not shared between these clouds. Using EU and China entries at the same time in one Home Assistant installation is not currently documented as supported.

1. Create a Developer account in the matching portal and register an application. Wait for approval.
2. Continue in the setup dialog if [Marketplace](https://www.home-assistant.io/integrations/marketplace/) opened it. Otherwise, [add TTLock](https://my.home-assistant.io/redirect/config_flow_start/?domain=ttlock) under **Settings > Devices & services > Add integration**.
3. Enter the Client ID and Client Secret from your Developer application.
4. Choose your region, then enter the username and password from the TTLock mobile app. For mainland China accounts, change the default **EU / International** to **China**.
5. Submit the webhook screen to finish. You can register the callback later. Cloud control and scheduled polling work without a public Home Assistant URL.

### Optional webhook updates

For near-real-time events, copy the webhook URL into the **Callback URL** field of your Developer application. The webhook repair notice clears after Home Assistant receives a valid event.

The webhook URL must be reachable from the public internet. It cannot be behind a VPN login, HTTP authentication, Cloudflare Access, or another login page. If you protect Home Assistant with a reverse proxy, allow the exact `/api/webhook/...` path without authentication.

You can find the webhook URL again under **Settings > Devices & services > TTLock > Configure**. Locks still update by polling if the webhook is not working.

TTLock allows one callback URL per Developer application. If several TTLock accounts use the same Client ID, this integration shares one webhook URL between them.

### Updates and switching sources

When you upgrade to 2026.11 or later, [Marketplace migrates HACS installations](https://www.home-assistant.io/integrations/marketplace/#coming-from-hacs) on startup. If you installed `jbergler/hass-ttlock`, your update source stays with that project. Keep GitHub connected for custom repository updates. Install updates under **Settings > Updates** and restart Home Assistant. To roll back a Marketplace update, restore the pre-update backup.

Both repositories share the `ttlock` domain and directory. Before switching to this fork, save the original package and a restorable HA backup, then check the release's migration instructions in an isolated instance. Keep the existing TTLock entries and application credentials. If switching requires deleting them or leaves two sources managing the same directory, stop and keep the original installation.

### Enable Remote unlock

Remote unlock must be enabled for each lock before Home Assistant can lock or unlock it.

1. Stand near the lock with the TTLock mobile app.
2. Open the lock settings and enable **Remote unlock**.

Replacing or re-adding a lock can turn this setting off. [This video](https://www.youtube.com/watch?v=ni-38QpoNA4) shows the process.

## Bluetooth

Local Bluetooth is enabled by default when Home Assistant's [Bluetooth integration](https://www.home-assistant.io/integrations/bluetooth/) is set up. It also works through ESPHome Bluetooth proxies.

The integration gets the read key from the TTLock cloud. It does not need a second mobile-app login. A successful read reports lock, battery, and supported door state.

TTLock's legacy Bluetooth protocol does not authenticate status messages. Avoid using a Bluetooth reading alone to authorize access. For cloud-only checks on a lock with a gateway or Wi-Fi, clear **Read locks over Bluetooth** under **Configure**. See the [protocol review](docs/adr/0003-local-ble-transport.md#security-review-for-legacy-status-reads).

- Bluetooth cannot lock or unlock the device. TTLock's Developer API does not provide the secret needed for those commands.
- A lock with a gateway or built-in Wi-Fi keeps using webhook updates. Bluetooth handles the state check locally when it can.
- A lock without a cloud route is read over Bluetooth every 5 minutes. A manual turn may take that long to appear in Home Assistant.
- The Bluetooth Signal sensor shows whether the lock is in range. Around -80 dBm and below, connections can be slow or fail.

## Shared locks

The integration discovers owned locks and Shared locks. TTLock represents each account's access to a lock as an Ekey.

- The `owner` and `authorized` Access levels can use management actions.
- The `member` Access level can read state. It can lock or unlock only when the owner enabled Remote unlock for its Ekey.
- A frozen, expired, or not-yet-valid Ekey cannot control the lock.

## Entities

Entities appear only when the lock supports the feature.

- Lock control and state
- Lock battery and door-sensor battery
- Door state
- Last operator and last trigger
- Passage mode
- Autolock and lock sound
- Gateway status
- Gateway Signal and Bluetooth Signal diagnostic sensors, disabled by default

## Actions

Actions are under **Developer tools > Actions**. Some management actions require owner or authorized-admin access.

- Configure passage mode and autolock
- Force a state refresh with `ttlock.update_state`
- Create, list, modify, delete, and clean up passcodes
- List lock records
- List, add, rename, and delete IC cards
- List, rename, and delete fingerprints

Calling `ttlock.update_state` often can use a large part of the TTLock API allowance when Bluetooth is unavailable. Do not run it every few seconds.

## Community-reported locks

These reports come from the original project. A user has tested the original integration on a real lock in the China region. This fork's candidate still needs its own [on-device checks](docs/acceptance-zh-CN.md). Support varies by model and firmware.

You can report your lock model, firmware, connection method and tested features in [this fork's issue tracker](https://github.com/Treasoni/hass-ttlock/issues). Omit identifiers and access details.

- [Catchface Smart Lock](https://s.click.aliexpress.com/e/_DFtl1Wd)
- [Cielsa Dawn Fingerprint Digital Doorknob](https://www.amazon.com/dp/B09B557YZK)
- [E-Lok 9 series](https://www.e-lok.com/9-series)
- [Raykube locks](https://raukube0001.aliexpress.com/store/1864009/search?SearchText=TT+Lock)
- [Simpled locks](https://simpled.uk/)
- [TOTOWISER locks](https://www.amazon.com.au/gp/product/B08TQKW3JC)
- [YRHAND locks](https://yrhandlock.com)

## Troubleshooting

Check the installed version and update source. Save diagnostics from the affected TTLock device privately before making changes. If a compatible fix is available from the same source, back up, update and restart Home Assistant.

### No lock appears after setup

1. Check that the selected region matches the TTLock account and Developer application.
2. Check whether the lock is owned by the account or shared with it.
3. Open the integration or device diagnostics and check the gateway, Wi-Fi, and Bluetooth connection details.
4. For a gateway-paired lock, restart the gateway and reload the integration.
5. If TTLock still reports no gateway, remove and re-add the lock in the TTLock app only after saving diagnostics.

### A lock is unavailable

The lock is unavailable when neither the TTLock cloud nor Bluetooth can reach it. Check the gateway status and the disabled-by-default Gateway Signal and Bluetooth Signal sensors.

### Changes appear only after a poll

Open **Configure**, copy the webhook URL, and make sure it matches the Callback URL in the TTLock Developer portal. Check that TTLock can reach it without passing through a login page.

### Lock or unlock fails

For `-4043`, **The function is not supported for this lock**, or a read-only control, enable Remote unlock in the TTLock mobile app while standing near the lock. Check it again after replacing or re-adding a lock.

For a Shared lock, the owner must also enable Remote unlock for your Ekey.

### Invalid Client ID

Check the Client ID and Client Secret for the selected region under [Application Credentials](https://www.home-assistant.io/integrations/application_credentials). When setting up a new account, select the matching Developer application. Preserve credentials that existing entries use.

### Invalid username or password

Use the username and password from the TTLock or branded mobile app. Do not use the Developer portal login.

### The battery differs from the TTLock app

Home Assistant uses the battery value from the latest state read. The TTLock app or lock details may show an older cached value.

### TTLock reports a date or time error

Check the Home Assistant host's time, timezone, and NTP setup before changing credentials.

### A removed lock or gateway remains in Home Assistant

After it no longer has any entities and is gone from the TTLock account, remove the old device from its Home Assistant device page.

## Reporting issues

[Report a problem](https://github.com/Treasoni/hass-ttlock/issues/new/choose) with the HA and integration versions, installation source, region, transport, reproduction steps and sanitized error code. Use fictional values. Keep diagnostic downloads and raw logs private. They may contain traffic, access details, callbacks and lock history.

## Development

Development takes place on `develop`. Stable releases will come from `main` after verification. For contributors using Codex or Claude Code, see the [project setup guide](docs/ai/overview.md). These tools are optional for Home Assistant users.

TTLock publishes separate Cloud API documentation for [EU / International](https://euopen.ttlock.com/document) and [China](https://cnopen.ttlock.com/document).

## Credits

This fork is maintained by [Treasoni](https://github.com/Treasoni). Thanks to [Jonas Bergler and the original contributors](https://github.com/jbergler/hass-ttlock/graphs/contributors) for the upstream integration. See the [MIT license](LICENSE). The [original author's sponsor link](https://www.buymeacoffee.com/jbergler) supports Jonas Bergler.
