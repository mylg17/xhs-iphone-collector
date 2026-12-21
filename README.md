# xhs-iphone-collector

[中文说明](README.zh-CN.md)

Drive the **Xiaohongshu (小红书) iOS app** on a real iPhone through
**Appium + WebDriverAgent**, collect data from the app UI itself, with
human-like interaction (randomized pauses, eased swipes, varied press time).

No jailbreak. No reverse-engineered web API. No Appium client library needed —
the tool talks raw WebDriver HTTP so the Python side has almost no dependencies.

## What it collects

| Command | Data |
|---|---|
| `search <keyword> --pages N --notes M --comments` | note cards (title, author, likes, date) + note detail (body, like/collect/comment counts) + comments (OCR) |
| `feed --pages N` | home discovery feed cards |
| `hot --pages N` | trending-tab cards |
| `author --pages N` | author profile + note list (run while a note is open) |

Output is JSONL under `~/xhs-data/` (override with `XHS_DATA_DIR`).

## Screenshots

| Discovery feed | Note detail |
|---|---|
| ![feed](docs/images/demo-feed.jpg) | ![note detail](docs/images/demo-note.jpg) |

## Tested development setup

| Item | Version / model |
|---|---|
| Phone | iPhone XR (`iPhone11,8`), iOS 18.7.9 (22H355), USB |
| Mac | Apple M4 Mac, macOS 26.6.2 |
| Xcode | 27.2 (27B52), iOS SDK 27.2 |
| Appium | 4.0.2, `appium-xcuitest-driver` 13.8.6 |
| Signing | Paid Apple Developer team; WDA bundle id configurable (example `com.example.wda.runner`) |

Also verified on **iPhone 7 (`iPhone9,1`) · iOS 15.8.8**: iOS 15 requires
**Xcode 26.2** (Xcode 27 no longer supports debugging devices below iOS 17)
plus a downloaded iOS platform component
(`xcodebuild -downloadPlatform iOS`; it fetched iOS 26.3.1 Simulator).

Live-verified flows: keyword search list, note detail (body + like/collect/comment
counts), OCR comment capture, author profile + note list, home discovery feed.
The `hot` entry is implemented but was not exercised live.

## Supported devices and iOS versions

| Device / OS | Works? | Notes |
|---|---|---|
| iPhone 6s or later, iOS 15–18 | Yes | iOS 16+ requires Developer Mode; iOS 15–16 devices need Xcode 26 (Xcode 27 debugs iOS 17+ only); verified on iPhone 7 / iOS 15.8.8 |
| iPhone 11 or later, iOS 26 | Yes | Same WDA route |
| iPhone XR / XS / XS Max | Yes (WDA) | Stuck on iOS 18; iOS 26-only tools won't run |
| iPad (iPadOS 15+) | Partially | XCUITest supports iPad but the app layout differs; re-check elements and coordinates |
| iOS < 15 | Not with this Mac setup | Needs an older Xcode that macOS 26 can't run |
| Android | No | This repo is iOS-only; Android needs adb + UIAutomator/Appium or similar |

Porting notes:

- Coordinates in `xhs/flows.py` are fractions of the window size, so they adapt
  to most iPhone resolutions; still verify the search icon, back button, author
  name and bottom tabs on a new device.
- Update `XHS_UDID` / `XHS_DEVICE_NAME` in `.env`. Re-enable Developer Mode and
  trust the computer on the new device. The device is auto-registered to the
  team via `-allowProvisioningDeviceRegistration`.
- App updates can rename accessibility labels; re-dump the page source and
  adjust `xhs/parse.py` / `xhs/flows.py` if `parse_cards` returns nothing.

## Technical architecture

```
Mac                                                   iPhone
┌────────────────────────────┐                ┌─────────────────────┐
│ cli.py                      │                │                     │
│  └─ xhs/cli.py              │  Appium HTTP   │ WebDriverAgent      │
│      └─ flows.py            │───────────────▶│  (XCTest runner)    │
│          └─ driver.py ───────┼── raw HTTP ───▶│   └─ accessibility  │
│          Appium server       │                │      tree + events  │
│  └─ human.py (tap/swipe)     │◀───────────────│                     │
│  └─ parse.py (XML)           │   page source  │  Xiaohongshu app    │
│  └─ ocr.py (Vision) ◀───────┼── screenshot ──│                     │
└────────────────────────────┘                └─────────────────────┘
```

Layers:

1. **Entry**: `cli.py` / `xhs/cli.py` provide `feed`, `search`, `hot`, `author`,
   `home`, `launch`; `session.py` creates the Appium session.
2. **Driver**: `xhs/driver.py` sends WebDriver HTTP requests with the standard
   library only (Appium at `127.0.0.1:4723`); `session.py` builds the signing
   capabilities (UDID, team id, WDA bundle id) from environment variables.
3. **Device side**: Appium's xcuitest driver launches WebDriverAgent, a
   developer-signed XCTest runner installed on the iPhone that exposes the
   accessibility tree and injects touches. No jailbreak.
4. **Parsing**: `xhs/parse.py` parses the WDA XML:
   - list pages: `StaticText` (title, author, date) and numeric `Button`
     (like count) inside `Cell` / `Image` / `Other` containers;
   - detail page: `label="笔记正文"` element's `value` is the body; bottom-bar
     `点赞` / `收藏` / `评论` button `value`s are the counters;
   - profile page: `小红书号`, `IP` etc.
5. **OCR**: comment bodies are Flutter-rendered and missing from the tree.
   `xhs/ocr.py` runs macOS Vision on a screenshot (`recognitionLevel=0`,
   `zh-Hans` is only supported at the fast level), then filters by position,
   confidence and the username set from the XML.
