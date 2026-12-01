# -*- coding: utf-8 -*-
"""5 个角色化任务走查（模拟，不是真人实验）。

每个角色通过真实 HTTP API 完成一条任务链，记录成功与否、耗时、
主观有用性（1-5）和暴露的问题。结果用于改进说明书与产品，不冒充
“真实 5 人用户实验”。
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def wait_health(base, timeout=30):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(base + "/api/health", timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.3)
    return False


def get(base, path, timeout=30):
    with urllib.request.urlopen(base + path, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def post(base, path, payload, timeout=90):
    req = urllib.request.Request(
        base + path,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "ignore"))


def analyze_demo(base):
    return post(base, "/api/analyze", {"demo": "1", "engine": "rule"})


def persona(name, role, task, fn):
    started = time.perf_counter()
    try:
        detail = fn()
        result = {"persona": name, "role": role, "task": task, "ok": bool(detail.get("ok")),
                  "seconds": round(time.perf_counter() - started, 2),
                  "usefulness": detail.get("usefulness", 0),
                  "detail": detail}
    except Exception as exc:
        result = {"persona": name, "role": role, "task": task, "ok": False,
                  "seconds": round(time.perf_counter() - started, 2),
                  "usefulness": 1, "detail": {"error": repr(exc)}}
    print("%s %.2fs %s" % (name, result["seconds"], "PASS" if result["ok"] else "FAIL"))
    return result


def p1(base):
    state = analyze_demo(base)
    a = state.get("analysis") or {}
    ins = a.get("insights") or {}
    md = get(base, "/export.md")
    trace = state.get("trace") or []
    trace_ok = any(x.get("step") == "Reason" for x in trace) and any(x.get("step") == "Answer" for x in trace)
    ok = bool(a.get("total")) and bool(ins.get("themes")) and bool(ins.get("replies")) and "数据对账" in md and trace_ok
    return {"ok": ok, "usefulness": 4, "total": a.get("total"),
            "themes": len(ins.get("themes") or []), "replies": len(ins.get("replies") or []),
            "risk": (a.get("risk") or {}).get("level"), "export_chars": len(md), "trace_steps": len(trace)}


def p2(base):
    hot_state = post(base, "/api/hotspot", {"demo": "1", "keyword": "AI编程", "pages": 1, "order": "click"})
    hot = hot_state.get("hot") or {}
    stats = hot.get("stats") or {}
    picked = post(base, "/api/hotspot/random", {})
    pick = picked.get("hot_pick") or {}
    # 热点样本送回评论分析（演示数据走同一入口）
    insight = analyze_demo(base)
    md = get(base, "/export.hot.md")
    hot_trace = hot_state.get("hot_trace") or []
    trace_ok = any(x.get("step") == "Reason" for x in hot_trace) and any(x.get("step") == "Answer" for x in hot_trace)
    ok = bool(hot.get("videos")) and bool(stats.get("top_video")) and bool(pick.get("title")) and "热点战报" in md and bool((insight.get("analysis") or {}).get("total")) and trace_ok
    return {"ok": ok, "usefulness": 4, "videos": len(hot.get("videos") or []),
            "hot_trace_steps": len(hot_trace),
            "top_video": bool(stats.get("top_video")), "authors": len(hot.get("authors") or []),
            "timeline": len(hot.get("timeline") or []), "pick": pick.get("title", ""),
            "send_to_insight": bool((insight.get("analysis") or {}).get("total"))}


def p3(base):
    state = analyze_demo(base)
    a = state.get("analysis") or {}
    s = state.get("stats") or {}
    overall = a.get("overall") or {}
    total = a.get("total") or 0
    sum_sent = sum(int(overall.get(k, 0)) for k in ("正面", "中性", "负面"))
    reconciled = (int(s.get("total", 0)) == int(s.get("inserted", 0)) + int(s.get("deduped", 0)) + int(s.get("failed", 0)))
    csv = get(base, "/export.csv")
    themes = (a.get("insights") or {}).get("themes") or []
    evidence_ok = all(bool(t.get("evidence")) for t in themes)
    ok = total > 0 and total == sum_sent and reconciled and evidence_ok and len(csv.splitlines()) >= 10
    return {"ok": ok, "usefulness": 5, "total": total, "sum_sentiment": sum_sent,
            "reconcile": reconciled, "themes_with_evidence": evidence_ok, "csv_lines": len(csv.splitlines())}


def p4(base):
    state = analyze_demo(base)
    a = state.get("analysis") or {}
    ins = a.get("insights") or {}
    reply_count = len(ins.get("replies") or [])
    suggestions = len(ins.get("suggestions") or [])
    topics = len(ins.get("topics") or [])
    md = get(base, "/export.md")
    ok = bool(a.get("risk")) and reply_count >= 1 and suggestions >= 1 and topics >= 1 and "回复话术" in md
    return {"ok": ok, "usefulness": 4, "risk": (a.get("risk") or {}).get("level"),
            "replies": reply_count, "suggestions": suggestions, "topics": topics}


def p5(base):
    bad = post(base, "/api/analyze", {"bvid": "这不是链接", "demo": "0", "engine": "rule"})
    bad_ok = bad.get("status_kind") == "err" and bad.get("analysis") is None
    good = analyze_demo(base)
    page = get(base, "/")
    ok = bad_ok and bool((good.get("analysis") or {}).get("total")) and '<div id="root"></div>' in page
    return {"ok": ok, "usefulness": 3.5, "bad_input_error": bad.get("status", "")[:80],
            "recovered": bool((good.get("analysis") or {}).get("total")), "h5_entry": '<div id="root"></div>' in page}


def main():
    port = free_port()
    env = os.environ.copy()
    env.update({"PORT": str(port), "HOST": "127.0.0.1", "YUJIAN_NO_BROWSER": "1"})
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    proc = subprocess.Popen([sys.executable, "app.py"], cwd=ROOT, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=flags)
    base = "http://127.0.0.1:%d" % port
    try:
        if not wait_health(base):
            raise RuntimeError("server not healthy")
        results = [
            persona("小颖", "知识区 UP 主（12万粉）", "粘贴链接→看整体情绪→找最大负面→拿回复→导出", lambda: p1(base)),
            persona("阿哲", "MCN 内容运营（8个账号）", "搜热点→看时间线/UP主→抽样本→送回评论分析→导出战报", lambda: p2(base)),
            persona("林老师", "高校课程团队教师", "演示数据→核对总数/情感/对账→检查证据→导出CSV", lambda: p3(base)),
            persona("周宁", "品牌新媒体运营", "判断风险→看负面Top→拿回复与建议→导出报告", lambda: p4(base)),
            persona("陈晨", "低技能新用户/手机端", "空/错误输入→恢复→看H5入口", lambda: p5(base)),
        ]
        summary = {"generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "mode": "role-play walkthrough (simulated, not real human users)",
                   "passed": sum(1 for r in results if r["ok"]), "total": len(results),
                   "avg_usefulness": round(sum(r["usefulness"] for r in results) / len(results), 2),
                   "avg_seconds": round(sum(r["seconds"] for r in results) / len(results), 2),
                   "results": results}
        with open(os.path.join(ROOT, "tests", "persona_results.json"), "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        with open(os.path.join(ROOT, "tests", "persona_results.md"), "w", encoding="utf-8") as f:
            f.write("# 5 个角色化任务走查结果\n\n")
            f.write("> 模拟角色走查，不是真人实验；用于发现问题和补测，不作为真人用户数据引用。\n\n")
            f.write("| 角色 | 任务 | 结果 | 耗时 | 有用性 |\n|---|---|---|---:|---:|\n")
            for r in results:
                f.write("| %s（%s） | %s | %s | %.2fs | %.1f/5 |\n" % (
                    r["persona"], r["role"], r["task"], "通过" if r["ok"] else "未通过",
                    r["seconds"], r["usefulness"]))
            f.write("\n通过率：%d/%d；平均有用性：%.2f/5；平均耗时：%.2fs。\n" % (
                summary["passed"], summary["total"], summary["avg_usefulness"], summary["avg_seconds"]))
        print("PERSONA %d/%d avg_usefulness=%.2f avg_seconds=%.2f" % (
            summary["passed"], summary["total"], summary["avg_usefulness"], summary["avg_seconds"]))
        return 0 if summary["passed"] == summary["total"] else 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
