# 公网部署验证记录

## 地址

```text
https://yujian-antd.onrender.com
```

部署方式：Render Free Web Service，Docker runtime，无需自有域名。

## 最近一次验证

- 时间：2026-12-01 23:06
- 脚本：`tests/public_smoke_test.py`
- 结果：`tests/public_smoke_results.json`
- 结论：6/6 通过

| 检查 | 结果 | 证据 |
|---|---|---|
| `/api/health` | 通过 | 200 |
| 首页 `/` | 通过 | 200，React 根节点存在 |
| H5 JS 资源 | 通过 | `/assets/index-CYtwfMaN.js`，1318354 bytes |
| `/api/state` | 通过 | 返回 18 个状态字段 |
| 示例分析 | 通过 | 45 条评论，trace = Reason > Act-Collect > Observe-Clean > Answer |
| 热点演示 | 通过 | 8 条视频，trace = Reason > Act-Search > Answer |

## 复现命令

```powershell
python tests/public_smoke_test.py
```

可指定其他公网地址：

```powershell
$env:YUJIAN_PUBLIC_BASE="https://your-service.onrender.com"
python tests/public_smoke_test.py
```

## 边界

- Render 免费实例会休眠，首次访问约 30—60 秒冷启动；测试脚本已设置较长超时。
- 该验证证明公网 HTTPS、静态资源、核心 API 和演示流程可用。
- 它不等于真实 5 人用户实验，也不等于生产级高并发、真实 Cookie 失效或磁盘异常验证。
- B3/B6/C1/C2/C6 的 5/5 仍属于故障注入补测，写作时必须注明。
