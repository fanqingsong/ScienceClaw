# ScienceClaw 架构说明

本文档描述 ScienceClaw 的系统架构、服务边界、核心调用链路和扩展方式。内容依据当前仓库源码与 Compose 编排整理，面向需要理解或二次开发本项目的开发者。

部署步骤见 [本地部署指南](./deployment-guide-zh.md)。产品介绍见仓库根目录 [README_zh.md](../README_zh.md)。

---

## 1. 系统定位

ScienceClaw 是一套本地优先的个人科研助手。用户通过浏览器与 Agent 对话，Agent 可以检索网页、调用科研工具、在隔离沙箱中执行代码，并生成 PDF、DOCX、PPTX、XLSX 等交付物。

系统采用 Docker Compose 编排的多进程架构：

- **前端**负责交互与可视化。
- **后端**负责认证、会话、Agent 编排和流式输出。
- **沙箱**负责文件操作与代码执行。
- **搜索服务**负责网页检索与抓取。
- **任务服务**负责定时调度。
- **MongoDB** 保存用户、会话和任务状态；**workspace** 保存会话文件。

三条业务入口最终汇入同一套 Agent 执行内核：

1. Web 对话
2. 定时任务
3. 飞书 / 微信 IM

---

## 2. 设计原则

| 原则 | 体现 |
|---|---|
| 本地优先 | 会话文件落在宿主机 `./workspace`，服务在本机 Compose 网络内互通 |
| 执行隔离 | 代码、自定义工具、浏览器操作在 sandbox 容器中完成 |
| 过程可见 | Agent 规划、工具调用、思考过程通过 SSE 推到前端 |
| 能力可扩展 | 工具是可执行代码，技能是 `SKILL.md` 操作手册，均可热加载或按用户屏蔽 |
| 入口统一 | Web、定时任务、IM 共用 `arun_science_task_stream()` |

---

## 3. 总体架构

```mermaid
flowchart LR
  Browser[浏览器]
  FE[frontend]
  BE[backend]
  TS[scheduler_api]
  CW[celery_worker]
  CB[celery_beat]
  SB[sandbox]
  WS[websearch]
  SX[searxng]
  MG[(mongo)]
  RD[(redis)]
  LLM[LLM API]
  WP[workspace]

  Browser --> FE
  FE -->|/api| BE
  FE -->|/task-service| TS
  BE --> SB
  BE --> WS
  BE --> MG
  BE --> LLM
  BE --> WP
  SB --> WP
  WS --> SX
  TS --> BE
  TS --> MG
  CB --> RD
  CW --> RD
  CW --> BE
```

用户只需要访问前端。前端在开发态由 Vite、在发布态由 nginx，把 `/api` 转到 backend，把 `/task-service` 转到 scheduler_api。

---

## 4. 服务清单

Compose 未声明自定义网络，所有服务位于默认 bridge 网络，容器之间通过服务名互访。

| 服务 | 容器端口 | 主机端口 | 职责 |
|---|---|---|---|
| `frontend` | 5173（开发）/ 80（发布） | 5173 | Web UI 与反向代理 |
| `backend` | 8000 | 127.0.0.1:12001 | 认证、会话、Agent、技能与工具 API |
| `sandbox` | 8080 | 无（仅内部） | 隔离执行：文件、Shell、浏览器、VNC；浏览器侧走已登录前端的 `/sandbox` 代理 |
| `websearch` | 8068 | 127.0.0.1:8068 | 搜索与爬取微服务 |
| `searxng` | 8080 | 127.0.0.1:26080 | 元搜索引擎，仅被 websearch 调用 |
| `scheduler_api` | 8001 | 127.0.0.1:12002 | 定时任务与 webhook API，需登录态 |
| `celery_worker` | — | — | 执行到期任务，回调 backend |
| `celery_beat` | — | — | 每 60 秒扫描到期任务 |
| `mongo` | 27017 | 127.0.0.1:27014 | 持久化，库名 `ai_agent` |
| `redis` | 6379 | — | Celery broker，仅内部访问 |

启动依赖关系：

```text
searxng → websearch → backend
sandbox ─────────────→ backend
mongo ───────────────→ backend
mongo / redis / backend → scheduler_api → celery_worker / celery_beat
backend / scheduler_api → frontend
```

### 4.1 共享卷

