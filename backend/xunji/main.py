from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from xunji.api.routes import router
from xunji.wiring import wire

container = wire()

app = FastAPI(
    title="循迹 Xunji",
    version="0.1.0",
    summary="Visual studio for watching a small agent run, step by step.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.state.settings = container.settings
app.state.tools = container.tools
app.state.runs = container.runs
app.include_router(router, prefix="/api")


@app.get("/")
def root() -> dict[str, str]:
    return {
        "service": "xunji",
        "health": "/api/health",
        "examples": "/api/examples",
        "ui": "http://127.0.0.1:4178",
    }
