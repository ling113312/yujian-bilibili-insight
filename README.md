# 舆见 · B站评论区舆情洞察与热点百宝箱

GitHub: https://github.com/ling113312/yujian-bilibili-insight
在线体验: https://yujian-antd.onrender.com
公网验证: [docs/PUBLIC_VERIFY.md](docs/PUBLIC_VERIFY.md)
演示脚本: [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md)

「舆见」是一个面向中小 B 站创作者的本地分析工具：既可以粘贴视频、动态或 BV 号做评论区舆情分析，也可以输入明星、事件或关键词，查看 B站热度、时间段最热视频、UP主擂台、事件时间线与热点战报。

后端仍使用 Python 标准库，不依赖 Flask、FastAPI、pandas 等第三方运行时；H5 前端使用 React + Ant Design，移动端优先。微信小程序通过 `web-view` 承载同一套 H5，小程序壳位于 `miniprogram/`。

![首页](assets/screenshot-home.png)

**源码仓库：** https://github.com/ling113312/yujian-bilibili-insight

**产品设计说明书：** [docs/产品设计说明书.pdf](docs/产品设计说明书.pdf)

## 核心能力

### 评论区舆情分析

- 采集 B 站视频、动态、BV/av 号评论，可选 Cookie、分页与楼中楼
- 清洗、去重与强制对账：`总量 = 入库 + 去重 + 失败`
- LLM 批量方面级情感分析，失败时自动切换规则引擎
- 总体情感、方面分布、风险等级、负面 Top、原声证据
- 情绪温度计、对话式追问、回复草稿、改进建议、下期选题
- CSV 与 Markdown 报告导出

### B站热点百宝箱

- 热点雷达：B站公开热词榜、热度值、一键追踪
- 明星/关键词搜索：综合热度、相关视频量、播放/点赞/弹幕
- 时间段最热视频：按日期范围筛选，综合播放、互动与新鲜度算热度
- 事件时间线：按发布时间查看热点如何发酵
- UP主擂台：同一关键词下 UP主视频数、播放与热度对比
- 热点盲盒：随机抽一条结果视频，适合课堂演示和探索
- 热点战报：导出 Markdown 热点简报

其他：45 条内置评论演示数据；热点演示数据可离线体验；SQLite 本地存储，Cookie 与 API Key 不写入日志、不打包。

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Python 3.8+ 标准库、SQLite、ThreadingHTTPServer |
| H5 前端 | React 19、Vite、Ant Design 6、`@ant-design/icons` |
| 小程序 | 微信小程序 `web-view` 壳 |
| 数据 | B站公开接口、本地 SQLite、会话内存 |
| 导出 | CSV、Markdown |

Ant Design 使用官方 npm 构建产物 `antd@6.7.0`，组件来源与说明见 `frontend/ANTD_SOURCE.md`。图表使用轻量 SVG/HTML，因为 Ant Design 本身不提供图表组件。

## 快速开始

### 方式零：Windows EXE

双击 `舆见.exe`，浏览器会自动打开 `http://127.0.0.1:7860/`。EXE 已内置 H5，不需要安装 Python/Node.js；只支持 Windows。详见 [docs/EXE.md](docs/EXE.md)。

### 方式一：源码运行（推荐）

要求：Python 3.8+；首次构建 H5 需要 Node.js 18+。

```bash
# 1. 构建 H5（已经构建过可跳过）
cd frontend
npm install
npm run build
cd ..

# 2. 启动后端，同时托管 frontend/dist
python app.py
```

浏览器打开 `http://127.0.0.1:7860`。端口被占用时程序会自动尝试 7861 等后续端口。

后端没有 `frontend/dist` 时会回退到旧版 `/classic` 页面，方便排查构建问题。

### 方式二：前端开发模式

```bash
# 终端 1
python app.py

# 终端 2
cd frontend
npm run dev
```

打开 `http://127.0.0.1:5173`。Vite 会把 `/api` 和 `/export` 代理到 `http://127.0.0.1:7860`。

