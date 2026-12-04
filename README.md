# 循迹 Xunji

一个很小的、自托管的可视化智能体学习台。在画布上拼一条工作流，运行它，并按步骤看见推理、工具调用、观察、分支和短期记忆。

A small self-hosted studio for learning how an agent runs. Compose a workflow on a canvas, execute it, and watch the trace: thought, tool call, observation, branch, and short-term memory.

这次只搭可扩展的地基，不是一门完整课程，也不是 Dify 的克隆。插件市场、复杂沙箱、多租户、LLMOps、QQ / TTS、成套对照实验都不在范围内。

## English quick start

Requirements: Python 3.11+, Node.js 20+.

```bash
# terminal 1 — API on http://127.0.0.1:8741
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn xunji.main:app --host 127.0.0.1 --port 8741

# terminal 2 — UI on http://127.0.0.1:4178
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:4178. The **分支与工具** example is already on the canvas. Press **运行**. The mock model needs no GPU. Switch the model menu to **OpenAI 兼容接口** and point it at Ollama (`http://127.0.0.1:11434/v1`) when you want a real model.

Docker, from the repo root: `docker compose up --build`, then open http://127.0.0.1:4178.

## 本地运行

需要 Python 3.11+ 和 Node.js 20+。两个进程分开起，前端把 `/api` 代理到后端。

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
uvicorn xunji.main:app --host 127.0.0.1 --port 8741
```

```bash
cd frontend
npm install
npm run dev
```

打开 [http://127.0.0.1:4178](http://127.0.0.1:4178)。

画布上默认是「分支与工具」。问题已经填好：`12 * 8 + 3 等于多少？`。按 **运行**。模拟模型会判断、走上计算器、留下观察，再给出「结果是 99。」。把问题换成「什么是智能体」，同一次图会走分支的「否」。

另外三个示例：

| 示例 | 在看什么 |
| --- | --- |
| 分支与工具 | 判断、条件边、显式工具节点、总结 |
| Agent 循环 | 在一个节点里按轮次看思考、行动和观察 |
| 模型内的工具循环 | 画布只有输入 / 模型 / 结束，工具调用发生在模型节点内部 |
| 短期记忆 | 一个节点写入，后面的模型读到 |
| 直接问答 | 最短的一条路 |

左侧可以继续加节点、改提示词和连线。选中节点后在检查器里编辑。`Backspace` 删除选中的节点或连线（焦点在输入框里时不会删）。

测试：

```bash
cd backend
pytest
```

## Windows 与 WSL

不必为了这个项目安装 WSL。在 Windows 上直接装 Python 和 Node，用上面的两个终端即可。PowerShell 里激活虚拟环境是：

```powershell
.\.venv\Scripts\Activate.ps1
```

Docker 是另一条路，适合不想在系统里装 Python 的时候：

```bash
docker compose up --build
```

然后打开 http://127.0.0.1:4178。Docker Desktop 建议使用 WSL2 引擎，这是 Docker 自己的要求，不是循迹的要求。

如果 Ollama 跑在 Windows 上，而后端跑在 WSL 里：近期 Windows 会把 `localhost` 在 WSL 和 Windows 之间互通，`http://127.0.0.1:11434/v1` 通常就能用。如果不通，在跑 Ollama 的环境里设置 `OLLAMA_HOST=0.0.0.0:11434`，并确认防火墙放行 11434。

如果后端在 Docker 里、Ollama 在宿主机上，compose 已经把 `host.docker.internal` 指到宿主机，默认基址是 `http://host.docker.internal:11434/v1`。可以用仓库根目录的 `.env` 覆盖（见 `.env.example`）。本地不用 Docker 时，把同样的变量写进 `backend/.env`，或直接导出到环境里。界面里填写的地址优先于这些默认值。

显卡不归这个程序管。循迹只调用 OpenAI 兼容的 HTTP 接口；在 RTX 4090 上跑模型是 Ollama（或 vLLM）的事。

## 架构

```mermaid
flowchart LR
  subgraph ui [Frontend]
    Canvas[canvas 编排]
    Trace[轨迹视图]
  end
  subgraph api [FastAPI]
    Routes[HTTP]
    Runs[运行服务]
  end
  Canvas --> Routes
  Trace --> Routes
  Routes --> Runs
  Runs --> Engine[执行引擎]
  Runs --> Adapter[模型适配器]
  Runs --> Memory[短期记忆]
  Engine --> Tools[工具注册表]
  Engine --> Executors[节点执行器]
```

