# -*- coding: utf-8 -*-
"""故障注入补测：B3/B6/C1/C2/C6。

说明：这些用例通过 monkeypatch 模拟真实环境难以稳定复现的条件，
不把模拟结果写成“生产环境已观测”。
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import app as y


def fresh():
    y.STATE.update({
        "raw": [], "clean": [], "stats": None, "analysis": None,
        "meta": {}, "status": "", "chat": None, "cfg": {},
        "status_kind": "ok", "empty_state": False, "scope_note": "",
    })


def comments(n=6):
    texts = [
        "内容很有用，讲得清楚",
        "剪辑节奏有点拖，前半段太慢",
        "价格这块没说清楚，希望能补一下",
        "整体不错，下期还想看这个方向",
        "广告有点多，但内容还行",
        "选题很贴近实际，支持",
        "这段逻辑没太跟上",
        "希望多给案例",
    ]
    return [{"platform": "B站", "text": texts[i % len(texts)], "time": "",
             "user": "用户%d" % i, "like": i, "rpid": str(1000 + i),
             "is_sub": False} for i in range(n)]


def fake_fetch(raw=None, pages=1):
    def _f(bvid, cookie, max_pages=3, include_sub=True):
        return (raw if raw is not None else comments()), {
            "aid": "1", "bvid": bvid, "title": "补测视频",
            "owner": "测试UP", "view": 1000, "reply": len(raw or []),
        }, pages
    return _f


def run_case(case_id, title, fn):
    fresh()
    started = time.perf_counter()
    try:
        detail = fn()
        ok = bool(detail.get("ok"))
        result = {"id": case_id, "title": title, "ok": ok,
                  "seconds": round(time.perf_counter() - started, 3),
                  "detail": detail}
    except Exception as exc:
        result = {"id": case_id, "title": title, "ok": False,
                  "seconds": round(time.perf_counter() - started, 3),
                  "detail": {"error": repr(exc)}}
    print(("%s %s %s" % (case_id, "PASS" if result["ok"] else "FAIL", title)).encode("ascii", "replace").decode())
    return result


def b3():
    y.fetch_bili_comments = fake_fetch(comments(6))
    y.run_pipeline({"bvid": ["BV1YQ4i6tEJv"], "cookie": [""], "demo": ["0"], "engine": ["rule"]})
    s, k = y.STATE.get("status", ""), y.STATE.get("status_kind")
    return {"ok": bool(y.STATE.get("analysis")) and k == "warn" and "公开可见范围" in s,
            "status_kind": k, "status": s}


def b6():
    y.fetch_bili_comments = fake_fetch([])
    y.run_pipeline({"bvid": ["BV1YQ4i6tEJv"], "demo": ["0"], "engine": ["rule"]})
    s, k = y.STATE.get("status", ""), y.STATE.get("status_kind")
    return {"ok": y.STATE.get("analysis") is None and y.STATE.get("empty_state") and k == "warn" and "空态" in s,
            "status_kind": k, "status": s, "empty_state": y.STATE.get("empty_state")}


def c1():
    def timeout_fetch(*args, **kwargs):
        raise TimeoutError("timed out")
    y.fetch_bili_comments = timeout_fetch
    y.run_pipeline({"bvid": ["BV1YQ4i6tEJv"], "demo": ["0"], "engine": ["rule"]})
    s, k = y.STATE.get("status", ""), y.STATE.get("status_kind")
    return {"ok": y.STATE.get("analysis") is None and k == "err" and "重试" in s,
            "status_kind": k, "status": s}


def c2():
    calls = {"n": 0}
    def cookie_then_public(bvid, cookie, max_pages=3, include_sub=True):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("B站触发风控/未登录（code=-352）。请粘贴最新且已登录的 Cookie。")
        return comments(6), {"aid": "1", "bvid": bvid, "title": "补测视频",
                             "owner": "测试UP", "view": 1000, "reply": 6}, 1
    y.fetch_bili_comments = cookie_then_public
    y.run_pipeline({"bvid": ["BV1YQ4i6tEJv"], "cookie": ["SESSDATA=expired"], "demo": ["0"], "engine": ["rule"]})
    s, k = y.STATE.get("status", ""), y.STATE.get("status_kind")
    return {"ok": bool(y.STATE.get("analysis")) and k == "warn" and "Cookie 失效" in s and "公开" in s and calls["n"] == 2,
            "status_kind": k, "status": s, "calls": calls["n"]}


def c6():
    body, error = y.safe_export(lambda: (_ for _ in ()).throw(OSError("disk full")))
    return {"ok": body is None and bool(error) and "导出失败" in error and "可重试" in error,
            "error": error}


def main():
    results = [
        run_case("B3", "无 Cookie：明确提示公开可见范围", b3),
        run_case("B6", "0 条评论：空态提示且不生成伪结论", b6),
        run_case("C1", "接口超时：错误提示与重试入口", c1),
        run_case("C2", "Cookie 失效：自动切换公开范围", c2),
        run_case("C6", "导出异常：不击穿页面，返回可重试提示", c6),
    ]
    out = {"generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
           "mode": "fault-injection", "passed": sum(1 for r in results if r["ok"]),
           "total": len(results), "results": results}
    path = os.path.join(ROOT, "tests", "acceptance_results.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("RESULT %d/%d -> %s" % (out["passed"], out["total"], path))
    return 0 if out["passed"] == out["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