| 主机路径 | 挂载位置 | 用途 |
|---|---|---|
| `./workspace` | backend 与 sandbox 的 `/home/scienceclaw` | 会话工作区、记忆、研究报告 |
| `./Skills` | backend `/app/Skills`，sandbox `/skills` | 用户与社区技能 |
| `./Tools` | backend `/app/Tools`，sandbox `/app/Tools` | 自定义 `@tool` |
| `./ScienceClaw/backend/builtin_skills` | backend 与 sandbox | 内置技能；开发态覆盖镜像内容 |

### 4.2 Compose 变体

| 文件 | 镜像策略 | 前端形态 | 适用场景 |
|---|---|---|---|
| `docker-compose.yml` | 本地构建，公网基础镜像 | 挂载源码，运行 Vite | 海外开发 |
| `docker-compose-china.yml` | 华为云 SWR 基底 + `Dockerfile.china` | 同上 | 国内二次开发 |
| `docker-compose-release.yml` | 预构建 release 镜像 | nginx 静态资源 | 快速体验 |

三份文件的服务拓扑、端口和内部 URL 保持一致。差别主要在镜像来源、前端是否热更新，以及 backend 是否挂载源码。

---

## 5. 目录结构

```text
ScienceClaw/
├── docker-compose.yml
├── docker-compose-china.yml
├── docker-compose-release.yml
├── docs/                           # 部署与架构文档
├── Tools/                          # 自定义工具，热加载
├── Skills/                         # 用户与社区技能
├── workspace/                      # 本地工作区
└── ScienceClaw/
    ├── backend/                    # FastAPI Agent 后端
    │   ├── main.py                 # 应用入口
    │   ├── deepagent/              # DeepAgents / LangGraph 引擎
    │   ├── route/                  # /api/v1 路由
    │   ├── builtin_skills/         # 内置技能
    │   ├── im/                     # 飞书 / 微信集成
    │   ├── mongodb/                # Motor 访问层
    │   └── user/                   # 鉴权与管理员引导
    ├── frontend/                   # Vue 3 + Vite 前端
    ├── sandbox/                    # AIO Sandbox 镜像扩展
    ├── task-service/               # 定时任务服务
    └── websearch/                  # 搜索与爬取服务
```

---

## 6. 核心调用链路

### 6.1 Web 对话

```mermaid
sequenceDiagram
  participant U as 用户
  participant FE as frontend
  participant BE as backend
  participant AG as DeepAgent
  participant SB as sandbox
  participant WS as websearch

  U->>FE: 在首页提交问题
  FE->>BE: PUT /api/v1/sessions
  FE->>FE: 跳转 /chat/:sessionId
  FE->>BE: POST /api/v1/sessions/{id}/chat
  BE->>AG: 后台任务启动 arun_science_task_stream
  AG->>WS: web_search / web_crawl
  AG->>SB: 文件读写与命令执行
  AG-->>BE: 规划、工具、思考、消息事件
  BE-->>FE: SSE 事件流
  FE-->>U: 消息列表与活动面板
```

具体步骤：

1. `HomePage` 调用 `PUT /api/v1/sessions` 创建会话，把首条消息放入 `usePendingChat`。
2. 路由进入 `ChatPage` 后，前端用 SSE 调用 `POST /api/v1/sessions/{id}/chat`。
3. `route/sessions.py` 启动后台 asyncio 任务。Agent 与 HTTP 连接解耦，事件同时写入 `session.events` 和内存队列，因此支持断线重连。
4. `deepagent/agent.py` 组装模型、工具、技能、沙箱后端和中间件。
5. `deepagent/runner.py` 通过 `agent.astream()` 消费 LangGraph 输出，并合并工具前后事件。
6. 前端 `handleEvent` 更新消息列表、`ActivityPanel`、`ToolPanel` 和 `FilePanel`。

停止会话走 `POST /api/v1/sessions/{id}/stop`。会话列表变更另有一条 SSE：`GET /api/v1/sessions/notifications`。

### 6.2 定时任务

1. 前端通过 `/task-service` 调用 scheduler_api，创建或更新任务。
2. 自然语言日程会先请求 backend 的 `POST /api/v1/task/parse-schedule`，转换成 crontab。
3. `celery_beat` 每分钟执行 `check_due_tasks`。
4. `celery_worker` 调用 backend `POST /api/v1/chat`，请求头可带 `X-API-Key`。
5. backend 创建或复用会话，跑完同一套 Agent 流，再把完整输出返回给任务服务。
6. 任务服务写入 `task_runs`，并按配置推送飞书或托管 webhook。

