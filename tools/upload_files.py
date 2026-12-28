"""Send a folder of finished files to the storage (Cloudflare R2, bucket trailcheat-files). Only what is new or changed goes.

    npx wrangler login                                      once: the owner approves it in the browser
    python3 tools/upload_files.py workshop/storage-files --dry-run
    python3 tools/upload_files.py workshop/storage-files    can be stopped and started again at any time
    npx wrangler logout                                     afterwards

Why this way (Cloudflare's documentation, read 26 Dec 2026): wrangler is the only official tool that signs in with a browser click and
hands its login to a script ("wrangler auth token"), and it uploads through this same address of the Cloudflare API. rclone and the
S3 way are faster but need a secret key that somebody has to make, copy and keep. The price is speed: the API takes 1,200 requests
in five minutes, so about 230 files a minute.

- The login stays in memory: it is never printed, written down or put into a command.
- Nothing is ever deleted. Only files under a version folder (<kind>/<name>/<12 letters>/) are taken, because they are kept for a year.
- JSON is stored compressed (gzip, which every browser reads). Pictures and trees.bin are not: they would not get smaller.
- Afterwards the list of the bucket is fetched again and the size and MD5 of every file compared.
"""
import argparse
import concurrent.futures
import gzip
import hashlib
import json
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

API, BUCKET = "https://api.cloudflare.com/client/v4", "trailcheat-files"
TYPES = {".json": "application/json", ".geojson": "application/geo+json", ".webp": "image/webp", ".bin": "application/octet-stream"}
FOREVER = "public, max-age=31536000, immutable"
NAME = re.compile(r"[a-z]+/[a-z0-9-]+/[0-9a-f]{12}/[A-Za-z0-9_./-]+")
GAP, AT_ONCE, TRIES = 300 / 1150, 8, 5
PATIENCE = 60                               # seconds without an answer: ask again (a poor connection can lose one for good)
LOGIN_LASTS = 20 * 60                       # seconds: wrangler renews its login by itself, so ask it again now and then


class Cloud:
    def __init__(self):
        self.lock, self.next, self.asked, self.key = threading.Lock(), 0, 0, None
        self.home = None

    def login(self, again=False):
        with self.lock:
            if again or not self.key or time.time() - self.asked > LOGIN_LASTS:
                key = self.renew()
                if not key and (again or not self.key):
                    raise SystemExit("no login after several tries: a poor connection looks the same as no login. "
                                     "Run this again; if the line is good, run `npx wrangler login` first")
                self.key, self.asked = key or self.key, time.time()      # no answer: the present login may still be good, a 401 asks again
            return self.key

    def renew(self):
        """The login from wrangler, or None. The copy of wrangler on this disk is used, without asking npm for a newer one each time.
        A login lasts an hour and is renewed over the network: when that fails wrangler says "Not logged in", so ask it again."""
        for n in range(1, TRIES + 1):
            try:
                r = subprocess.run(["npx", "--yes", "--prefer-offline", "wrangler@4", "auth", "token", "--json"], capture_output=True, text=True, timeout=2 * PATIENCE)
                return json.loads(r.stdout[r.stdout.index("{"):])["token"]
            except (ValueError, KeyError, subprocess.TimeoutExpired):      # never show what came back
                print(f"  no login from wrangler, try {n} of {TRIES}", flush=True)
                time.sleep(2 ** n)
        return None

    def turn(self):
        """One request at a time gets its turn, so that the limit is never reached."""
        with self.lock:
            wait = max(0, self.next - time.time())
            self.next = max(self.next, time.time()) + GAP
        time.sleep(wait)

    def ask(self, method, path, body=None, headers=None):
        for n in range(1, TRIES + 1):
            key = self.login()
            self.turn()
            r = urllib.request.Request(API + path, data=body, method=method, headers={**(headers or {}), "Authorization": "Bearer " + key})
            try:
                with urllib.request.urlopen(r, timeout=PATIENCE) as a:
                    return json.loads(a.read())
            except urllib.error.HTTPError as e:
                says = e.read().decode(errors="replace")[:300]
                if e.code == 401 and n == 1:
                    self.login(again=True)
                elif e.code == 429:
                    print("Cloudflare asks for a break: waiting five minutes", flush=True)
                    time.sleep(301)
                elif e.code < 500 or n == TRIES:
                    raise SystemExit(f"Cloudflare said {e.code} to {method} {path.split('?')[0].split('/r2/')[-1]}: {says}") from None
                else:
                    time.sleep(2 ** n)
            except OSError as e:
                if n == TRIES:
                    raise SystemExit(f"no connection: {e}") from None
                print(f"  no answer ({e}), try {n + 1} of {TRIES}: {method} {path.split('?')[0].split('/r2/')[-1]}", flush=True)
                time.sleep(2 ** n)
        raise SystemExit("gave up")

    def bucket(self):
        if not self.home:
            account = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
            if not account:
                all_ = self.ask("GET", "/accounts")["result"]
                if len(all_) != 1:
                    raise SystemExit("more than one Cloudflare account: set CLOUDFLARE_ACCOUNT_ID to the right one")
                account = all_[0]["id"]
            self.home = f"/accounts/{account}/r2/buckets/{BUCKET}/objects"
        return self.home

    def there(self, starts):
        """Every file already in the bucket under these beginnings."""
        out = {}
        for start in starts:
            more = {"per_page": 1000, "prefix": start}
            while more:
                d = self.ask("GET", self.bucket() + "?" + urllib.parse.urlencode(more))
                out.update({o["key"]: o for o in d["result"]})
                info = d.get("result_info") or {}
                more = info.get("is_truncated") and {"per_page": 1000, "prefix": start, "cursor": info["cursor"]}
        return out