6. **Human-like input**: `xhs/human.py` uses W3C pointer actions with random
   pauses, eased swipe curves and varied press durations; `flows.py` computes
   coordinates from elements and uses fractional window coordinates only for
   blind spots.
7. **Storage**: JSONL appended under `XHS_DATA_DIR`; session id stored in
   `~/.xhs-agent/session_id`; all personal config lives in env / `.env`.
8. **Robustness**: `source_root` retries and reports readable errors when the
   session dies or the phone locks; `try_open_note` verifies the opened note's
   body matches the card title; comment capture waits for the `共 N 条评论`
   header before OCR.

## Requirements

- Mac with full **Xcode** (Apple silicon or T2 Mac); ~25 GB free disk
  - iPhone on iOS 17+: Xcode 26 or 27 both work; iPhone on iOS 15–16: Xcode 26 is required (select it with `DEVELOPER_DIR`)
- A physical iPhone on **iOS 15+**, USB cable
- An Apple Developer team (free Personal Team works; certificates expire after 7 days)
- Appium + `appium-xcuitest-driver`
- Python 3.9+ and `pyobjc-framework-Vision` (macOS Vision OCR)

## Setup (one time)

```bash
# 1) Xcode license + first launch components
sudo xcodebuild -license accept
sudo xcodebuild -runFirstLaunch

# 2) iPhone: USB connect → 信任此电脑 → 开发者模式（设置 → 隐私与安全性 → 开发者模式，重启确认）
# 3) Appium + driver
npm install -g appium
appium driver install xcuitest
# 4) Python deps (macOS)
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# 5) Create .env from .env.example and fill in:
#    XHS_UDID, XHS_DEVICE_NAME, XHS_XCODE_ORG_ID, XHS_WDA_BUNDLE_ID
```

Find your device UDID with `xcrun devicectl list devices`.
The team id (`XHS_XCODE_ORG_ID`) is in your Apple Developer account.
Add the Apple ID to Xcode → Settings → Apple Accounts so Xcode can create
provisioning profiles.

Start Appium and create the session (phone must be unlocked):

```bash
appium --port 4723 &
set -a; source .env; set +a
python3 session.py                     # creates an Appium session, saves session id
```

If signing is a problem, build WDA manually first:

```bash
XHS_UDID=... XHS_XCODE_ORG_ID=... XHS_WDA_BUNDLE_ID=... ./scripts/build_wda.sh
```

On the first launch of WDA on the phone, tap the `WebDriverAgentRunner-Runner`
icon once, then trust the developer certificate under
Settings → General → VPN & Device Management.

## Usage

```bash
python3 cli.py search 露营 --pages 2 --notes 3 --comments
python3 cli.py feed --pages 2
python3 cli.py hot --pages 1
python3 cli.py author --pages 2        # while a note detail page is open
python3 cli.py home
```

Notes:
- `--pages` is how many screens to scroll (each scroll pauses randomly).
- `--notes` opens that many notes and reads the body; `--comments` adds OCR
  comment capture (slower, ~2-4 s per scroll).
- Every action has randomized timing; keep the phone screen on and unlocked.

## Output format (JSONL)

`search.jsonl` / `feed.jsonl` / `hot.jsonl` / `author_notes.jsonl`:

```json
{"kind":"search","title":"...","author":"...","likes":"321","date":"10-19","keyword":"露营"}
```

`notes.jsonl`:

```json
{"kind":"note","keyword":"...","list_title":"...","list_author":"...",
 "body":"...","author":"...","点赞":"321","收藏":"93","评论":"75",
 "comment_count":"75","date":"10月19日",
 "comments":[{"text":"...","y":0.373}]}
```

## Caveats

- **Phone state**: keep it unlocked, screen on and connected over USB; locking
  it or unplugging kills the WDA session and you must re-run `python3 session.py`.
- **First trust**: after WDA is installed, tap the `WebDriverAgentRunner-Runner`
  icon once, then trust the developer certificate under
  Settings → General → VPN & Device Management before creating a session.
- **Developer Mode**: required on iOS 16+ (Settings → Privacy & Security),
  reboot to confirm, otherwise xcodebuild times out waiting for the destination.
- **Xcode license**: `sudo xcodebuild -license accept` asks for the **Mac** admin
  password, not the phone's.
- **Apple ID / team**: sign in under Xcode → Settings → Apple Accounts, and
  accept the latest Program License Agreement on developer.apple.com.
- **Certificate lifetime**: free Personal Team WDA expires after 7 days; paid
  team about a year. Rebuild/reinstall before expiry.
- **Session timeout**: Appium kills idle sessions after 60 s by default;
  `session.py` sets `appium:newCommandTimeout=3600`. Re-run it if commands
  report an invalid session.
- **"Invalid trust settings"**: a development certificate has custom "Always
  Trust" settings in the user domain. Export user trust settings, delete that
  certificate entry and import back (see `docs/troubleshooting.md`).
- **Data accuracy**: comments are OCR and may include username/date noise or
  punctuation variants; card titles are truncated by the app itself (`…`); some
  Flutter pages expose no accessibility nodes and rely on coordinate taps.
- **Coordinates**: defined as window fractions and tested on 414×896 points;
  re-check on other resolutions or after app updates.
- **App updates**: changed labels can break `parse_cards`; re-dump the source
  and adjust the parser.
- **Responsible use**: for personal research or authorized collection from your
  own device and account. It does not bypass login, captchas or payments.
  Automated interaction may violate the platform's terms or trigger risk
  controls — keep request rates modest (random pauses are intentional) and do
  not scrape at a scale that harms the platform.
- **Never commit `.env`, `~/.xhs-agent/` or `~/xhs-data/`** (the session file
  and outputs are gitignored).

## License

MIT — see [LICENSE](LICENSE).
