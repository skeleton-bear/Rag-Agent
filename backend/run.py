#!/usr/bin/env python3
"""
RAG Agent后端启动脚本 - ✅ 已完成
"""

import asyncio
import uvicorn
import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from loguru import logger


def setup_logging():
    """设置日志"""
    # 移除默认的日志处理器
    logger.remove()
    
    # 添加控制台日志
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="INFO"
    )
    
    # 添加文件日志
    log_dir = project_root / "logs"
    log_dir.mkdir(exist_ok=True)
    
    logger.add(
        log_dir / "rag_agent.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="DEBUG",
        rotation="1 day",
        retention="7 days",
        compression="gz"
    )


def main():
    """主函数"""
    # 设置日志
    setup_logging()
    
    logger.info("启动RAG Agent后端服务...")
    
    try:
        # 检查环境
        python_version = sys.version_info
        if python_version < (3, 11):
            logger.error(f"Python版本过低: {python_version}. 需要Python 3.11+")
            sys.exit(1)
        
        logger.info(f"Python版本: {python_version.major}.{python_version.minor}.{python_version.micro}")
        
        # 检查必要的目录
        config_dir = project_root.parent / "config"
        if not config_dir.exists():
            logger.warning(f"配置目录不存在: {config_dir}")
        
        # 启动FastAPI应用
        logger.info("启动FastAPI服务器...")
        
        uvicorn.run(
            "src.api.main:app",
            host="0.0.0.0",
            port=8000,
            reload=False,  # 生产环境不使用自动重载
            log_level="info",
            access_log=True,
            loop="asyncio"
        )
        
    except KeyboardInterrupt:
        logger.info("收到中断信号，正在关闭服务...")
    except Exception as e:
        logger.error(f"服务启动失败: {e}")
        sys.exit(1)
    finally:
        logger.info("RAG Agent后端服务已关闭")


if __name__ == "__main__":
    main()

