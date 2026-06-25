from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from .routers import user, store, menu, order, admin
from .database import engine, Base
from .migrations import ensure_order_confirmation_column, ensure_user_nickname_column

# 生命周期事件：在应用启动时自动创建数据库表结构（如果表不存在）
@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_user_nickname_column(engine)
    ensure_order_confirmation_column(engine)
    yield

app = FastAPI(title="OrderApp API", version="1.0.0", lifespan=lifespan)
static_dir = Path(__file__).resolve().parent.parent / "static"

# 允许跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局异常捕获
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=200, # 保持和前端约定的200状态码，由code区分
        content={"code": 500, "msg": str(exc), "data": None}
    )

app.include_router(user.router, prefix="/v1")
app.include_router(store.router, prefix="/v1")
app.include_router(menu.router, prefix="/v1")
app.include_router(order.router, prefix="/v1")
app.include_router(admin.router, prefix="/v1")
app.mount("/images", StaticFiles(directory=static_dir / "images"), name="images")

@app.get("/")
def root():
    return {"message": "Welcome to OrderApp API"}