### 方式三：微信小程序

用微信开发者工具导入 `miniprogram/`，把 `miniprogram/app.js` 中的 `h5Url` 改成 H5 地址。

- 开发阶段可填 `http://127.0.0.1:5173/`，并在开发者工具中勾选“不校验合法域名、web-view、TLS、HTTPS 证书”。
- 正式发布时 H5 必须部署到 HTTPS 域名，并在微信公众平台配置业务域名。
- `web-view` 是 H5 容器，不是原生小程序页面；详见 `miniprogram/README.md`。

### 演示模式

评论分析：勾选“使用内置示例数据”，点击开始即可使用 45 条内置评论完成全流程。

热点百宝箱：勾选“使用演示数据”，输入任意明星/关键词，即可体验热度榜、时间窗最热视频、UP主擂台和热点盲盒。

## 分享给别人

`127.0.0.1` 只能本机访问，不能直接发给别人。当前已部署 Render 公网实例：https://yujian-antd.onrender.com（免费实例，首次访问约 30—60 秒冷启动）；自托管固定域名 + HTTPS 的完整步骤见 [docs/DEPLOY.md](docs/DEPLOY.md)。

### 长期公网地址（推荐）

项目提供 `Dockerfile`、`docker-compose.yml` 和 `Caddyfile`。准备域名与服务器后：

1. 域名添加 A/AAAA 记录，指向服务器公网 IP。
2. 服务器开放 80/443，安装 Docker。
3. 复制 `.env.example` 为 `.env`，填写 `YUJIAN_DOMAIN`。
4. 执行 `docker compose up -d --build`。
5. Caddy 自动申请 HTTPS 证书，访问 `https://你的域名/`。

当前已部署到 Render：`https://yujian-antd.onrender.com`，`render.yaml` 提供 Docker 配置；免费实例会休眠，首次访问需预热。微信小程序需要把 HTTPS 域名加入「业务域名」白名单，再填入 `miniprogram/app.js` 的 `h5Url`。

### 临时隧道（不用于交付）

`cloudflared tunnel --url http://127.0.0.1:7860` 只适合临时调试；地址会随进程或网络中断失效，不能作为最终链接。

## UI 组件：Ant Design

H5 使用 Ant Design 官方组件：

- `Card`、`Form`、`Input`、`Button`、`Select`、`DatePicker`
- `Tabs`、`Collapse`、`Alert`、`Tag`、`Progress`
- `Statistic`、`Table`、`List`、`Timeline`、`Descriptions`
- `Empty`、`Skeleton`、`Switch`、`Image`、`Avatar`

没有手写一套仿 Ant Design 的组件。情绪环形图、方面进度条、热度标签属于数据可视化/业务展示，但外层仍使用 Ant Design 卡片与布局。

## 配置大模型

复制配置模板并填入自己的 API Key：

```bash
copy config.example.json config.json
```

`config.json` 示例：

```json
{
  "base": "https://openai.cuc.edu.cn/v1/chat/completions",
  "model": "cuc/deepseek",
  "key": "你的 API Key"
}
```

也可以在 H5“设置”页填写 API Key、Base URL、模型名和默认引擎，或使用环境变量 `LLM_BASE`、`LLM_MODEL`、`DEEPSEEK_API_KEY`。

未配置 Key 时自动使用规则分析，不会阻塞演示。

## API

