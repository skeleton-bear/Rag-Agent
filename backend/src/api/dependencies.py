"""
API依赖注入 - ✅ 已完成
管理服务实例的创建和依赖注入
"""

from typing import Dict, Any, Optional
from fastapi import Depends, HTTPException, status
from functools import lru_cache

from ..services.file_service import file_service
from ..services.rag_service import rag_service  
from ..services.llm_service import llm_service
from ..services.search_service import search_service
from ..agents.file_search_agent import FileSearchAgent
from ..agents.qa_agent import QAAgent
from ..agents.file_manager_agent import FileManagerAgent
from ..core.file_monitor import file_monitor
from ..core.retriever import retriever, initialize_retriever
from ..core.mcp_tools import mcp_manager
from ..utils.config import get_config
from loguru import logger


class ServiceContainer:
    """服务容器 - ✅ 已完成"""
    
    def __init__(self):
        """初始化服务容器"""
        self._initialized = False
        self._services: Dict[str, Any] = {}
        self._agents: Dict[str, Any] = {}
    
    async def initialize(self):
        """初始化所有服务"""
        if self._initialized:
            return
        
        try:
            logger.info("开始初始化服务容器...")
            
            # 获取配置
            config = get_config_cached()
            
            # 初始化服务实例
            self._services = {
                "file_service": file_service,
                "rag_service": rag_service,
                "llm_service": llm_service,
                "search_service": search_service,
                "file_monitor": file_monitor,
                "mcp_manager": mcp_manager
            }
            
            # 初始化检索器
            initialize_retriever(search_service, llm_service)
            self._services["retriever"] = retriever
            
            # 初始化Agents
            self._agents = {
                "file_search_agent": FileSearchAgent(llm_service, search_service),
                "qa_agent": QAAgent(llm_service, rag_service),
                "file_manager_agent": FileManagerAgent(file_service, llm_service)
            }
            
            # 配置服务之间的依赖关系
            await self._setup_service_dependencies()
            
            # 启动必要的后台服务
            await self._start_background_services()
            
            self._initialized = True
            logger.info("服务容器初始化完成")
            
        except Exception as e:
            logger.error(f"服务容器初始化失败: {e}")
            raise
    
    async def _setup_service_dependencies(self):
        """设置服务依赖关系"""
        try:
            # 设置搜索服务的依赖
            search_service.file_service = file_service
            search_service.rag_service = rag_service
            
            # 设置RAG服务的LLM依赖
            if not rag_service.llm_service:
                rag_service.llm_service = llm_service
            
            logger.info("服务依赖关系配置完成")
            
        except Exception as e:
            logger.error(f"设置服务依赖失败: {e}")
            raise
    
    async def _start_background_services(self):
        """启动后台服务"""
        try:
            # 可以在这里启动文件监控等后台服务
            # 注意：不在这里自动启动监控，而是通过API端点控制
            logger.info("后台服务启动检查完成")
            
        except Exception as e:
            logger.error(f"启动后台服务失败: {e}")
            raise
    
    def get_service(self, service_name: str):
        """获取服务实例"""
        if not self._initialized:
            raise RuntimeError("服务容器未初始化")
        
        service = self._services.get(service_name)
        if not service:
            raise ValueError(f"未找到服务: {service_name}")
        
        return service
    
    def get_agent(self, agent_name: str):
        """获取Agent实例"""
        if not self._initialized:
            raise RuntimeError("服务容器未初始化")
        
        agent = self._agents.get(agent_name)
        if not agent:
            raise ValueError(f"未找到Agent: {agent_name}")
        
        return agent
    
    def get_all_services(self) -> Dict[str, Any]:
        """获取所有服务"""
        if not self._initialized:
            raise RuntimeError("服务容器未初始化")
        
        return {**self._services, **self._agents}
    
    async def shutdown(self):
        """关闭服务容器"""
        try:
            logger.info("开始关闭服务容器...")
            
            # 停止文件监控
            await file_monitor.stop_monitoring()
            
            # 关闭LLM服务
            await llm_service.close()
            
            # 清理其他资源
            search_service.clear_cache()
            
            self._initialized = False
            logger.info("服务容器关闭完成")
            
        except Exception as e:
            logger.error(f"关闭服务容器失败: {e}")


# 全局服务容器实例
service_container = ServiceContainer()


# FastAPI依赖注入函数

@lru_cache()
def get_config_cached():
    """获取配置"""
    from ..utils.config import get_config
    return get_config()


async def get_services() -> ServiceContainer:
    """获取服务容器"""
    if not service_container._initialized:
        await service_container.initialize()
    return service_container


async def get_file_service():
    """获取文件服务"""
    container = await get_services()
    return container.get_service("file_service")


async def get_rag_service():
    """获取RAG服务"""
    container = await get_services()
    return container.get_service("rag_service")


async def get_llm_service():
    """获取LLM服务"""
    container = await get_services()
    return container.get_service("llm_service")


async def get_search_service():
    """获取搜索服务"""
    container = await get_services()
    return container.get_service("search_service")


async def get_file_search_agent():
    """获取文件搜索Agent"""
    container = await get_services()
    return container.get_agent("file_search_agent")


async def get_qa_agent():
    """获取问答Agent"""
    container = await get_services()
    return container.get_agent("qa_agent")


async def get_file_manager_agent():
    """获取文件管理Agent"""
    container = await get_services()
    return container.get_agent("file_manager_agent")


async def get_file_monitor():
    """获取文件监控器"""
    container = await get_services()
    return container.get_service("file_monitor")


async def get_retriever():
    """获取检索器"""
    container = await get_services()
    return container.get_service("retriever")


async def get_mcp_manager():
    """获取MCP管理器"""
    container = await get_services()
    return container.get_service("mcp_manager")


# 权限验证（简化版本，无需复杂认证）
async def verify_api_access():
    """验证API访问权限（简化版本）"""
    # 在实际应用中，这里可以添加API密钥验证等
    # 当前版本保持简单，直接返回True
    return True


# 请求验证依赖
async def validate_request(authorized: bool = Depends(verify_api_access)):
    """验证请求"""
    if not authorized:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未授权的访问"
        )
    return True
