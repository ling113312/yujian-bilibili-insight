# -*- coding: utf-8 -*-
"""Verify the deployed public HTTPS instance without local server assumptions."""
import json
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.environ.get("YUJIAN_PUBLIC_BASE", "https://yujian-antd.onrender.com").rstrip("/")
RESULT = os.path.join(ROOT, "tests", "public_smoke_results.json")


def get(path, timeout=120):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "yujian-public-smoke"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def post(path, payload, timeout=180):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "yujian-public-smoke"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, json.loads(r.read().decode("utf-8", "ignore"))


def main():
    started = time.perf_counter()
    checks = []

    def check(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": str(detail)[:300]})
        print(("PASS " if ok else "FAIL ") + name)

    try:
        status, body = get("/api/health")
        check("health", status == 200 and b'"ok": true' in body.replace(b'"ok":true', b'"ok": true'), status)
    except Exception as exc:
        check("health", False, repr(exc))

    html = b""
    try:
        status, html = get("/")
        text = html.decode("utf-8", "ignore")
        check("home", status == 200 and '<div id="root">' in text, "bytes=%d" % len(html))
    except Exception as exc:
        check("home", False, repr(exc))

    try:
        text = html.decode("utf-8", "ignore")
        match = re.search(r'src="([^"]+\.js)"', text)
        asset = match.group(1) if match else ""
        status, body = get(asset)
        check("h5_asset", bool(asset) and status == 200 and len(body) > 100000,
              "%s bytes=%d" % (asset, len(body)))
    except Exception as exc:
        check("h5_asset", False, repr(exc))

    try:
        status, body = get("/api/state")
        state = json.loads(body.decode("utf-8", "ignore"))
        check("state_api", status == 200 and state.get("ok") is True, "keys=%d" % len(state))
    except Exception as exc:
        check("state_api", False, repr(exc))

    try:
        status, state = post("/api/analyze", {"demo": "1", "bvid": "BV1DEMO00001", "engine": "rule"})
        steps = [x.get("step") for x in (state.get("trace") or [])]
        total = int((state.get("stats") or {}).get("total") or 0)
        check("demo_analyze", status == 200 and total >= 40 and "Reason" in steps and "Answer" in steps,
              "total=%d trace=%s" % (total, ">".join(steps)))
    except Exception as exc:
        check("demo_analyze", False, repr(exc))

    try:
        status, state = post("/api/hotspot", {"demo": "1", "keyword": "AI编程", "pages": "1", "order": "click"})
        videos = len(((state.get("hot") or {}).get("videos") or []))
        steps = [x.get("step") for x in (state.get("hot_trace") or [])]
        check("hotspot_demo", status == 200 and videos >= 5 and "Reason" in steps and "Answer" in steps,
              "videos=%d trace=%s" % (videos, ">".join(steps)))
    except Exception as exc:
        check("hotspot_demo", False, repr(exc))

    passed = sum(1 for c in checks if c["ok"])
    result = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "base": BASE,
        "passed": passed,
        "total": len(checks),
        "seconds": round(time.perf_counter() - started, 2),
        "checks": checks,
    }
    with open(RESULT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("PUBLIC_SMOKE %d/%d %.2fs" % (passed, len(checks), result["seconds"]))
    print("RESULT", RESULT)
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
