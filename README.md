# X Monitor

本项目是一个运行在 Mac mini 用户图形会话里的本地 X/Twitter 只读监控系统。后端使用 FastAPI、SQLite 和 Playwright，前端目标栈迁移为 React + Vite，默认只监听 `127.0.0.1:8787`。

当前代码仍保留 Jinja2 服务端渲染页面；新的前端重构目标是将 Web 控制台迁移到独立的 React + Vite 应用，通过 `/api/*` 与 FastAPI 后端通信。

## 本地启动

推荐使用本地调试脚本：

```bash
./dev.sh setup
./dev.sh frontend-install
./dev.sh frontend-build
./dev.sh init
./dev.sh serve
```

调试时不启动自动调度器：

```bash
./dev.sh debug
```

也可以手动执行：

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python -m playwright install chromium
python -m x_monitor init-db
python -m x_monitor serve --host 127.0.0.1 --port 8787
```

系统不内置管理员、用户、登录或权限机制。默认只监听本机地址，远程访问请通过 Tailscale、SSH Tunnel 或局域网防火墙控制访问边界。

打开：

```text
http://127.0.0.1:8787/dashboard
```

## 前端重构方向

目标前端技术栈：

- React
- TypeScript
- Vite
- React Router
- TanStack Query
- 原生 CSS 或轻量 CSS Modules

重构后，FastAPI 继续负责 API、调度、浏览器任务、SQLite 和分析；React 前端只负责 Web 控制台交互，不直接操作数据库或 Playwright。

前端开发：

```bash
./dev.sh frontend-install
./dev.sh debug
./dev.sh frontend-dev
```

前端验证：

```bash
./dev.sh frontend-test
./dev.sh frontend-build
./dev.sh frontend-e2e
```

## 常用命令

```bash
python -m x_monitor doctor
python -m x_monitor config show
python -m x_monitor browser check
python -m x_monitor browser login
python -m x_monitor fetch HANDLE
python -m x_monitor analyze daily
python -m x_monitor db backup
npm run frontend:typecheck
npm run frontend:test:run
npm run frontend:build
npm run frontend:test:e2e
```

## 远程访问

推荐通过 Tailscale 或 SSH Tunnel 暴露本机服务，不建议暴露到公网：

```bash
tailscale serve --https=443 localhost:8787
```

## 边界

- 不使用 X 官方 API。
- 不做点赞、评论、转发、关注、私信等互动。
- 不实现 stealth、反检测、指纹伪装、验证码绕过或 checkpoint 绕过。
- 只做用户本人账号可见内容的低频、串行、只读读取。