### 6.3 IM 消息

飞书走长连接，微信走独立桥接。消息进入 `im/orchestrator.py` 或微信侧复用的 `_agent_background_worker` 后，仍然调用 `arun_science_task_stream()`，再把结果格式化回推到对应 IM。

---

## 7. 后端架构

### 7.1 入口与生命周期

入口文件是 `ScienceClaw/backend/main.py`，进程命令为：

```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

启动时依次完成：

1. 连接 MongoDB
2. 初始化系统模型
3. 引导管理员账号
4. 清理孤儿会话
5. 回填会话来源
6. 启动 IM 运行时

关闭时优雅停止 Agent、断开 IM、关闭数据库。健康检查接口为 `GET /health` 和 `GET /ready`。

### 7.2 API 分组

业务接口统一挂在 `/api/v1`。

| 路由模块 | 前缀 | 职责 |
|---|---|---|
| `route/auth.py` | `/auth` | 登录、注册、刷新、登出、认证状态 |
| `route/sessions.py` | `/sessions` | 会话 CRUD、SSE 聊天、技能/工具/文件、分享、通知流 |
| `route/models.py` | `/models` | 用户与系统 LLM 配置 |
| `route/chat.py` | 根路径 | 供任务服务调用的 `/chat`、`/task/parse-schedule` |
| `route/file.py` | `/file` | 受控路径文件下载 |
| `route/tooluniverse.py` | `/tooluniverse` | 科研工具目录与调试运行 |
| `route/task_settings.py` | `/task-settings` | Agent 超时、token、历史轮数等 |
| `route/memory.py` | `/memory` | 全局 `AGENTS.md` 读写 |
| `route/science.py` | `/science` | 提示词优化 |
| `route/statistics.py` | `/statistics` | 用量与会话统计 |
| `route/im.py` | `/im` | 飞书绑定、微信桥、IM 设置 |

多数接口返回 `{ code, msg, data }`，`code = 0` 表示成功。

会话相关的关键接口：

| 方法 | 路径 | 说明 |
|---|---|---|
| `PUT` | `/api/v1/sessions` | 创建会话 |
| `GET` | `/api/v1/sessions` | 会话列表 |
| `GET` | `/api/v1/sessions/{id}` | 会话详情，事件嵌在文档中 |
| `POST` | `/api/v1/sessions/{id}/chat` | SSE 流式对话 |
| `POST` | `/api/v1/sessions/{id}/stop` | 停止当前 Agent |
| `GET` | `/api/v1/sessions/notifications` | 会话列表变更 SSE |
| `GET` | `/api/v1/sessions/shared/{id}` | 只读分享，无需登录 |

### 7.3 Agent 引擎

Agent 核心位于 `ScienceClaw/backend/deepagent/`，基于 `deepagents` 与 LangGraph。

| 文件 | 职责 |
|---|---|
| `agent.py` | 组装模型、工具、技能、后端和中间件 |
| `runner.py` | 统一流式执行入口 `arun_science_task_stream()` |
| `engine.py` | 按用户配置创建 OpenAI 兼容或 Gemini 客户端 |
| `sessions.py` | `ScienceSession`：内存缓存 + Mongo 持久化 |
| `full_sandbox_backend.py` | 把 DeepAgents 文件/执行协议映射到 sandbox REST |
| `filtered_backend.py` | 过滤用户屏蔽的外置技能 |
| `sse_middleware.py` | 拦截工具调用前后，生成前端事件 |
| `offload_middleware.py` | 把过大工具结果落到 `research_data/` |
| `tools.py` | `web_search`、`web_crawl`、技能/工具保存提案、评测工具 |
| `tooluniverse_tools.py` | ToolUniverse 检索、详情与运行 |

组装要点：

- 默认后端是 `FullSandboxBackend`。文件读写和命令执行都通过 `SANDBOX_REST_URL` 访问 sandbox。
- `CompositeBackend` 把 `/builtin-skills/` 路由到内置技能目录，把 `/skills/` 路由到可过滤的外置技能目录。
- 中间件顺序为结果卸荷，再做 SSE 监控。
- 记忆分两层：用户级 `workspace/_memory/{user_id}/AGENTS.md`，会话级 `CONTEXT.md`。
- DeepAgents 可拉起通用子 Agent，用于技能和工具相关工作流。

`agent.py` 文件头仍保留 HybridSandboxBackend 的旧说明。当前实现已经改为全沙箱后端，阅读代码时以 `FullSandboxBackend` 为准。backend 与 sandbox 通过共享卷看到同一份工作区文件。

### 7.4 认证

- `AUTH_PROVIDER=local` 时启用本地账号；`none` 时走匿名用户。
- 登录成功后写入 `user_sessions`，同时设置 cookie，并返回 Bearer token。
- 受保护路由通过 `Authorization: Bearer` 或 cookie 校验 `user_sessions.expires_at`。
- 沙箱只在 Compose 内网暴露 8080，不映射到宿主机。前端把 `/sandbox` 反代到沙箱前，会先调用 `/api/v1/auth/verify`；未登录请求返回 401。
- 文件下载按会话工作区校验归属，不能跨用户读取。
- 启动时可按 `BOOTSTRAP_ADMIN_*` 创建管理员。飞书内部配置接口同时校验内网来源和 `IM_INTERNAL_TOKEN`。
- 飞书账号绑定使用机器人下发的 8 位一次性绑定码，Web 端不能直接凭 open_id 绑定。
- 会话分享链接携带 `share_token`，默认 30 天过期；取消分享后令牌立即失效。

### 7.5 后端内部并发

backend 进程内不使用 Celery。Agent 运行、IM 消息处理和会话通知都基于 asyncio：

- `_agent_tasks` / `_agent_queues` 把 Agent 执行与 SSE 连接分开
- `notifications.py` 用进程内发布订阅推送会话列表更新
- 飞书使用长连接服务接收事件

---

## 8. 工具与技能

工具是可执行能力，技能是指导 Agent 完成多步骤任务的说明书。系统提示词要求 Agent 在开始任务前先检查可用技能，匹配后再读取对应 `SKILL.md`。

### 8.1 四层工具

| 层级 | 代表能力 | 执行位置 |
|---|---|---|
| 内置工具 | `web_search`、`web_crawl` | backend 进程，HTTP 调用 websearch |
| ToolUniverse | `tooluniverse_search`、`tooluniverse_info`、`tooluniverse_run` | backend 进程内 SDK |
| 沙箱工具 | `read_file`、`write_file`、`execute`、`shell` | sandbox REST |
| 自定义 `@tool` | `Tools/` 目录中的 Python 函数 | AST 扫描后，在 sandbox 内由 `_tool_runner.py` 执行 |

自定义工具的加载方式：

1. backend 扫描 `Tools/` 中带 `@tool` 的函数。
2. 目录变化由 `dir_watcher` 触发热加载。
3. 真正执行时通过 sandbox `/v1/shell/exec` 调用，避免 backend 与 sandbox 的 Python 依赖不一致。
4. 用户可在 Mongo `blocked_tools` 中屏蔽指定工具。

沙箱内脚本不能直接 `import` Agent 工具。正确数据流是：Agent 先用工具取数，再把结果写入工作区，最后让沙箱脚本读取这些文件。

### 8.2 技能分层

| 位置 | Agent 虚拟路径 | 管理方式 |
|---|---|---|
| `ScienceClaw/backend/builtin_skills/` | `/builtin-skills/` | 随镜像发布，始终加载 |
| 仓库根目录 `Skills/` | `/skills/` | 可安装、屏蔽、删除 |

当前内置技能：

- `pdf`、`docx`、`pptx`、`xlsx`
- `tooluniverse`
- `tool-creator`、`skill-creator`、`find-skills`
- `feishu-setup`

当前仓库自带的外置技能：

- `deep-research`
- `brainstorming`
- `writing-plans`
- `copywriting`
- `read-github`
- `weather`

外置技能保存需要经过工作区，再由前端确认 `propose_skill_save`。用户屏蔽列表存在 Mongo `blocked_skills`。

---

## 9. 卫星服务

### 9.1 sandbox

`ScienceClaw/sandbox` 基于 all-in-one-sandbox 镜像，额外安装文档处理、中文字体和科研 Python 依赖，并放入：

- `seekr_sdk.py`：沙箱内访问 websearch
- `tool_runner.py`：执行自定义工具

backend 通过 `SANDBOX_REST_URL=http://sandbox:8080` 调用它。前端如需查看浏览器画面，会走 noVNC。