前端负责画布和轨迹。后端负责执行。引擎只依赖接口，不依赖某一个模型或工具。

画布上的 Agent 节点不自己写循环。它把目标交给 `xunji/kernel` 里的 Runtime：读 State，调用 Decision（模型或规则），需要时经 Executor 和 Dispatcher 调用工具，观察写回 State。界面左侧的「架构」用中文说明这些模块，并用同一次运行标出谁参与了、交换了什么。

| 模块 | 位置 | 稳定接口 |
| --- | --- | --- |
| 契约 | `backend/xunji/contracts` | `ChatModel`、`Tool`、`MemoryStore`、`TraceEvent`、图文档 |
| 执行引擎 | `backend/xunji/engine` | `execute_graph`。按边往下走，分支看 `true` / `false` 出口 |
| Agent 内核 | `backend/xunji/kernel` | Runtime、State、Decision、Executor、Context、Prompt、History、Memory |
| 模型适配器 | `backend/xunji/adapters` | `MockChatModel`、`OpenAICompatibleChatModel`，在 `factory.py` 里选择 |
| 工具 | `backend/xunji/tools` | `ToolRegistry.register` |
| 短期记忆 | `backend/xunji/memory` | 一次运行一份 `InRunMemory` |
| 示例图 | `backend/xunji/canvas` | 教学用的图，不是执行器 |
| 运行与轨迹 | `backend/xunji/runs` | 保存事件，用 SSE 推给界面 |
| 画布 | `frontend/src/modules/canvas` | React Flow 节点、连线、检查器 |
| 轨迹 | `frontend/src/modules/trace` | 只渲染事件，不执行图 |
| 编排 | `frontend/src/modules/studio` | 把画布、运行和轨迹拼在一起 |

节点类型都有执行器：`input`、`llm`、`tool`、`branch`、`memory`、`end`。引擎沿一条活动路径往下走。一个节点分出多条边时按顺序执行，没有汇合等待。环会被步数上限停住（默认 24 步，同一节点最多 3 次）。

分支只比较三种安全条件：JSON 字段相等、文本包含、值为真。计算器只接受数字和 `+ - * / // % **` 与括号，用语法树求值，不执行任意代码。

## 扩展

新增一个工具：写一个带 `spec` 和 `async invoke` 的对象，在 `xunji/tools/bootstrap.py` 里 `register`。引擎和节点执行器都不用改。检查器会从 `GET /api/tools` 读到它。

```python
class ReverseTool:
    spec = ToolSpec(
        name="reverse",
        description="把文本倒过来。",
        parameters={
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
    )

    async def invoke(self, arguments):
        text = str(arguments.get("text", ""))
        return ToolResult(output=text[::-1], data={"text": text[::-1]})
```

更换模型：实现 `complete(messages, *, tools=None, temperature=None) -> ModelTurn`，在 `xunji/adapters/factory.py` 里按 `provider` 返回它。执行循环仍然只看见 `ChatModel`。OpenAI 兼容适配器已经能打到 Ollama、vLLM 或官方接口；它会读取 `reasoning` / `reasoning_content`，也会把 `<think>` 拆成思考。

更换记忆：实现 `write` / `read` / `render`，在 `xunji/runs/service.py` 里换成你的工厂。节点执行器只调用这三个方法。

新增一种节点：加一个执行器，在 `xunji/engine/registry.py` 的 `build_executor_registry` 里登记，再在前端的 `nodeMeta` 和 `flowNodeTypes` 里补一格。`runner.py` 不用出现这个类型的名字。

## API

| 方法 | 路径 | 作用 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查 |
| GET | `/api/meta` | 节点类型和模型默认地址，不含密钥 |
| GET | `/api/examples` | 示例图 |
| GET | `/api/tools` | 已注册工具 |
| POST | `/api/runs` | 提交整张图并开始运行 |
| GET | `/api/runs/{id}` | 状态、最终回答、全部事件 |
| GET | `/api/runs/{id}/events` | SSE，`trace` 事件之后是 `done` |

运行体里的 `model.provider` 是 `mock` 或 `openai_compatible`。`pace_ms` 让模拟模型的步骤慢到能看清，真实模型默认几乎不额外等待。

## 不在这次范围内

插件市场、不可信代码的沙箱、多租户、完整的 LLMOps、QQ 机器人、语音、成套对照实验和课程文稿。图存在一次运行的请求里，重启进程后不会留下用户保存的图；示例写在代码里。