H5 与小程序壳共用以下 JSON API：

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/health` | 健康检查 |
| GET | `/api/state` | 当前分析、热点、配置状态 |
| GET | `/api/hot/words` | 热点雷达词 |
| POST | `/api/analyze` | 评论分析，JSON 入参 |
| POST | `/api/hotspot` | 热点搜索，JSON 入参 |
| POST | `/api/hotspot/random` | 热点盲盒 |
| POST | `/api/chat` | 基于当前分析追问 |
| POST | `/api/config` | 保存当前实例配置 |
| GET | `/export.md` / `/export.csv` / `/export.hot.md` | 导出 |

## 测试

```bash
python tests/smoke_test.py
python tests/acceptance_test.py
python tests/persona_test.py
python tests/public_smoke_test.py
python tests/user_test_kit/analyze_results.py tests/user_test_kit/results.csv
```

- `smoke_test.py`：启动临时端口，检查 H5 入口、`/api/state`、演示分析、热点搜索、热点盲盒、热词接口和热点战报导出。
- `acceptance_test.py`：B3/B6/C1/C2/C6 故障注入补测，结果写入 `tests/acceptance_results.json`。
- `persona_test.py`：5 个角色化任务走查（模拟，不是真人实验），结果写入 `tests/persona_results.json` 与 `.md`。
- `public_smoke_test.py`：验证 Render 公网 HTTPS、H5 资源、健康接口、示例分析、热点和执行轨迹，结果写入 `tests/public_smoke_results.json`。
- `tests/user_test_kit/`：真实 5 人任务测试套件（知情同意、任务脚本、CSV、汇总脚本）；未填真实数据时不会生成统计结论。`results_ai_simulated.csv` 是明确标注的 AI 模拟补充数据，不是真人实验。

前端单独构建检查：

```bash
cd frontend
npm run build
```

## 项目结构

```text
yujian-github/
├─ app.py                    # Python API + 旧版 /classic 页面 + H5 静态托管
├─ frontend/                 # React + Ant Design H5
│  ├─ src/App.jsx
│  ├─ src/api.js
│  ├─ src/styles.css
│  ├─ dist/                  # 构建产物，python app.py 直接托管
│  └─ ANTD_SOURCE.md
├─ miniprogram/              # 微信小程序 web-view 壳
├─ config.example.json
├─ run.bat / run.command
├─ requirements.txt          # 后端仅标准库
├─ docs/
├─ tests/smoke_test.py
├─ Dockerfile                # 多阶段构建，/data 持久化
├─ docker-compose.yml        # 应用 + Caddy
├─ Caddyfile                 # 固定域名自动 HTTPS
├─ .env.example              # YUJIAN_DOMAIN
├─ 舆见.exe                  # Windows 单文件版
├─ build_exe.ps1             # 重新打包 EXE
├─ Yujian.spec               # PyInstaller 配置
├─ assets/
└─ README.md
```

## 设计取舍

- **H5 + 小程序壳**：Ant Design 是 React Web 组件库，不能直接运行在小程序 DOM 环境；用 `web-view` 承载 H5 是保证“使用 Ant Design 原仓库组件”的最稳妥方案。
- **移动端优先**：卡片、表单、表格和底部 Tabs 按手机宽度设计，桌面端限宽展示。
- **统计与语义分开**：总数、比例、对账由确定性代码计算，LLM 只做情感判断和文字生成。
- **本地优先**：后端标准库 + SQLite；前端构建产物由 Python 直接托管。
- **可降级**：无 Key、断网、LLM 超时都能回落到规则分析，并明确标注。

## 已知边界

- 微信小程序当前是 `web-view` 壳，不是原生小程序；若要求原生体验，需要改用 `ant-design-mini` 或 Taro。
- H5 首次运行需要 Node.js 构建；已构建的 `frontend/dist` 可随包分发。
- `web-view` 正式发布要求 HTTPS 业务域名与微信白名单。
- V1.0 只支持 B 站，不覆盖微博、小红书、抖音。
- 情感与方面判断仍可能受口语、反讽、圈层梗影响。
- 单机版适合 1 至 10 人低并发，不面向多用户 SaaS。

## 合规与隐私

本项目只处理公开视频与公开评论，不绕过登录、验证码或访问控制；Cookie 与 API Key 只保存在本地；页面展示作者标识时做脱敏处理；删除 `yujian.db` 即可清空历史数据。详见 [PRIVACY.md](docs/PRIVACY.md)。

## License

MIT License，详见 [LICENSE](LICENSE)。Ant Design 使用 MIT License；旧版 PaperCSS 资源如仍保留在 `assets/vendor/papercss/`，其 ISC License 同样保留。
