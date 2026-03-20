# Cookie & Session Management

Guide for managing browser sessions and cookies in browser-pilot.

## Cookie JSON Format

Cookies are stored as a JSON array. Each cookie object:

```json
[
  {
    "name": "session_id",
    "value": "abc123",
    "domain": ".example.com",
    "path": "/",
    "expires": 1735689600,
    "httpOnly": true,
    "secure": true,
    "sameSite": "Lax"
  }
]
```

### Required Fields

| Field | Type | Description |
|-------|------|-------------|
| `name` | string | Cookie name |
| `value` | string | Cookie value |
| `domain` | string | Domain (prefix with `.` for subdomains) |
| `path` | string | URL path scope |

### Optional Fields

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `expires` | number | session | Unix timestamp for expiry (-1 = session) |
| `httpOnly` | boolean | false | Not accessible via JavaScript |
| `secure` | boolean | false | Only sent over HTTPS |
| `sameSite` | string | "None" | "Strict", "Lax", or "None" |

## Workflow: Login Once, Reuse Session

### Step 1: Login and export cookies

```json
{
  "actions": [
    {"type": "goto", "url": "https://example.com/login"},
    {"type": "type", "selector": "input[name='email']", "text": "user@example.com"},
    {"type": "type", "selector": "input[name='password']", "text": "mypassword"},
    {"type": "click", "selector": "button[type='submit']"},
    {"type": "wait", "selector": ".dashboard", "state": "visible"},
    {"type": "cookies_export", "path": "~/.local/share/browser-pilot/sessions/example.json"}
  ]
}
```

### Step 2: Reuse cookies in later runs

```bash
python3 scripts/browser.py \
  --cookies ~/.local/share/browser-pilot/sessions/example.json \
  --actions '{"actions": [{"type": "goto", "url": "https://example.com/dashboard"}]}'
```

Or import within the action spec:

```json
{
  "actions": [
    {"type": "cookies_import", "path": "~/.local/share/browser-pilot/sessions/example.json"},
    {"type": "goto", "url": "https://example.com/dashboard"},
    {"type": "extract", "target": "text", "selector": ".welcome-message"}
  ]
}
```

## Storage Location

Default session storage: `~/.local/share/browser-pilot/sessions/`

Organize by domain:
```
sessions/
  example.com.json
  staging.example.com.json
  github.com.json
```

## Security Notes

- Cookie files contain authentication tokens — treat them as secrets
- Never commit cookie files to version control
- Set restrictive file permissions: `chmod 600 sessions/*.json`
- Delete expired sessions regularly
- Do not share cookie files between users

## Common Pitfalls

### Expired cookies
Cookies have expiry times. If a session restore fails (redirects to login), the cookies may have expired. Re-run the login flow to get fresh cookies.

### Domain mismatch
Cookies are scoped to domains. A cookie for `example.com` won't be sent to `api.example.com` unless the domain is set to `.example.com` (with leading dot).

### SameSite restrictions
Modern browsers enforce SameSite policies. If cookies aren't being sent in cross-origin requests, check the SameSite attribute.

### Secure flag on HTTP
Cookies with `secure: true` are only sent over HTTPS. If testing against an HTTP development server, you may need to modify exported cookies.
