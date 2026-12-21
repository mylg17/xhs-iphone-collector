# xhs-iphone-collector

通过 **Appium + WebDriverAgent** 驱动真实 iPhone 上的**小红书 App**，直接从小红书 App 的界面采集数据，并以拟人化方式操作（随机停顿、缓动滑动、按压时长抖动）。

不需要越狱，不走逆向出来的网页接口，也不依赖 Appium 客户端库——Python 侧直接调用 WebDriver HTTP 接口，依赖极少。

English: [README.md](README.md)

## 能采什么

| 命令 | 数据 |
|---|---|
| `search <关键词> --pages N --notes M --comments` | 笔记卡片（标题、作者、点赞数、日期）+ 笔记详情（正文、点赞/收藏/评论数）+ 评论（OCR） |
| `feed --pages N` | 首页「发现」推荐流卡片 |
| `hot --pages N` | 「热点」标签页卡片 |
| `author --pages N` | 博主主页与笔记列表（在笔记详情页时运行） |

输出为 JSONL，默认写在 `~/xhs-data/` 下（可用 `XHS_DATA_DIR` 改）。

## 截图

| 首页发现流 | 笔记详情 |
|---|---|
| ![首页发现流](docs/images/demo-feed.jpg) | ![笔记详情](docs/images/demo-note.jpg) |

## 本开发机型（实际验证环境）

| 项目 | 版本 / 型号 |
|---|---|
| 手机 | iPhone XR（型号标识 `iPhone11,8`），iOS 18.7.9（22H355），USB 连接 |
| 主机 | Apple M4 Mac，macOS 26.6.2 |
| Xcode | 27.2（27B52），iOS SDK 27.2 |
| Appium | 4.0.2，`appium-xcuitest-driver` 13.8.6 |
| 签名 | 付费 Apple Developer 团队；WDA 包名可配置，示例为 `com.example.wda.runner` |

另在 **iPhone 7（iPhone9,1）· iOS 15.8.8** 上调通：iOS 15 需要用 **Xcode 26.2**（Xcode 27 起不再支持调试 iOS 17 以下的设备），并额外安装 iOS 平台组件（`xcodebuild -downloadPlatform iOS`，当时拉到的是 iOS 26.3.1 Simulator）。

已实跑验证的范围：关键词搜索列表、笔记详情（正文、点赞/收藏/评论数）、评论 OCR 采集、博主主页与笔记列表、首页推荐流。
`hot`（热点入口）代码已实现但未实测。

## 适用机型与系统

| 设备 / 系统 | 是否适用 | 说明 |
|---|---|---|
| iPhone 6s 及以后，iOS 15–18 | 适用 | iOS 16+ 必须开启开发者模式；iOS 15–16 设备需用 Xcode 26（Xcode 27 只调试 iOS 17+）；已在 iPhone 7 / iOS 15.8.8 上实测 |
| iPhone 11 及以后，iOS 26 | 适用 | 同一套 WDA 方案 |
| iPhone XR / XS / XS Max | 适用（WDA） | 机型停在 iOS 18；面向 iOS 26 的工具用不了 |
| iPad（iPadOS 15+） | 部分适用 | XCUITest 支持，但小红书平板布局不同，需要重新核对元素与坐标 |
| iOS 15 以下 | 不适用（本机环境） | 需要更老的 Xcode，macOS 26 无法运行 |
| Android | 不适用 | 本仓库只针对 iOS；Android 需要 adb + UIAutomator/Appium 等另一套方案 |

换设备注意：

- `xhs/flows.py` 里的坐标按窗口尺寸比例定义，大多数 iPhone 分辨率能适配，但搜索图标、返回按钮、作者名、底部 tab 的位置仍需在新机型上复核。
- 修改 `.env` 里的 `XHS_UDID`、`XHS_DEVICE_NAME`；新设备需重新开启开发者模式并在手机上信任电脑。
- 设备会自动注册到团队（`-allowProvisioningDeviceRegistration`）。
- 小红书 App 更新可能改动无障碍 label，解析不到卡片时重新抓取页面源码调整 `xhs/parse.py`、`xhs/flows.py`。

## 技术架构

