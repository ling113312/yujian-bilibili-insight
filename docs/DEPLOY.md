# 长期公网部署

当前已验证的 Render 免费公网实例：https://yujian-antd.onrender.com（首次访问约 30—60 秒冷启动）。下面保留 VPS + Caddy 自托管方案。

目标：得到一个不依赖临时隧道、重启后仍可访问的固定 HTTPS 地址，例如：

```text
https://yujian.example.com/
```

公网长期地址必须由你控制的域名和服务器产生，项目本身无法凭空生成。准备好下面三项后，按本文一次部署即可长期使用：

1. 一个域名，例如 `yujian.example.com`；
2. 一台可运行 Docker 的公网服务器，开放 `80`、`443` 端口；
3. 域名 DNS 的修改权限。

## 一、域名解析

在域名服务商处添加 A 记录：

```text
主机记录：yujian
记录类型：A
记录值：你的服务器公网 IPv4
```

如果服务器有固定 IPv6，可同时添加 AAAA 记录。等待解析生效后，在本机检查：

```powershell
Resolve-DnsName yujian.example.com
```

## 二、服务器安装 Docker

以 Ubuntu 为例：

```bash
sudo apt update
sudo apt install -y docker.io docker-compose-plugin
sudo systemctl enable --now docker
```

确认版本：

```bash
docker --version
docker compose version
```

## 三、上传项目

把整个项目目录上传到服务器，例如：

```bash
scp -r yujian-github user@服务器IP:/opt/yujian
```

进入目录：

```bash
cd /opt/yujian
```

## 四、配置域名

复制环境变量文件：

```bash
cp .env.example .env
```

编辑 `.env`：

```text
YUJIAN_DOMAIN=yujian.example.com
```

`Caddyfile` 会自动为该域名申请并续期 Let's Encrypt 证书，不需要手工配置 HTTPS。

## 五、启动服务

```bash
docker compose up -d --build
```

查看状态：

```bash
docker compose ps
docker compose logs -f caddy
docker compose logs -f app
```

浏览器访问：

```text
https://yujian.example.com/
```

首次访问若证书尚未签发完成，等待 1–2 分钟后刷新。

## 六、配置大模型

在宿主机项目目录创建 `config.json`，再复制到数据卷：

```json
{
  "key": "你的 API Key",
  "base": "https://你的OpenAI兼容接口/v1",
  "model": "cuc/deepseek"
}
```

```bash
docker compose cp config.json app:/data/config.json
docker compose restart app
```

不要把含 Key 的 `config.json` 提交到 Git。

## 七、数据持久化

SQLite 和配置都保存在 Docker 数据卷 `yujian-data` 中，容器重建不会丢失：

```text
/data/yujian.db
/data/config.json
```

备份：

```bash
docker run --rm -v yujian_yujian-data:/data -v "$PWD":/backup alpine \
  tar czf /backup/yujian-data.tar.gz -C /data .
```

恢复时把备份解压回同一数据卷即可。

## 八、更新版本

```bash
cd /opt/yujian
git pull
docker compose up -d --build
```

Caddy 会自动处理证书续期，无需额外操作。

## 九、检查是否长期稳定

```bash
curl -I https://yujian.example.com/
curl https://yujian.example.com/api/health
```

预期：首页返回 `200`，健康检查返回 JSON。服务器重启后执行：

```bash
sudo systemctl restart docker
docker compose ps
```

容器设置为 `restart: unless-stopped`，Docker 启动后会自动恢复服务。

## 十、临时隧道与长期地址的区别

- `trycloudflare.com` 快速隧道：临时地址，进程或网络中断后失效，不能作为最终交付。
- 本文方案：固定域名 + 固定服务器 + 自动 HTTPS 证书，属于长期公网地址。
- 如果只需要同一 Wi-Fi/局域网访问，可使用 `http://电脑IP:7860`，但外部设备无法访问。

## 十一、Render 备选方案

项目已包含 `render.yaml`，当前已部署到 Render：https://yujian-antd.onrender.com。

1. 把代码推到 GitHub；
2. 在 Render 新建 Blueprint，选择该仓库；
3. 使用 Docker 环境部署；
4. Render 会给出固定的 `https://<服务名>.onrender.com` 地址。

注意：Render 免费实例会休眠，首次访问较慢；答辩前先访问预热。若要求长期即时可用，应使用付费实例或本文的 VPS + Caddy 方案。绑定自有域名后，地址可长期保持为 `https://yujian.example.com/`。
