#!/usr/bin/env python3
"""
e2e_probe.py — reusable Phase-1 live E2E skeleton for the `live-audit-doc` skill.

Copy + adapt per feature. It:
  - obtains a token from the real login API (browser UA + Origin header),
  - injects it as cookie + localStorage,
  - loads the authed page,
  - captures console errors + failed /api requests,
  - screenshots each step,
  - scans the rendered page for leaked raw i18n keys / un-interpolated vars.

Datastore side-effect verification (the anti-"fake-success" check) is done
separately with a DB query before/after — see references/e2e-live-test.md.

Requires: playwright (python).  If missing:  pip install playwright && playwright install chromium
Run:       python3 e2e_probe.py
"""
import json, re, ssl, sys, urllib.request

# ---- EDIT THESE ----
BASE       = "https://app.example.com"
LOGIN_PATH = "/api/login"
PORTAL_PATH= "/portal"
CREDS      = {"username": "someuser", "password": "REDACTED"}
TOKEN_COOKIE = "app_token"           # cookie name the app reads
TOKEN_LS_KEYS = ["app_token"]        # localStorage keys to set = token
EXTRA_LS   = {"lang": "zh-TW"}       # any other localStorage the SPA needs
COOKIE_DOMAIN = "app.example.com"
SHOT_DIR   = "/tmp/e2e"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36")
# --------------------

import os; os.makedirs(SHOT_DIR, exist_ok=True)

def api_login():
    req = urllib.request.Request(
        f"{BASE}{LOGIN_PATH}", data=json.dumps(CREDS).encode(),
        headers={"Content-Type": "application/json", "Origin": BASE, "User-Agent": UA},
        method="POST")
    r = json.loads(urllib.request.urlopen(req, context=ssl.create_default_context()).read())
    token = r.get("token") or (r.get("data") or {}).get("token") or ""
    data  = r.get("data") or {}
    print(f"login status={r.get('status')} token_len={len(token)}")
    if not token:
        print("!! no token — check creds / response shape:", json.dumps(r)[:300]); sys.exit(1)
    return token, data

def main():
    from playwright.sync_api import sync_playwright
    token, data = api_login()
    console_errors, failed = [], []
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        ctx = b.new_context(user_agent=UA, viewport={"width": 1440, "height": 1000})
        ctx.add_cookies([{"name": TOKEN_COOKIE, "value": token,
                          "domain": COOKIE_DOMAIN, "path": "/"}])
        pg = ctx.new_page()
        pg.on("console", lambda m: m.type == "error" and console_errors.append(m.text))
        pg.on("requestfailed", lambda r: failed.append(r.url))
        pg.on("response", lambda r: (r.status >= 400 and "/api/" in r.url)
              and failed.append(f"{r.status} {r.url}"))
        ls = {k: token for k in TOKEN_LS_KEYS}
        ls.update(EXTRA_LS); ls["__app_data"] = json.dumps(data)
        setters = "\n".join(f"localStorage.setItem({json.dumps(k)}, {json.dumps(v)});"
                            for k, v in ls.items())
        pg.add_init_script(setters)
        pg.goto(f"{BASE}{PORTAL_PATH}", wait_until="load", timeout=45000)
        pg.wait_for_timeout(6000)   # SPA hydrate; avoid networkidle if a widget/ws never idles

        def step(name, action=None):
            if action:
                action(pg)
            pg.wait_for_timeout(800)
            pg.screenshot(path=f"{SHOT_DIR}/{name}.png", full_page=False)
            print(f"[STEP {name}] console_err={len(console_errors)} last_failed={failed[-2:]}")

        # ---- define your steps here ----
        step("01_landing")
        # step("02_open_modal", lambda pg: pg.get_by_text("新增下線", exact=True).first.click())
        # step("03_fill_form",  lambda pg: pg.locator("#username").fill("ztest1"))
        # --------------------------------

        # leaked-raw-code scan on final rendered page
        body = pg.inner_text("body")
        raw_keys = sorted(set(re.findall(r'\b[a-z][a-z0-9]+(?:\.[a-z][a-zA-Z0-9]+){2,}\b', body)))
        uninterp = sorted(set(re.findall(r'\{\{?\s*[a-zA-Z_]+\s*\}?\}', body)))
        print("RAW-KEY candidates:", raw_keys[:20])
        print("UN-INTERPOLATED   :", uninterp[:20])
        print("CONSOLE ERRORS    :", console_errors[:10])
        print("FAILED /api       :", failed[:10])
        print(f"SCREENSHOTS -> {SHOT_DIR}/")
        b.close()

if __name__ == "__main__":
    main()