### 9.2 websearch 与 searxng

`websearch` 是自托管的搜索与爬取服务，用来替代外部搜索 API。

| 方法 | 路径 | 行为 |
|---|---|---|
| `POST` | `/web_search` | 只返回 SearXNG 检索结果 |
| `POST` | `/search` | 检索后再抓取页面 |
| `POST` | `/crawl_urls` | 按 URL 列表抓取 |

请求需要 `apikey` 头。SearXNG 配置来自 `ScienceClaw/websearch/config/settings.yml`。backend 的 `web_search` / `web_crawl` 以及 sandbox 内脚本都可以访问该服务。

### 9.3 task-service

`ScienceClaw/task-service` 独立部署，包含三个进程：

| 进程 | 命令 | 职责 |
|---|---|---|
| `scheduler_api` | `uvicorn app.main:app --port 8001` | 任务与 webhook API |
| `celery_worker` | `celery -A app.celery_app worker` | 执行到期任务 |
| `celery_beat` | `celery -A app.celery_app beat` | 周期扫描 |

主要接口没有 `/api` 前缀。前端访问时先走 `/task-service`，代理层会剥掉该前缀。

| 能力 | 路径 |
|---|---|
| 健康检查 | `GET /health` |
| 任务 CRUD | `/tasks`、`/tasks/{id}`、`/tasks/{id}/runs` |
| 校验日程 | `POST /tasks/validate-schedule` |
| 验证 webhook | `POST /tasks/verify-webhook` |
| 托管 webhook | `/webhooks/*` |

