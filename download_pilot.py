#!/usr/bin/env python3
"""Pilot download for Kunstformen der Natur — vol. 1 (kunstformenderna01haec).

Resumable SQLite manifest (.part + sha256), 0.5 req/s, descriptive UA without
contact (owner declined email), stop on two consecutive 403/429.
Only the files needed for the bounded pilot are listed (vol. 1 whole files:
abbyy/djvu.txt/page_numbers/scandata/pdf; the page slice is cut by the
extractor, not by HTTP ranges).
"""
import hashlib
import os
import sqlite3
import sys
import time
import urllib.error
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
UA = "KunstformenNaturResearch/0.1 (research; owner declined contact email)"
ITEM = "kunstformenderna01haec"
RAW = os.path.join(BASE, "data", "pilot", "raw")
DB = os.path.join(BASE, "data", "pilot", "manifest.sqlite")
MIN_INTERVAL = 2.0
SUFFIXES = [".pdf", "_abbyy.gz", "_djvu.txt", "_page_numbers.json", "_scandata.xml"]
FILES = [ITEM + s for s in SUFFIXES]

_last = 0.0
_consec = 0


def wait():
    global _last
    dt = time.time() - _last
    if dt < MIN_INTERVAL:
        time.sleep(MIN_INTERVAL - dt)
    _last = time.time()


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def init():
    os.makedirs(RAW, exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("""CREATE TABLE IF NOT EXISTS files (
        name TEXT PRIMARY KEY, item TEXT, url TEXT, url_eff TEXT, path TEXT,
        bytes_expected INTEGER, bytes_got INTEGER, sha256 TEXT, status TEXT,
        attempts INTEGER DEFAULT 0, downloaded_at TEXT, error TEXT)""")
    con.commit()
    return con


def download(con, name):
    global _consec
    url = "https://archive.org/download/%s/%s" % (ITEM, name)
    dest = os.path.join(RAW, name)
    part = dest + ".part"
    row = con.execute("SELECT status, sha256, bytes_got, path FROM files WHERE name=?",
                      (name,)).fetchone()
    if row and row[0] == "done" and os.path.exists(row[3] or dest):
        p = row[3] or dest
        if os.path.getsize(p) == row[2] and sha256(p) == row[1]:
            print("skip", name, flush=True)
            return True
    con.execute("""INSERT INTO files(name,item,url,path,attempts)
                   VALUES(?,?,?,?,0) ON CONFLICT(name) DO UPDATE SET url=excluded.url,
                   path=excluded.path, status='pending'""", (name, ITEM, url, dest))
    con.commit()

    offset = os.path.getsize(part) if os.path.exists(part) else 0
    headers = {"User-Agent": UA}
    if offset:
        headers["Range"] = "bytes=%d-" % offset
    wait()
    req = urllib.request.Request(url, headers=headers)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            code = r.status
            if offset and code != 206:
                offset = 0  # server ignored Range -> restart
            mode = "ab" if offset else "wb"
            total = int(r.headers.get("Content-Length", 0) or 0) + (offset if code == 206 else 0)
            with open(part, mode) as f:
                got = offset
                nxt = got + (8 << 20)
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    f.write(b)
                    got += len(b)
                    if got >= nxt:
                        nxt += (8 << 20)
                        print("  %s %.1f MB / %.1f MB" % (name, got / 1e6,
                              (total or got) / 1e6), flush=True)
            url_eff = r.geturl()
    except urllib.error.HTTPError as e:
        con.execute("UPDATE files SET status=?, error=? WHERE name=?",
                    ("http_%d" % e.code, repr(e), name))
        con.commit()
        print("HTTP %d on %s" % (e.code, name), flush=True)
        if e.code in (403, 429):
            _consec += 1
            if _consec >= 2:
                raise SystemExit(2)
        else:
            raise SystemExit(3)
        return False
    except Exception as e:  # noqa: BLE001
        con.execute("UPDATE files SET status='error', error=? WHERE name=?", (repr(e), name))
        con.commit()
        print("ERR %s: %r" % (name, e), flush=True)
        raise SystemExit(4)
    _consec = 0
    os.replace(part, dest)
    size = os.path.getsize(dest)
    digest = sha256(dest)
    con.execute("""UPDATE files SET bytes_expected=?, bytes_got=?, sha256=?, status='done',
                   url_eff=?, downloaded_at=?, error=NULL, attempts=attempts+1 WHERE name=?""",
                (total or size, size, digest, url_eff,
                 time.strftime("%Y-%m-%dT%H:%M:%S%z"), name))
    con.commit()
    print("done %s: %d bytes, sha256 %s, %.1fs" % (name, size, digest[:16], time.time() - t0),
          flush=True)
    return True


def main():
    global ITEM, RAW, DB, FILES
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--item", default=ITEM)
    ap.add_argument("--dir", default="data/pilot")
    a = ap.parse_args()
    ITEM = a.item
    RAW = os.path.join(BASE, a.dir, "raw")
    DB = os.path.join(BASE, a.dir, "manifest.sqlite")
    FILES = [ITEM + s for s in SUFFIXES]
    con = init()
    for name in FILES:
        if not download(con, name):
            print("STOP at", name, flush=True)
            return 1
    print("DONE", con.execute("SELECT count(*) FROM files WHERE status='done'").fetchone()[0],
          "files", flush=True)
    for r in con.execute("SELECT name, bytes_got, sha256, url_eff FROM files ORDER BY name"):
        print(" ", r[0], r[1], r[2][:16], r[3], flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