def ready(folder, name):
    """The bytes to send and how to label them."""
    with open(os.path.join(folder, name), "rb") as f:
        body = f.read()
    head = {"Content-Type": TYPES[os.path.splitext(name)[1]], "Cache-Control": FOREVER}
    if name.endswith("json"):
        body = gzip.compress(body, 9, mtime=0)
        head["Content-Encoding"] = "gzip"
    return body, head


def same(o, body, head):
    if not o or int(o["size"]) != len(body) or o["etag"].strip('"') != hashlib.md5(body).hexdigest():
        return False
    m = o.get("http_metadata") or {}
    return all(m.get(k, v) == v for k, v in (("contentType", head["Content-Type"]), ("cacheControl", FOREVER), ("contentEncoding", head.get("Content-Encoding"))))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--dry-run", action="store_true", help="say what would be sent, send nothing")
    ap.add_argument("--offline", action="store_true", help="with --dry-run: do not even look in the bucket")
    a = ap.parse_args()
    if a.offline and not a.dry_run:
        ap.error("--offline is for --dry-run")
    names = sorted(os.path.relpath(os.path.join(d, n), a.folder).replace(os.sep, "/")
                   for d, _, ns in os.walk(a.folder) for n in ns if n != ".DS_Store")
    for n in names:
        if not NAME.fullmatch(n) or ".." in n or os.path.splitext(n)[1] not in TYPES or os.path.islink(os.path.join(a.folder, n)):
            raise SystemExit(f"{n}: not a file for the storage (see the top of this tool)")
    if not names:
        raise SystemExit("nothing in that folder")
    cloud = Cloud()
    starts = sorted({"/".join(n.split("/")[:3]) + "/" for n in names})
    there = {} if a.offline else cloud.there(starts)
    todo, size, whole = [], 0, 0
    for n in names:
        body, head = ready(a.folder, n)
        whole += len(body)
        if not same(there.get(n), body, head):
            todo.append(n)
            size += len(body)
    print(f"{len(names)} files, {whole / 1e6:.1f} MB as stored; to send: {len(todo)} files, {size / 1e6:.1f} MB, "
          f"about {len(todo) * GAP / 60:.0f} minutes at the fastest", flush=True)
    if a.dry_run:
        for n in todo[:10]:
            print("  " + n)
        print(f"  and {len(todo) - 10} more" if len(todo) > 10 else "", "nothing was sent", sep="\n")
        return

    def send(n):
        body, head = ready(a.folder, n)
        got = cloud.ask("PUT", cloud.bucket() + "/" + urllib.parse.quote(n), body, head).get("result") or {}
        if got.get("etag", "").strip('"') not in ("", hashlib.md5(body).hexdigest()):
            raise SystemExit(f"{n}: arrived different from what was sent")
    with concurrent.futures.ThreadPoolExecutor(AT_ONCE) as pool:
        jobs = {pool.submit(send, n): n for n in todo}
        try:
            for i, j in enumerate(concurrent.futures.as_completed(jobs), 1):
                j.result()
                print(f"  {time.strftime('%H:%M:%S')} {i} of {len(todo)}: {jobs[j]}", flush=True)
        except BaseException:
            pool.shutdown(cancel_futures=True)
            raise

    there = cloud.there(starts)
    wrong = [n for n in names if not same(there.get(n), *ready(a.folder, n))]
    if wrong:
        raise SystemExit(f"{len(wrong)} files are missing or different in the bucket, such as {wrong[0]}: run this again")
    print(f"sent {len(todo)}; all {len(names)} files are in the bucket with the right size and MD5. Next: python3 tools/storage.py --check")


if __name__ == "__main__":
    main()
