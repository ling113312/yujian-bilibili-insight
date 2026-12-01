# 舆见真实用户测试套件

本目录用于补做**真实 5 人任务测试**，替换或补充此前的角色化模拟走查。模拟走查只能证明流程可运行，不能替代真人统计。

## 文件

- `PROTOCOL.md`：测试流程、招募标准、记录规则
- `CONSENT.md`：知情同意书模板
- `TASK_SCRIPT.md`：主试逐字稿与 5 个任务
- `results_template.csv`：录入模板，25 行 = 5 人 × 5 任务
- `analyze_results.py`：汇总成功率、平均耗时、平均有用性
- `results_ai_simulated.csv`：AI 模拟的补充数据，**不是真人实验**；只用于辅助探索，不能替代 `results.csv`

## 快速开始

1. 打印或复制 `CONSENT.md`，让每位参与者先阅读并同意。
2. 按 `PROTOCOL.md` 招募 5 位不同背景的参与者。
3. 按 `TASK_SCRIPT.md` 逐任务执行，把结果填入 `results_template.csv`。
4. 运行：

```powershell
python tests/user_test_kit/analyze_results.py tests/user_test_kit/results.csv
```

5. 把 `results_summary.json` 和 `results_summary.md` 的结果写回说明书 5.1、6.4、7.2。

## 原则

- 不伪造参与者、耗时、成功率和评分。
- 不记录姓名、手机号、Cookie、账号密码等敏感信息。
- 允许参与者随时退出。
- 如果只完成 2–4 人，写“试点测试（n=2–4）”，不要写“5 人实验”。
- 当前公网地址：`https://yujian-antd.onrender.com`；测试前先打开预热，避免 Render 冷启动干扰计时。
