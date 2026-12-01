# -*- coding: utf-8 -*-
"""Summarize real user-test rows from results_template.csv."""
import csv
import json
import os
import statistics
import sys

TASKS = {
    "T1": "单视频评论洞察",
    "T2": "热点检索与战报",
    "T3": "错误恢复",
    "T4": "证据与对账",
    "T5": "H5与手机入口",
}


def number(value):
    try:
        return float(str(value).strip())
    except Exception:
        return None


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "results.csv")
    if not os.path.exists(src):
        print("结果文件不存在：", src)
        print("先复制 results_template.csv 为 results.csv，再填入真实数据。")
        return 2
    rows = []
    with open(src, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            success = number(row.get("success"))
            seconds = number(row.get("seconds"))
            usefulness = number(row.get("usefulness"))
            if success is None or seconds is None or usefulness is None:
                continue
            rows.append({
                "participant": (row.get("participant") or "").strip(),
                "segment": (row.get("segment") or "").strip(),
                "task_id": (row.get("task_id") or "").strip(),
                "task_name": (row.get("task_name") or "").strip(),
                "success": 1.0 if success >= 1 else 0.0,
                "seconds": seconds,
                "errors": number(row.get("errors")) or 0,
                "usefulness": usefulness,
                "quote": (row.get("quote") or "").strip(),
            })
    if not rows:
        print("NO_DATA：没有可汇总的完整行；不能用模板冒充真人结果。")
        return 2

    participants = sorted({r["participant"] for r in rows if r["participant"]})
    by_task = {}
    for task_id in TASKS:
        items = [r for r in rows if r["task_id"] == task_id]
        if not items:
            continue
        by_task[task_id] = {
            "task_name": TASKS[task_id],
            "n": len(items),
            "success_rate": round(sum(r["success"] for r in items) / len(items), 4),
            "avg_seconds": round(statistics.mean(r["seconds"] for r in items), 2),
            "avg_usefulness": round(statistics.mean(r["usefulness"] for r in items), 2),
        }

    summary = {
        "source": os.path.abspath(src),
        "participants": len(participants),
        "participant_ids": participants,
        "rows": len(rows),
        "success_rate": round(sum(r["success"] for r in rows) / len(rows), 4),
        "avg_seconds": round(statistics.mean(r["seconds"] for r in rows), 2),
        "avg_usefulness": round(statistics.mean(r["usefulness"] for r in rows), 2),
        "avg_errors": round(statistics.mean(r["errors"] for r in rows), 2),
        "by_task": by_task,
        "quotes": [r["quote"] for r in rows if r["quote"]][:20],
    }
    out_json = os.path.join(os.path.dirname(os.path.abspath(src)), "results_summary.json")
    out_md = os.path.join(os.path.dirname(os.path.abspath(src)), "results_summary.md")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    lines = [
        "# 真实用户任务测试汇总",
        "",
        "- 参与者：%d 人（%s）" % (summary["participants"], "、".join(participants)),
        "- 任务行数：%d" % summary["rows"],
        "- 总成功率：%.0f%%" % (summary["success_rate"] * 100),
        "- 平均耗时：%.2f 秒" % summary["avg_seconds"],
        "- 平均有用性：%.2f/5" % summary["avg_usefulness"],
        "- 平均错误数：%.2f" % summary["avg_errors"],
        "",
        "| 任务 | n | 成功率 | 平均耗时 | 平均有用性 |",
        "|---|---:|---:|---:|---:|",
    ]
    for task_id, item in by_task.items():
        lines.append("| %s %s | %d | %.0f%% | %.2f s | %.2f/5 |" % (
            task_id, item["task_name"], item["n"], item["success_rate"] * 100,
            item["avg_seconds"], item["avg_usefulness"]))
    lines += ["", "> 只有填入真实数据后才可写入说明书；模板未填数据时不得生成统计结论。", ""]
    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("USER_TEST %d participants, %d rows" % (summary["participants"], summary["rows"]))
    print("JSON", out_json)
    print("MD", out_md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
