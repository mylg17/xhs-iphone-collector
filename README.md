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

## Requirements

- Mac with full **Xcode** (Apple silicon or T2 Mac); ~25 GB free disk
- A physical iPhone on **iOS 15+** (tested on iPhone XR / iOS 18.7.9), USB cable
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
The team id (`XHS_XCODE_ORG_ID`) is in your Apple Developer account
(member select on developer.apple.com). Add the Apple ID to
Xcode → Settings → Apple Accounts so Xcode can create provisioning profiles.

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

## How it works

- **Accessibility tree** (via WDA page source) gives cards, note body
  (`label="笔记正文"` → `value`) and counters.
- **Comment bodies are Flutter-rendered and absent from the tree**, so they are
  captured by screenshot + macOS **Vision OCR** with `recognitionLevel=0`
  (`zh-Hans` is only supported at the fast level), then filtered.
- **Coordinates are fractions of the window size**, used only for a few blind
  spots (popups, search icon, back button); everything else uses elements.

More: [architecture](docs/architecture.md) · [compatibility](docs/compatibility.md) ·
[troubleshooting](docs/troubleshooting.md) · [case study](docs/case-study.md)

## Known limitations

- Comments are OCR; occasional username/date noise or punctuation variants.
- Card titles are truncated in the list by the app itself (`…`).
- Coordinates are defined as screen fractions and tested on 414×896 points;
  verify on other resolutions.
- The phone must stay unlocked; locking it kills the WDA session.
- App updates may rename labels; re-dump the source and adjust the parser.

## Notes on responsible use

This project is for personal research / authorized data collection from your
own device and account. It does not bypass login, captchas or payments.
Automated interaction may violate Xiaohongshu's terms of service or trigger
risk controls — use it at your own risk and keep request rates modest
(the built-in random pauses are intentional). Do not use it to spam or to
scrape at scale that harms the platform.

## License

MIT — see [LICENSE](LICENSE).
