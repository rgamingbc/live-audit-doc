# Reference — E2E Live-Test (Phase 1)

Domain-neutral. Drive the **real** environment and capture evidence at every
step. Examples use `app.example.com` / generic tables — swap in the project's.

## Golden rules

- **Never fake-type a user's password via automation.** Get auth by:
  - calling the real login API to obtain a token/session, OR
  - minting a token with the app's session secret (payload matching a real one).
  Then inject it (cookie + localStorage / whatever the app uses) and load the
  authed page directly.
- **Real host, not a localhost mock**, when verifying production behaviour.
- **One assertion per step.** Screenshot every step.
- **State-changing steps: verify the datastore side-effect**, not just the HTTP
  response. `200 + toast` ≠ proof; the record must have changed.
- CDNs/WAFs may block scripting user-agents — use a real browser UA, or run the
  request from the browser context (Playwright).
- Send the `Origin` header on API calls, or CORS can **falsely pass** (a curl
  with no Origin may look fine while a real browser is blocked).

## Token injection (auth kept in cookie + localStorage)

```python
# 1) get a real token from the login API (browser UA + Origin)
import json, ssl, urllib.request
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
BASE = "https://app.example.com"
req = urllib.request.Request(f"{BASE}/api/login",
    data=json.dumps({"username": "someuser", "password": "REDACTED"}).encode(),
    headers={"Content-Type": "application/json", "Origin": BASE, "User-Agent": UA},
    method="POST")
resp  = json.loads(urllib.request.urlopen(req, context=ssl.create_default_context()).read())
token = resp.get("token") or (resp.get("data") or {}).get("token")
data  = resp.get("data") or {}

# 2) inject into Playwright + load the authed page
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(user_agent=UA, viewport={"width": 1440, "height": 1000})
    ctx.add_cookies([{"name": "app_token", "value": token,
                      "domain": "app.example.com", "path": "/"}])
    pg = ctx.new_page()
    pg.add_init_script(f"""
      localStorage.setItem('app_token', {json.dumps(token)});
      localStorage.setItem('app_data',  {json.dumps(json.dumps(data))});
      localStorage.setItem('lang', 'en');
    """)
    pg.goto(f"{BASE}/app", wait_until="load", timeout=45000)
    pg.wait_for_timeout(6000)  # let the SPA hydrate; DON'T use networkidle if a
                               # chat widget / websocket keeps the page busy forever
```

Minting a token (no password, no login round-trip) — run inside the backend so
it can read the session secret; delimit the output so import logs don't pollute
it:

```js
// mint.mjs  (run with the app's node, from the backend dir)
import jwt from '/abs/path/node_modules/jsonwebtoken/index.js';
const t = jwt.sign({ id: 123, username: 'someuser', role: 'user' },
                   process.env.JWT_SECRET, { expiresIn: '1h' });
console.log('JWT:' + t + ':END');   // regex the delimiter out of stdout
```

## Per-step capture + console/network errors

```python
console_errors, failed = [], []
pg.on("console", lambda m: m.type == "error" and console_errors.append(m.text))
pg.on("requestfailed", lambda r: failed.append(r.url))
pg.on("response", lambda r: (r.status >= 400 and "/api/" in r.url)
      and failed.append(f"{r.status} {r.url}"))

def step(name):
    pg.wait_for_timeout(600)
    pg.screenshot(path=f"/tmp/e2e/{name}.png", full_page=False)
    print(f"[{name}] console_err={len(console_errors)} last_failed={failed[-3:]}")
```

## Assert "no leaked raw code" on a rendered page

```python
import re
body = pg.inner_text("body")
raw_keys = sorted(set(re.findall(r'\b[a-z][a-z0-9]+(?:\.[a-z][a-zA-Z0-9]+){2,}\b', body)))
uninterp = sorted(set(re.findall(r'\{\{?\s*[a-zA-Z_]+\s*\}?\}', body)))  # {var} / {{var}}
print("raw-key candidates:", raw_keys)
print("un-interpolated:", uninterp)
```

## Assert a form field is NOT required (Antd example)

```python
# Antd renders required labels with class ant-form-item-required
required = pg.eval_on_selector_all(".ant-form-item-required",
    "els => els.map(e => (e.textContent||'').trim())")
assert not any("Phone" in t for t in required), "Phone should be optional"
```

## Verify the DATASTORE side-effect (the anti-"fake-success" check)

After an action that should change data, query the store directly and diff:

```
# before
SELECT status FROM orders WHERE id = 42;         -- e.g. 'pending'
# ...perform the action via the real UI/API...
# after
SELECT status FROM orders WHERE id = 42;         -- must be 'confirmed'
# and any expected ledger/audit row must exist
SELECT * FROM audit_log WHERE ref = '<client_ref>';
```

If the UI said "success" but the record did not change → **fake success bug**.
Common cause: the handler wrote to a field the ORM silently drops (wrong name),
or returned an optimistic response before/without the write.

## Cleanup (zero residue)

Every row/token you created must be removed, and you must PROVE it:

```
BEGIN;
DELETE FROM users WHERE username IN ('ztest1','ztest2') AND created_by = 'e2e';
COMMIT;
SELECT id FROM users WHERE username IN ('ztest1','ztest2');   -- expect 0 rows
```

For values you nudged, restore the exact original and re-query to confirm. Keep
any backup until the user confirms the change is stable.