```
Mac                                                   iPhone
┌────────────────────────────┐                ┌─────────────────────┐
│ cli.py                      │                │                     │
│  └─ xhs/cli.py              │  Appium HTTP   │ WebDriverAgent      │
│      └─ flows.py            │───────────────▶│  (XCTest runner)    │
│          └─ driver.py ───────┼── 裸 HTTP ───▶│   └─ accessibility  │
│          Appium server       │                │      tree + events  │
│  └─ human.py (点击/滑动)     │◀───────────────│                     │
│  └─ parse.py (XML 解析)      │   page source  │  小红书 App         │
│  └─ ocr.py (Vision) ◀───────┼── 截图 ────────│                     │
└────────────────────────────┘                └─────────────────────┘
```

分层说明：

1. **入口**：`cli.py` / `xhs/cli.py` 提供 `feed`、`search`、`hot`、`author`、`home`、`launch` 子命令；`session.py` 负责建立 Appium 会话。
2. **驱动**：`xhs/driver.py` 用标准库直接发 WebDriver HTTP 请求（Appium 默认 `127.0.0.1:4723`），不依赖 Appium Python 客户端；`session.py` 从环境变量组装签名能力（UDID、团队 ID、WDA 包名等）。
3. **设备端**：Appium 通过 xcuitest driver 启动装在 iPhone 上的 WebDriverAgent（XCTest runner），由它暴露无障碍树并注入触摸事件。WDA 是普通开发者签名 App，不越狱。
4. **解析**：`xhs/parse.py` 解析 WDA 返回的 XML：
   - 列表页：`Cell` / `Image` / `Other` 容器内的 `StaticText`（标题、作者、日期）与数值 `Button`（点赞数）；
   - 详情页：`label="笔记正文"` 的 `value` 为正文，底栏 `点赞/收藏/评论` 按钮的 `value` 为计数；
   - 主页：`小红书号`、`IP` 等字段。
5. **OCR**：评论正文是 Flutter 渲染的，不在无障碍树里。`xhs/ocr.py` 对截图跑 macOS Vision（`recognitionLevel=0`，`zh-Hans` 只支持 fast 级别），再按位置、置信度、用户名表过滤。
6. **拟人化**：`xhs/human.py` 用 W3C pointer actions 实现点击/滑动：随机停顿、缓动滑动曲线、随机按压时长；`flows.py` 根据页面元素算坐标，盲区用窗口比例坐标。
7. **存储**：采集结果以 JSONL 追加写入 `XHS_DATA_DIR`；会话 ID 存在 `~/.xhs-agent/session_id`；所有个人配置在环境变量 / `.env`。
8. **健壮性**：`source_root` 带重试，会话断开/设备锁屏时给出可读报错；`try_open_note` 校验打开笔记的正文与卡片标题一致；评论区域要先看到「共 N 条评论」标题才开始 OCR。

## 环境要求

- 一台装有完整 **Xcode** 的 Mac（Apple 芯片或带 T2 芯片的 Intel Mac），约 25 GB 可用磁盘
  - 手机是 iOS 17+：用 Xcode 26 或 27 均可；手机是 iOS 15–16：必须用 Xcode 26（可用 `DEVELOPER_DIR` 指定）
- 一台 **iOS 15 及以上** 的实体 iPhone，USB 连接
- 一个 Apple 开发者团队（免费 Personal Team 也可以，但证书 7 天过期）
- Appium + `appium-xcuitest-driver`
- Python 3.9+ 和 `pyobjc-framework-Vision`（macOS 自带 Vision OCR）

## 一次性配置

```bash
# 1) 同意 Xcode 许可并安装首次运行组件
sudo xcodebuild -license accept
sudo xcodebuild -runFirstLaunch

# 2) iPhone：USB 连接 → 点「信任此电脑」→ 设置 → 隐私与安全性 → 开启开发者模式（需重启确认）
# 3) 安装 Appium 和 xcuitest driver
npm install -g appium
appium driver install xcuitest
# 4) Python 依赖（macOS）
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# 5) 复制 .env.example 为 .env，填上：
#    XHS_UDID、XHS_DEVICE_NAME、XHS_XCODE_ORG_ID、XHS_WDA_BUNDLE_ID
```

