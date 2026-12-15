# Architecture

```
Mac                                                   iPhone
┌────────────────────────────┐                ┌─────────────────────┐
│ cli.py                     │                │                     │
│  └─ flows.py               │  Appium HTTP   │ WebDriverAgent      │
│      └─ driver.py ─────────┼───────────────▶│  (XCTest runner)    │
│          Appium server     │  WDA HTTP :8100│   └─ accessibility  │
│  └─ human.py (touch/swipe) │◀───────────────│      tree + events  │
│  └─ parse.py (XML)         │   page source  │                     │
│  └─ ocr.py (Vision)  ◀─────┼── screenshot ──│  小红书 App         │
└────────────────────────────┘                └─────────────────────┘
```

1. **Appium** drives **WebDriverAgent** over HTTP; WDA runs as a signed XCTest
   runner on the iPhone and exposes the accessibility tree + input synthesis.
2. For the Xiaohongshu app, most fields are in the accessibility tree:
   card title/author/like-count/date on list pages, and the note body plus
   like/collect/comment counts on detail pages (`label="笔记正文"` -> `value`).
3. Comment bodies are **not** in the accessibility tree (Flutter-rendered), so
   `read_comments` screenshots the screen and runs macOS **Vision** OCR
   (`recognitionLevel=0`; Chinese only works at the fast level), filtering
   usernames from the XML and obvious metadata lines.
4. Input is human-like: randomized pauses, eased swipes, varied press durations.
   Element lookups are used where possible; a few blind spots (e.g. the
   "未成年人模式" dialog, which is not in the tree) use fractional coordinates
   relative to the window size.
