#!/usr/bin/env python3
"""
MCP服务器启动脚本
运行此脚本以启动RAG Agent的MCP工具服务器
"""

import asyncio
import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "backend" / "src"))

from utils.config import get_config
from core.mcp_tools import start_mcp_server
from loguru import logger


async def main():
    """主函数"""
    try:
        # 加载配置
        config = get_config()
        
        if not config.mcp.enabled:
            logger.info("MCP server is disabled in configuration")
            return
        
        logger.info(f"Starting MCP server: {config.mcp.server_name}")
        
        # 这里需要初始化服务实例
        # 在实际项目中，这些服务会从依赖注入容器中获取
        file_service = None  # 待实现
        search_service = None  # 待实现
        rag_service = None  # 待实现
        
        # 启动MCP服务器
        await start_mcp_server(file_service, search_service, rag_service)
        
    except KeyboardInterrupt:
        logger.info("MCP server stopped by user")
    except Exception as e:
        logger.error(f"Failed to start MCP server: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
