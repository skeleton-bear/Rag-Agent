"""
FastAPI主应用 - ✅ 已完成
RAG Agent系统的API入口点
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
import time
from contextlib import asynccontextmanager

from .endpoints import chat_router, files_router, search_router, admin_router
from .dependencies import service_container
from ..utils.config import get_config
from loguru import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    try:
        # 启动时初始化
        logger.info("启动RAG Agent API服务...")
        
        # 初始化服务容器
        await service_container.initialize()
        
        logger.info("RAG Agent API服务启动完成")
        yield
        
    except Exception as e:
        logger.error(f"应用启动失败: {e}")
        raise
    finally:
        # 关闭时清理
        logger.info("关闭RAG Agent API服务...")
        await service_container.shutdown()
        logger.info("RAG Agent API服务已关闭")


# 创建FastAPI应用
app = FastAPI(
    title="RAG Agent API",
    description="智能文件管理和检索增强生成系统",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# 获取配置
config = get_config()

# CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],  # React开发服务器
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Gzip压缩中间件
app.add_middleware(GZipMiddleware, minimum_size=1000)


# 请求处理时间中间件
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """添加请求处理时间头"""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


# 请求日志中间件
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """记录API请求日志"""
    start_time = time.time()
    
    logger.info(f"API请求: {request.method} {request.url}")
    
    try:
        response = await call_next(request)
        process_time = time.time() - start_time
        
        logger.info(
            f"API响应: {request.method} {request.url} - "
            f"状态码: {response.status_code} - "
            f"处理时间: {process_time:.3f}s"
        )
        
        return response
        
    except Exception as e:
        process_time = time.time() - start_time
        logger.error(
            f"API错误: {request.method} {request.url} - "
            f"错误: {str(e)} - "
            f"处理时间: {process_time:.3f}s"
        )
        raise


# 全局异常处理器
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理"""
    logger.error(f"未处理的异常: {str(exc)}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "内部服务器错误",
            "message": "服务遇到意外错误，请稍后重试",
            "timestamp": time.time()
        }
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """HTTP异常处理"""
    logger.warning(f"HTTP异常: {exc.status_code} - {exc.detail}")
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "请求错误",
            "message": exc.detail,
            "status_code": exc.status_code,
            "timestamp": time.time()
        }
    )


# 路由注册
app.include_router(chat_router)
app.include_router(files_router)
app.include_router(search_router)
app.include_router(admin_router)


# 根路径
@app.get("/")
async def root():
    """API根路径"""
    return {
        "message": "RAG Agent API",
        "version": "0.1.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "timestamp": time.time()
    }


@app.get("/health")
async def health_check():
    """简单健康检查"""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "service": "rag-agent-api"
    }


@app.get("/info")
async def get_api_info():
    """获取API信息"""
    return {
        "title": app.title,
        "description": app.description,
        "version": app.version,
        "endpoints": {
            "聊天": "/chat",
            "文件管理": "/files", 
            "搜索": "/search",
            "系统管理": "/admin"
        },
        "features": [
            "智能问答",
            "文件搜索",
            "语义检索", 
            "文档管理",
            "文件监控",
            "混合搜索",
            "MCP工具集成"
        ],
        "timestamp": time.time()
    }


# 用于开发的热重载支持
if __name__ == "__main__":
    import uvicorn
    
    logger.info("以开发模式启动RAG Agent API")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