用 `xcrun devicectl list devices` 查设备 UDID。
团队 ID（`XHS_XCODE_ORG_ID`）在 Apple Developer 账号里能看到。
记得在 Xcode → 设置 → Apple Accounts 里登录你的 Apple ID，这样 Xcode 才能申请描述文件。

启动 Appium 并建立会话（手机要保持解锁）：

```bash
appium --port 4723 &
set -a; source .env; set +a
python3 session.py                     # 建立 Appium 会话并保存会话 ID
```

如果签名出问题，可以先手动编译 WDA：

```bash
XHS_UDID=... XHS_XCODE_ORG_ID=... XHS_WDA_BUNDLE_ID=... ./scripts/build_wda.sh
```

WDA 第一次装到手机上时，先在桌面点一下 `WebDriverAgentRunner-Runner` 图标，
然后到 设置 → 通用 → VPN 与设备管理 里信任开发证书。

## 用法

```bash
python3 cli.py search 露营 --pages 2 --notes 3 --comments
python3 cli.py feed --pages 2
python3 cli.py hot --pages 1
python3 cli.py author --pages 2        # 当前停在某条笔记的详情页时运行
python3 cli.py home
```

说明：
- `--pages` 是向下翻几屏（每屏之间有随机停顿）。
- `--notes` 是打开几条笔记并读取正文；`--comments` 再加上 OCR 评论（较慢，每次滚动约 2–4 秒）。
- 每一步都有随机延时；手机屏幕要保持常亮、解锁。

## 输出格式（JSONL）

`search.jsonl` / `feed.jsonl` / `hot.jsonl` / `author_notes.jsonl`：

```json
{"kind":"search","title":"...","author":"...","likes":"321","date":"10-19","keyword":"露营"}
```

`notes.jsonl`：

```json
{"kind":"note","keyword":"...","list_title":"...","list_author":"...",
 "body":"...","author":"...","点赞":"321","收藏":"93","评论":"75",
 "comment_count":"75","date":"10月19日",
 "comments":[{"text":"...","y":0.373}]}
```

## 注意事项

- **手机状态**：必须保持解锁、屏幕常亮并连接 USB；锁屏或拔线会让 WDA 会话中断，需要重新 `python3 session.py`。
- **首次信任**：WDA 首次安装后，先在桌面点一次 `WebDriverAgentRunner-Runner`，再到 设置 → 通用 → VPN 与设备管理 里信任开发者证书；之后才能建会话。
- **开发者模式**：iOS 16+ 要在 设置 → 隐私与安全性 里开启并重启确认，否则 xcodebuild 会报 destination 不可用。
- **Xcode 许可**：`sudo xcodebuild -license accept` 输入的是 **Mac 管理员密码**，不是手机的。
- **Apple ID / 团队**：Xcode → 设置 → Apple Accounts 登录账号后才能申请描述文件；团队需在 developer.apple.com 同意最新 Program License Agreement。
- **证书有效期**：免费 Personal Team 签的 WDA 7 天过期，付费团队约 1 年；过期前用 Xcode 重新编译安装。
- **会话超时**：Appium 默认 60 秒无操作就回收会话；`session.py` 已设 `appium:newCommandTimeout=3600`。如果命令报会话失效，重跑 `session.py`。
- **签名报 Invalid trust settings**：说明用户域里给开发证书设了「始终信任」。导出用户域 trust settings、删掉该证书条目再导入即可（详见 `docs/troubleshooting.md`）。
- **数据精度**：评论靠 OCR，可能混入用户名/日期行或标点变体；列表里的标题会被 App 自身截断（`…`）；部分 Flutter 页面元素树为空，只能坐标点击。
- **坐标适配**：坐标按窗口比例定义，已在 414×896 点上验证；换分辨率/换 App 版本要复核。
- **App 改版**：label 名称变化会让卡片解析失效，需要重新抓源码调整解析器。
- **合规与风控**：仅用于个人研究或自己设备、账号下的授权采集；不绕过登录、验证码、支付；自动化操作可能违反平台条款或触发风控，请控制请求节奏（内置随机停顿即为此设计），不要刷屏或规模化抓取。
- **不要把 `.env`、`~/.xhs-agent/`、`~/xhs-data/` 提交到仓库**（`.gitignore` 已忽略会话文件和输出）。

## 许可证

MIT — 见 [LICENSE](LICENSE)。
