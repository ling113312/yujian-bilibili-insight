# -*- coding: utf-8 -*-
"""舆见最小冒烟测试：启动临时端口，检查 H5 静态页与 JSON API 全流程。"""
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
    port = s.getsockname()[1]
    s.close()
    return port


def wait_health(base_url, timeout=30):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(base_url + "/api/health", timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


def get_json(base, path, timeout=30):
    with urllib.request.urlopen(base + path, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "ignore"))


def post_json(base, path, payload, timeout=90):
    req = urllib.request.Request(
        base + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "ignore"))


def main():
    port = free_port()
    env = os.environ.copy()
    env["PORT"] = str(port)
    env["HOST"] = "127.0.0.1"
    env["YUJIAN_NO_BROWSER"] = "1"

    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    proc = subprocess.Popen(
        [sys.executable, "app.py"],
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=flags,
    )
    base = "http://127.0.0.1:%d" % port

    try:
        if not wait_health(base):
            raise RuntimeError("服务未在超时时间内启动")

        with urllib.request.urlopen(base + "/", timeout=15) as r:
            html = r.read().decode("utf-8", "ignore")
        if "<div id=\"root\"></div>" not in html:
            raise AssertionError("根路径未返回 Ant Design H5 入口")
        if "/assets/index-" not in html:
            raise AssertionError("H5 构建产物未接入")

        state = get_json(base, "/api/state")
        if not state.get("ok"):
            raise AssertionError("状态接口异常")

        analyzed = post_json(base, "/api/analyze", {"demo": "1", "engine": "rule"})
        analysis = analyzed.get("analysis") or {}
        if analysis.get("total", 0) <= 0:
            raise AssertionError("演示分析未返回结果")
        if not analyzed.get("comments"):
            raise AssertionError("分析结果未返回评论列表")

        hot = post_json(
            base,
            "/api/hotspot",
            {"demo": "1", "keyword": "周杰伦", "pages": "1", "order": "click"},
        )
        result = hot.get("hot") or {}
        if not result.get("videos"):
            raise AssertionError("演示热点未返回视频")
        if not result.get("stats", {}).get("top_video"):
            raise AssertionError("热点结果缺少最热视频")

        picked = post_json(base, "/api/hotspot/random", {})
        if not picked.get("hot_pick"):
            raise AssertionError("热点盲盒未生成")

        words = get_json(base, "/api/hot/words")
        if not words.get("words"):
            raise AssertionError("热点雷达为空")

        with urllib.request.urlopen(base + "/export.hot.md", timeout=30) as r:
            hot_md = r.read().decode("utf-8", "ignore")
        if "B站热点战报" not in hot_md:
            raise AssertionError("热点战报导出失败")

        print("SMOKE_OK port=%d" % port)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    main()