它与 backend 的关系有两条：

- 执行任务：`POST {CHAT_SERVICE_URL}/api/v1/chat`
- 解析日程：`POST {CHAT_SERVICE_URL}/api/v1/task/parse-schedule`

---

## 10. 前端架构

前端位于 `ScienceClaw/frontend/`，技术栈为 Vue 3、TypeScript、Vite、Tailwind CSS。

### 10.1 路由

路由集中定义在 `src/main.ts`：

| 路径 | 页面 | 说明 |
|---|---|---|
| `/`、`/home`、`/chat` | `HomePage` | 新会话首页 |
| `/chat/:sessionId` | `ChatPage` | 会话与 SSE |
| `/chat/skills`、`/chat/skills/:skillName` | 技能库 | 查看与管理技能 |
| `/chat/tools`、`/chat/tools/:toolName` | 工具库 | 自定义工具 |
| `/chat/science-tools/:toolName` | 科研工具详情 | ToolUniverse |
| `/chat/tasks` | `TasksPage` | 定时任务 |
| `/share/:sessionId` | `SharePage` | 只读分享 |
| `/login` | `LoginPage` | 登录注册 |

`/chat` 下的页面使用 `MainLayout`：左侧会话与导航，中间主内容，右侧文件面板。工具面板、文件面板、活动面板互斥显示。

### 10.2 状态与通信

前端没有使用 Pinia。全局状态放在 composable 和模块级 `ref` 中，例如 `useAuth`、`usePendingChat`、`useFilePanel`。跨组件面板切换通过 mitt 事件总线完成。

通信分两套客户端：

- 主 API：`src/api/client.ts`，Axios + SSE，基址为 `/api/v1`
- 任务服务：`src/api/tasks.ts`，基址为 `/task-service`

开发态代理见 `vite.config.ts`，发布态代理见 `nginx.conf`。聊天和会话通知使用 SSE；浏览器画面使用 noVNC 的 WebSocket。

### 10.3 会话恢复

进入已有会话时，`ChatPage` 会先拉取历史 `events` 并重放。如果会话仍在运行，则带重连标记继续订阅 SSE。用户也可以从分享页只读查看同一套事件流。

---

## 11. 数据存储

### 11.1 MongoDB

backend 与 task-service 共用数据库 `ai_agent`。

