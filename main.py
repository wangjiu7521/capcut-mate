from fastapi import FastAPI
import os
import socket
from src.router import v1_router
from src.utils.draft_downloader import download_draft
from src.utils.logger import logger
from src.middlewares import PrepareMiddleware, ResponseMiddleware


# 1. 创建 FastAPI 应用
app: FastAPI = FastAPI(title="CapCut Mate API", version="1.0")

# 2. 注册路由
app.include_router(router=v1_router, prefix="/openapi/capcut-mate", tags=["capcut-mate"])

# 3. 添加中间件
app.add_middleware(middleware_class=PrepareMiddleware)
# 注册统一响应处理中间件（注意顺序，应该在其他中间件之后注册）
app.add_middleware(middleware_class=ResponseMiddleware)

# 4. 打印所有路由
for r in app.routes:
    # 1. 取 HTTP 方法列表
    methods = getattr(r, "methods", None) or [getattr(r, "method", "WS")]
    # 2. 安全地取路径
    path = getattr(r, "path", "<unknown>")
    # 3. 安全地取函数名
    name = getattr(r, "name", "<unnamed>")
    logger.info("Route: %s %s -> %s", ",".join(sorted(methods)), path, name)

logger.info("CapCut Mate API")


def _is_port_available(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind((host, port))
            return True
        except OSError:
            return False


def _resolve_port(host: str, preferred_port: int, max_offset: int = 20) -> int:
    # Probe with loopback for wildcard hosts to avoid false negatives in some environments.
    probe_host = "127.0.0.1" if host in ("0.0.0.0", "::") else host
    if _is_port_available(probe_host, preferred_port):
        return preferred_port
    for offset in range(1, max_offset + 1):
        candidate = preferred_port + offset
        if _is_port_available(probe_host, candidate):
            logger.warning(
                "Port %d is in use, fallback to %d",
                preferred_port,
                candidate,
            )
            return candidate
    raise RuntimeError(
        f"No available port found in range {preferred_port}-{preferred_port + max_offset}"
    )


# 5. 启动
if __name__ == "__main__":
    import uvicorn
    host = os.getenv("HOST", "0.0.0.0")
    preferred_port = int(os.getenv("PORT", "30000"))
    port = _resolve_port(host, preferred_port)
    uvicorn.run(app, host=host, port=port, log_config=None, log_level="info")
