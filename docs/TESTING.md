# 测试说明

## 后端 + H5 冒烟

```bash
python tests/smoke_test.py
python tests/acceptance_test.py
python tests/persona_test.py
```

- `acceptance_test.py`：B3/B6/C1/C2/C6 故障注入补测，结果写入 `tests/acceptance_results.json`；模拟结果不冒充生产日志。
- `persona_test.py`：小颖、阿哲、林老师、周宁、陈晨 5 个角色化任务走查；这是模拟走查，不是真人实验，结果写入 `tests/persona_results.json`。

检查项：

- 根路径返回 React + Ant Design H5 入口
- H5 构建产物 `/assets/index-*` 已接入
- `GET /api/state`
- 演示模式 `POST /api/analyze`
- 演示模式 `POST /api/hotspot`
- `POST /api/hotspot/random`
- `GET /api/hot/words`
- `GET /export.hot.md`

可用临时数据目录验证持久化配置：

```powershell
$env:YUJIAN_DATA_DIR="C:\Users\Lenovo\AppData\Local\Temp\opencode\yujian-data-test"
python tests/smoke_test.py
```

预期仍输出 `SMOKE_OK`，并在该目录生成 `yujian.db`。

## 前端构建

```bash
cd frontend
npm install
npm run build
```

构建输出到 `frontend/dist`，由 `app.py` 直接托管。

## 手动验收建议

1. 手机宽度 390px 下检查底部 Tabs、表单、表格横向滚动。
2. 桌面宽度 1440px 下检查限宽与卡片布局。
3. 无 Key 时确认规则分析可完成。
4. 断网时确认热点搜索切演示数据并提示。
5. 微信开发者工具中导入 `miniprogram/`，确认 web-view 加载 H5。

## 公网验证

```powershell
python tests/public_smoke_test.py
```

默认验证 `https://yujian-antd.onrender.com`，检查健康接口、首页、H5 资源、状态接口、示例分析 trace 和热点 trace。结果写入 `tests/public_smoke_results.json`。

## 真实用户测试

`tests/user_test_kit/` 提供知情同意、主试脚本、CSV 模板和汇总脚本：

```powershell
python tests/user_test_kit/analyze_results.py tests/user_test_kit/results.csv
```

未填写真实数据时会返回 `NO_DATA`，不得用模板冒充真人结果。`results_ai_simulated.csv` 是明确标注的 AI 模拟补充数据，只能作辅助探索，不能替代真人实验。只有真实完成 5 人任务测试后，才能把真人统计写入说明书和 PPT。