| 集合 | 写入方 | 内容 |
|---|---|---|
| `users` | backend | 用户与密码哈希 |
| `user_sessions` | backend | 登录 token 与过期时间 |
| `sessions` | backend | 会话元数据、plan、events、来源、状态 |
| `models` | backend | 用户与系统 LLM 配置 |
| `task_settings` | backend | 每用户 Agent 运行参数 |
| `blocked_skills` / `blocked_tools` | backend | 用户屏蔽列表 |
| `im_system_settings` | backend | 全局 IM 配置 |
| `im_user_bindings` / `im_chat_sessions` / `im_message_dedup` / `im_bind_challenges` | backend | IM 绑定、会话映射、消息去重、绑定码 |
| `tasks` / `task_runs` / `webhooks` | task-service | 定时任务、执行历史、通知配置 |

`session_events` 集合保留了索引定义，当前会话事件主要存放在 `sessions.events` 数组中。

### 11.2 工作区

`WORKSPACE_DIR` 默认为 `/home/scienceclaw`，对应宿主机 `./workspace`。典型内容包括：

- `{session_id}/`：会话工作目录
- `planner.md`、`CONTEXT.md`
- `research_data/`：大体量工具结果
- `_memory/{user_id}/AGENTS.md`：用户级记忆

### 11.3 Redis

Redis 只作为 Celery 的 broker / backend，backend 自身不依赖 Redis。

---

## 12. 关键配置

backend 主要读取环境变量，开发态也可从 `.env` 加载。

| 变量 | 含义 |
|---|---|
| `DS_API_KEY` / `DS_URL` / `DS_MODEL` | 默认 LLM |
| `MONGODB_HOST` / `PORT` / `USER` / `PASSWORD` / `DB` | MongoDB 连接 |
| `WORKSPACE_DIR` | 共享工作区 |
| `SANDBOX_REST_URL` | 沙箱 REST 地址 |
| `WEBSEARCH_BASE_URL` / `WEBSEARCH_API_KEY` | 搜索服务 |
| `TASK_SERVICE_API_KEY` | 保护 `/api/v1/chat` 与日程解析接口 |
| `IM_INTERNAL_TOKEN` | 保护沙箱调用的飞书内部配置接口 |
| `REGISTRATION_ENABLED` | 是否允许自助注册，默认 `true` |
| `AUTH_PROVIDER` | `local` 或 `none` |
| `BOOTSTRAP_ADMIN_*` | 初始管理员 |
| `IM_ENABLED` / `LARK_*` | IM 开关与飞书应用凭证 |
| `BUILTIN_SKILLS_DIR` / `EXTERNAL_SKILLS_DIR` | 技能目录 |
| `DIAGNOSTIC_MODE` | 记录 Agent 每步 LLM 上下文 |

task-service 还需要 `REDIS_URL`、`CHAT_SERVICE_URL`、`CHAT_SERVICE_API_KEY`。前端开发代理读取 `BACKEND_URL` 和 `TASK_SERVICE_URL`。

LLM 也可以在登录后的「设置 → 模型配置」中写入 Mongo，不必只依赖 Compose 里的默认环境变量。

---

## 13. 二次开发时的切入点

| 目标 | 建议入口 |
|---|---|
| 改对话协议或 SSE 事件 | `backend/route/sessions.py`、`backend/deepagent/runner.py`、`frontend/src/pages/ChatPage.vue` |
| 增加内置工具 | `backend/deepagent/tools.py` |
| 增加自定义工具 | 仓库根目录 `Tools/` |
| 增加技能 | `backend/builtin_skills/` 或根目录 `Skills/` |
| 调整沙箱文件与执行行为 | `backend/deepagent/full_sandbox_backend.py`、`sandbox/` |
| 改搜索实现 | `backend/deepagent/tools.py`、`websearch/` |
| 改定时任务 | `task-service/`、`backend/route/chat.py` |
| 改前端页面 | `frontend/src/pages/`、`frontend/src/main.ts` |
| 改部署拓扑 | 根目录三份 Compose 文件 |

---

## 14. 阅读代码时的注意点

1. 产品 README 中的架构图是总览，具体实现以 `deepagent/`、`route/sessions.py` 和 Compose 文件为准。
2. 主 Agent 路径当前通过 sandbox REST 执行文件和命令，不再把 MCP sandbox 工具挂到 DeepAgents 主工具列表。
3. 前端 README 仍可能保留早期页面结构描述，实际路由以 `frontend/src/main.ts` 为准。
4. 开发态 backend 会挂载源码并启用热重载；release 部署只使用镜像内代码。
5. 沙箱与 backend 必须挂载同一份 `workspace`，否则会出现“后端看得到、沙箱读不到”或相反的文件不一致。
