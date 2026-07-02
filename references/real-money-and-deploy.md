# Reference — REAL-MONEY Safety & Deploy (always on)

Any change to a live **money / auth / balance / wallet / credit / data** path is
irreversible-ish. Follow this every time.

## Before the change

1. **Backup the exact target, timestamped.** File: `cp x x.bak-$(date +%s)`.
   Data: `\copy (...) TO 'bk_*.csv'` for every table you will touch (backup ALL
   tables the operation touches — if you miss one you can't roll back that part).
2. **Write down the rollback command** before you run the forward one.
3. **Wrap data mutations in a transaction** (`BEGIN; ...; COMMIT;`) with
   `ON_ERROR_STOP=1` so a mid-way failure rolls back cleanly (zero residue).

## Making the change

- **Surgical patch, not whole-file overwrite.** Production files often diverge
  from your local HEAD (prior hot-patches). Generate a `git diff` of only your
  change and apply with `patch --fuzz=5` (tolerates line-offset; CJK/UTF-8 stays
  correct). Overwriting the whole file reverts other people's hot-patches and
  has caused outages.
- **Syntax-check before restart.** `node --check file.js` (run it where the
  module context exists — a bare `/tmp` dir may lack `package.json type:module`
  and give a false failure).
- **Restart, then health-check.** Poll the health endpoint until 200 (a restart
  has a few-second window where the port isn't bound yet → transient 000/502).

## After the change (verify + clean)

- **Verify with real data + real numbers**, through the real UI/API path.
- **Restore to zero residue**: delete test rows, revert nudged balances to the
  exact original, then **re-query to PROVE 0 residue**.
- **Zero regression**: the unrelated flows that worked before must still work
  (spot-check a few).
- Keep the backup until the user confirms stability.

## "Answer first, don't modify" mode

When the user asks to *diagnose* ("為何… / 點解 / 比我知答案先，唔做任何修改"),
do **read-only** investigation and report the root cause + a proposed fix.
**Do not change anything** until they say to proceed. Confirm scope of words
like "清/reset/清曬" (only-the-bad vs everything) before any destructive op.

---

## Our environment cheatsheet (Wild91 — adapt per project)

**EC2 access (60-second key):**
```bash
KEY=/tmp/ec2_key
ssh-keygen -t rsa -b 2048 -N "" -q -f $KEY <<<y
~/Library/Python/3.9/bin/aws ec2-instance-connect send-ssh-public-key \
  --region ap-southeast-5 --instance-id i-XXXX --instance-os-user ubuntu \
  --ssh-public-key file://$KEY.pub
# INLINE the ssh options — a "$SSHOPT" variable word-splits and fails:
ssh -i /tmp/ec2_key -o StrictHostKeyChecking=no -o ConnectTimeout=25 \
    -o UserKnownHostsFile=/dev/null ubuntu@HOST '...'
```

**Gotchas that have bitten us:**
- SSH inline `$` expands to a PID / var → **breaks SQL** (`$$`, `$X$`). Put SQL
  in a file and run `psql -f file.sql` (scp'd file content is NOT shell-expanded).
- Bcrypt hashes / dollar-quoted SQL contain `$` → same problem → use `-f` files.
- `root` has no `node` in PATH → run pm2 as:
  `sudo -H bash -c 'PATH=/home/ubuntu/.nvm/versions/node/vXX/bin:$PATH PM2_HOME=/root/.pm2 pm2 restart <app> --update-env'`.
- Get the DB password from the app's `.env`, don't hardcode:
  `PGPASS=$(sudo grep '^POSTGRES_PASSWORD=' /path/.env | cut -d= -f2-)`.
- Deploy patch flow: scp the `.patch` → `sudo patch --dry-run --fuzz=5 f < p`
  → apply → `node --check` → verify grep → pm2 restart → health poll.

**Frontend (SPA) deploy:**
- Clear stale build cache before building (e.g. `rm -rf src/.umi
  src/.umi-production node_modules/.cache`) — a stale cache can produce a "fake
  build" where the bundle hash doesn't change.
- Deploy by clean-replace but **preserve served-content dirs** you didn't build
  (e.g. keep `/help/`): `find $DIR -mindepth 1 -maxdepth 1 ! -name help -exec
  rm -rf {} +` then extract the new dist.
- Confirm the new bundle hash is actually live (`grep umi.<hash>.js index.html`).

**Verify a public endpoint honestly:**
- Always send `Origin` on API curls; a no-Origin curl can falsely pass CORS.
- CF/WAF blocks python-urllib → use a browser UA or the browser context.
