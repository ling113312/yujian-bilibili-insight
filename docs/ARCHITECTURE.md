# 舆见架构说明

## 总览

```mermaid
flowchart TB
  subgraph C["客户端"]
    H5["React + Ant Design H5"]
    MP["微信小程序 web-view"]
  end
  subgraph P["Python 服务"]
    ROUTER["HTTP 路由 / 静态托管"]
    API["JSON API"]
    COLLECT["B站采集与 WBI"]
    HOT["热点搜索与热度聚合"]
    CLEAN["清洗 / 去重 / 对账"]
    ANALYZE["LLM + 规则分析"]
    REPORT["CSV / Markdown 导出"]
  end
  subgraph D["数据"]
    MEM["进程内会话状态"]
    DB[("SQLite")]
  end
  subgraph E["外部"]
    BILI["B站公开接口"]
    LLM["OpenAI 兼容网关"]
  end
  MP --> H5
  H5 --> API
  API --> ROUTER
  ROUTER --> COLLECT
  ROUTER --> HOT
  COLLECT --> BILI
  HOT --> BILI
  COLLECT --> CLEAN --> ANALYZE
  ANALYZE --> LLM
  ANALYZE --> MEM
  HOT --> MEM
  CLEAN --> DB
  ANALYZE --> DB
  MEM --> API
  REPORT --> API
```

## 分层

### 展示层

- `frontend/`：Vite + React 19 + Ant Design 6，移动端优先。
- 三个页签：评论洞察、热点百宝箱、设置。
- `miniprogram/`：微信小程序 `web-view` 壳，加载同一套 H5。

### 应用层

- `app.py`：标准库 `ThreadingHTTPServer`。
- 原来的服务端渲染页面保留在 `/classic`，用于构建产物缺失时回退。
- 新增 JSON API：

```text
GET  /api/state
GET  /api/hot/words
POST /api/analyze
POST /api/hotspot
POST /api/hotspot/random
POST /api/chat
POST /api/config
GET  /export.md
GET  /export.csv
GET  /export.hot.md
```

### 分析层

- 采集：B站 WBI 签名接口，支持视频/动态解析、评论分页、楼中楼。
- 清洗：去重、对账、规则情感与方面识别。
- 智能：LLM 批量方面情感 + 洞察生成；失败时规则兜底。
- 热点：公开热词、关键词搜索、日期窗过滤、热度评分、UP主聚合、时间线、快照。

### 数据层

- 当前分析、当前热点、对话结果保存在进程内 `STATE`。
- 评论与热点快照写入 SQLite `yujian.db`；数据目录默认是项目目录，Docker 下由 `YUJIAN_DATA_DIR=/data` 指向持久化卷。
- 大模型 Key、Cookie 不返回给前端；H5 只能看到 `has_key` / `has_cookie` 标记。

### 部署层

- `Dockerfile`：多阶段构建 H5，再复制到 Python 运行时；`/data` 为持久化卷。
- `docker-compose.yml`：应用容器 + Caddy 反向代理。
- `Caddyfile`：按 `YUJIAN_DOMAIN` 自动申请和续期 HTTPS 证书。
- 当前生产访问形态：`https://yujian-antd.onrender.com`（Render 免费 Docker 实例，HTTPS 已验证）；固定域名 + Caddy 为自托管备选，不使用 `trycloudflare.com` 临时隧道作为最终链接。

## 关键取舍

1. **Ant Design 是 React Web 组件库**：不能直接在小程序运行，因此采用 H5 + `web-view` 壳。
2. **Python 直接托管 H5**：`app.py` 检测 `frontend/dist`，存在时根路径返回 H5，避免再起一个 Web 服务器。
3. **API 与页面解耦**：前端只依赖 JSON API，后续可替换为 Taro / 原生小程序。
4. **可视化边界**：Ant Design 不提供图表，热度与情感图使用轻量 SVG/HTML，避免引入大型图表库。
5. **可降级**：无 Key、断网、LLM 超时自动规则分析；热点实时失败自动演示数据并明确提示。
