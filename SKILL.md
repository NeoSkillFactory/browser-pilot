---
name: browser-pilot
description: "Automates Chrome browser via Playwright for web navigation, form filling, screenshots, and data extraction. Use when: automate browser task, fill web form, scrape website data, take webpage screenshot, extract page content."
version: 1.0.0
metadata: {"openclaw": {"emoji": "🌐", "requires": {"bins": ["python3", "node"]}}}
---

# browser-pilot

Drives a headless Chromium browser via Playwright. The agent builds a JSON action spec describing what to do (navigate, click, type, screenshot, extract) and pipes it to `scripts/browser.py`. Results come back as JSON on stdout.

## Usage

```bash
# First-time setup
bash scripts/install.sh

# Run actions via CLI argument
python3 scripts/browser.py --actions '{"actions": [{"type": "goto", "url": "https://example.com"}]}'

# Run actions via stdin
echo '{"actions": [{"type": "goto", "url": "https://example.com"}]}' | python3 scripts/browser.py

# With saved cookies
python3 scripts/browser.py --cookies ~/.local/share/browser-pilot/sessions/example.json \
  --actions '{"actions": [{"type": "goto", "url": "https://example.com/dashboard"}]}'
```

## Examples

### Navigate to a URL

```json
{"actions": [{"type": "goto", "url": "https://example.com"}]}
```

Returns: `{"ok": true, "results": [{"status": "ok", "status_code": 200, "title": "Example Domain", "url": "https://example.com/"}]}`

### Fill and submit a form

```json
{
  "actions": [
    {"type": "goto", "url": "https://example.com/contact"},
    {"type": "type", "selector": "input[name='name']", "text": "John Doe"},
    {"type": "type", "selector": "input[name='email']", "text": "john@example.com"},
    {"type": "select", "selector": "select[name='subject']", "value": "support"},
    {"type": "check", "selector": "input[name='agree']", "checked": true},
    {"type": "click", "selector": "button[type='submit']"}
  ]
}
```

### Take a screenshot

```json
{
  "actions": [
    {"type": "goto", "url": "https://example.com"},
    {"type": "screenshot", "path": "/tmp/example.png", "full_page": true}
  ]
}
```

### Extract data

```json
{
  "actions": [
    {"type": "goto", "url": "https://example.com"},
    {"type": "extract", "target": "text", "selector": "h1"}
  ]
}
```

### Multi-step workflow (login + extract + save session)

```json
{
  "actions": [
    {"type": "goto", "url": "https://example.com/login"},
    {"type": "type", "selector": "input[name='email']", "text": "user@example.com"},
    {"type": "type", "selector": "input[name='password']", "text": "secret"},
    {"type": "click", "selector": "button[type='submit']"},
    {"type": "wait", "selector": ".dashboard", "state": "visible"},
    {"type": "screenshot", "path": "/tmp/dashboard.png", "full_page": true},
    {"type": "extract", "target": "text", "selector": ".build-status"}
  ],
  "save_cookies": "~/.local/share/browser-pilot/sessions/example.json"
}
```

## When to Use / When NOT to Use

| Use when | Do NOT use when |
|----------|-----------------|
| Automating browser-based workflows | Simple HTTP requests (use curl/requests instead) |
| Filling web forms programmatically | API endpoints are available (use direct API calls) |
| Taking screenshots of web pages | Static file downloads (use wget/curl) |
| Scraping JavaScript-rendered content | HTML is server-rendered (use a simple HTML parser) |
| Managing login sessions with cookies | No browser interaction needed |
| Running multi-step browser sequences | Single-page content fetch without JS |

## Action Types

| Action | Required Fields | Description |
|--------|----------------|-------------|
| `goto` | `url` | Navigate to URL. Optional: `wait_until` (`load`/`domcontentloaded`/`networkidle`) |
| `click` | `selector` | Click an element |
| `type` | `selector`, `text` | Type text into input. Optional: `clear` (bool) |
| `select` | `selector`, `value` | Select dropdown option by value or label |
| `check` | `selector`, `checked` | Set checkbox/radio state |
| `upload` | `selector`, `files` | Upload files to a file input |
| `scroll` | `direction` | Scroll `down`/`up`/`left`/`right`. Optional: `amount` (px), `selector` |
| `wait` | `selector` | Wait for element. Optional: `state` (`visible`/`hidden`/`attached`/`detached`) |
| `screenshot` | `path` | Capture screenshot. Optional: `selector`, `full_page` |
| `pdf` | `path` | Save page as PDF |
| `extract` | `target` | Extract: `table`, `links`, `text`, `structured`, `meta`. Optional: `selector`, `spec` |
| `evaluate` | `expression` | Run JavaScript in page context |
| `cookies_export` | `path` | Save cookies to JSON file |
| `cookies_import` | `path` | Load cookies from JSON file |

All actions accept optional `timeout` (ms, default 30000) and `continue_on_error` (bool, default false).

## Edge Cases and Limitations

- **PDF export** requires a Chromium build that supports PDF generation (headless mode only)
- **JavaScript-heavy SPAs** may need `wait` actions between navigation steps to ensure content has rendered
- **`evaluate` runs arbitrary JS** — only use with trusted input; do not expose to untrusted action specs
- **Cookie files contain auth tokens** — treat as secrets, never commit to version control
- **Element selectors** must match exactly one element for `click`/`type`; use more specific selectors if multiple elements match
- **Timeouts** default to 30 seconds; reduce for faster failure detection on missing elements

## When to Load References

- Load `references/selectors.md` when constructing selectors for complex or unfamiliar pages
- Load `references/cookies.md` when handling login, session persistence, or cookie management
