# Reference — E2E Live-Test (Phase 1)

Drive the **real** environment and capture evidence at every step.

## Golden rules

- **Never fake-type a user's password via automation.** Get auth by:
  - calling the real login API to obtain a token, OR
  - minting a token with the app's JWT secret (payload matching a real token).
  Then inject it (cookie + localStorage) and load the authed page directly.
- **Real host, not localhost mock**, when verifying production behaviour.
- **One assertion per step.** Screenshot every step.
- **Money/data steps: verify the datastore side-effect**, not just the HTTP
  response. `200 + toast` ≠ proof. The row must have changed.
- CDN / WAF (e.g. Cloudflare) may block `python-urllib` — use a real browser
  User-Agent, or run the request from the browser context (Playwright).
- Send `Origin` header on API calls, or CORS may **falsely pass** (a curl with
  no Origin can look like success while a real browser is blocked).

## Token injection (frontends that keep auth in cookie + localStorage)

```python
# 1) get a real token from the login API (browser UA + Origin)
import json, urllib.request, ssl
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"
BASE = "https://app.example.com"
req = urllib.request.Request(f"{BASE}/api/login",
    data=json.dumps({"username": "someuser", "password": "REDACTED"}).encode(),
    headers={"Content-Type": "application/json", "Origin": BASE, "User-Agent": UA},
    method="POST")
resp = json.loads(urllib.request.urlopen(req, context=ssl.create_default_context()).read())
token = resp.get("token") or (resp.get("data") or {}).get("token")
data  = resp.get("data") or {}

# 2) inject into Playwright + load authed page
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(user_agent=UA, viewport={"width": 1440, "height": 1000})
    ctx.add_cookies([
        {"name": "app_token", "value": token, "domain": "app.example.com", "path": "/"},
    ])
    pg = ctx.new_page()
    pg.add_init_script(f"""
      localStorage.setItem('app_token', {json.dumps(token)});
      localStorage.setItem('app_data',  {json.dumps(json.dumps(data))});
      localStorage.setItem('lang', 'zh-TW');
    """)
    pg.goto(f"{BASE}/portal", wait_until="load", timeout=45000)
    pg.wait_for_timeout(6000)  # let the SPA hydrate; do NOT use networkidle if a
                               # chat widget / websocket keeps the page busy forever
```

Minting a token (no password, no login round-trip) — run inside the backend
so it can import the JWT secret; keep the output delimited so import logs don't
pollute it:

```js
// mint.mjs  (run with the app's node, from the backend dir)
import jwt from '/abs/path/node_modules/jsonwebtoken/index.js';
const t = jwt.sign(
  { id: 123, username: 'someuser', role: 'affiliate', is_affiliate: true },
  process.env.JWT_SECRET, { expiresIn: '1h' });
console.log('JWT:' + t + ':END');   // regex the delimiter out of stdout
```

## Per-step capture + console/network errors

```python
console_errors, failed_reqs = [], []
pg.on("console", lambda m: m.type == "error" and console_errors.append(m.text))
pg.on("requestfailed", lambda r: failed_reqs.append(r.url))
pg.on("response", lambda r: r.status >= 400 and r.url.find("/api/") >= 0
      and failed_reqs.append(f"{r.status} {r.url}"))

def step(name):
    pg.wait_for_timeout(600)
    pg.screenshot(path=f"/tmp/e2e/{name}.png", full_page=False)
    print(f"[{name}] console_err={len(console_errors)} failed={failed_reqs[-3:]}")
```

## Assert "no leaked raw code" on a rendered page

```python
# raw i18n keys look like  module.section.key  rendered as visible text
body = pg.inner_text("body")
import re
raw_keys = re.findall(r'\b[a-z][a-z0-9]+(?:\.[a-z][a-zA-Z0-9]+){2,}\b', body)
uninterp = re.findall(r'\{\{?\s*[a-zA-Z_]+\s*\}?\}', body)   # {var} / {{var}}
print("raw-key candidates:", set(raw_keys))
print("un-interpolated:", set(uninterp))
```

## Assert a form field is NOT required (Antd example)

```python
# Antd renders required labels with class ant-form-item-required
required = pg.eval_on_selector_all(".ant-form-item-required",
    "els => els.map(e => (e.textContent||'').trim())")
assert not any("電話" in t for t in required), "phone should be optional"
```

## Verify the DATASTORE side-effect (the anti-"fake-success" check)

After an action that should change data, query the store directly and diff:

```
# before
SELECT balance FROM members WHERE id = 345;      -- e.g. 350102.00
# ...perform the deduction of 1.00 via the real UI/API...
# after
SELECT balance FROM members WHERE id = 345;      -- must be 350101.00
# and the ledger row must exist
SELECT * FROM member_funds WHERE reference = '<client_ref>';
```

If the UI said "success" but the number did not move → **fake success bug**.
Common cause: the handler wrote to a column the ORM silently drops (wrong name),
or returned an optimistic response before/without the write.

## Cleanup (zero residue)

Every row/token you created for the test must be removed, and you must PROVE it:

```
BEGIN;
DELETE FROM members WHERE username IN ('ztest1','ztest2') AND balance = 0;
COMMIT;
SELECT id FROM members WHERE username IN ('ztest1','ztest2');   -- expect 0 rows
```

For balances you nudged, restore the exact original value and re-query to
confirm. Keep any backup file until the user confirms the change is stable.
