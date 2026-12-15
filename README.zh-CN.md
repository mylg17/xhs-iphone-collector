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

## 环境要求

- 一台装有完整 **Xcode** 的 Mac（Apple 芯片或带 T2 芯片的 Intel Mac），约 25 GB 可用磁盘
- 一台 **iOS 15 及以上** 的实体 iPhone（已在 iPhone XR / iOS 18.7.9 上验证），USB 连接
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
团队 ID（`XHS_XCODE_ORG_ID`）在 Apple Developer 账号里也能看到。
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

## 工作原理

- **无障碍树**（通过 WDA 的页面源码）提供卡片信息、笔记正文（`label="笔记正文"` → `value`）和各种计数。
- **评论正文是 Flutter 渲染的，不在无障碍树里**，所以通过截图 + macOS **Vision OCR** 采集，
  识别级别为 `recognitionLevel=0`（`zh-Hans` 只在 fast 级别支持），再做过滤。
- **坐标用窗口尺寸的比例表示**，只用在少数没有元素标识的地方（弹窗、搜索图标、返回按钮），其余都靠元素定位。

更多：[架构](docs/architecture.md) · [兼容性](docs/compatibility.md) · [排错](docs/troubleshooting.md) · [案例复盘](docs/case-study.md)

## 已知限制

- 评论靠 OCR，偶尔会混入用户名/日期行，或出现标点变体。
- 列表里的卡片标题会被 App 自身截断（`…`）。
- 坐标按屏幕比例定义，已在 414×896 分辨率上验证；换其他分辨率要复核。
- 手机必须保持解锁；锁屏会让 WDA 会话中断。
- App 更新后 label 名称可能变化，需要重新抓页面源码并调整解析器。

## 使用提醒

本项目用于个人研究，或在你自己设备、自己账号上的授权数据采集。
它不绕过登录、验证码或支付。自动化操作可能违反小红书服务条款或触发风控——
使用风险自负，并请控制请求节奏（内置的随机停顿就是为此设计的）。
不要用它刷屏，也不要做损害平台的规模化抓取。

## 许可证

MIT — 见 [LICENSE](LICENSE)。
