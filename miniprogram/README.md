# 舆见微信小程序壳

这是方案 A 的微信小程序入口：小程序只负责承载 H5，业务页面由 `frontend/` 的 React + Ant Design H5 提供。

## 开发预览

1. 启动后端：在项目根目录运行 `python app.py`（默认 `http://127.0.0.1:7860`）。
2. 启动 H5：在 `frontend/` 运行 `npm run dev`（默认 `http://127.0.0.1:5173`）。
3. 用微信开发者工具导入 `miniprogram/`。
4. 修改 `app.js` 里的 `h5Url`，开发阶段可填 `http://127.0.0.1:5173/`。
5. 在开发者工具「详情 → 本地设置」勾选「不校验合法域名、web-view（业务域名）、TLS 版本以及 HTTPS 证书」。
6. 真机预览时手机与电脑需在同一局域网，并把地址改成电脑局域网 IP，例如 `http://192.168.1.10:5173/`。

## 正式发布

- H5 必须部署到 HTTPS 域名。
- 在微信公众平台「开发管理 → 开发设置 → 业务域名」添加 H5 域名，并上传校验文件。
- 把 `app.js` 的 `h5Url` 改成正式 HTTPS 地址。
- 把 `project.config.json` 的 `appid` 换成自己的小程序 AppID。
- `web-view` 是 H5 容器，不是原生小程序页面；底部导航由 H5 自己实现。

## 为什么不是原生 Ant Design

`ant-design/ant-design` 是 React Web 组件库，不能直接在小程序 DOM 环境运行。当前方案严格使用 Ant Design Web 源码/构建产物做 H5，再用小程序 `web-view` 承载。若后续要求原生小程序体验，需要切换到 `ant-design-mini` 或 Taro 方案。
