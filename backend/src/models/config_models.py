"""
配置相关数据模型
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum


class LLMProvider(Enum):
    """LLM提供商枚举"""
    QWEN = "qwen"
    OLLAMA = "ollama"
    OPENAI = "openai"


class VectorDBProvider(Enum):
    """向量数据库提供商枚举"""
    CHROMA = "chroma"
    FAISS = "faiss"
    QDRANT = "qdrant"


@dataclass
class ModelConfig:
    """模型配置 - ✅ 已完成"""
    provider: LLMProvider
    model_name: str
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 2048
    timeout: int = 30
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'provider': self.provider.value,
            'model_name': self.model_name,
            'api_key': self.api_key,
            'base_url': self.base_url,
            'temperature': self.temperature,
            'max_tokens': self.max_tokens,
            'timeout': self.timeout
        }


@dataclass
class VectorDBConfig:
    """向量数据库配置 - ✅ 已完成"""
    provider: VectorDBProvider
    persist_directory: str
    collection_name: str
    embedding_model: str
    chunk_size: int = 1000
    chunk_overlap: int = 200
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'provider': self.provider.value,
            'persist_directory': self.persist_directory,
            'collection_name': self.collection_name,
            'embedding_model': self.embedding_model,
            'chunk_size': self.chunk_size,
            'chunk_overlap': self.chunk_overlap
        }


@dataclass
class FileMonitorConfig:
    """文件监控配置 - ✅ 已完成"""
    watch_paths: List[str]
    ignore_patterns: List[str] = field(default_factory=list)
    max_file_size: int = 104857600  # 100MB
    scan_interval: int = 300  # 5 minutes
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'watch_paths': self.watch_paths,
            'ignore_patterns': self.ignore_patterns,
            'max_file_size': self.max_file_size,
            'scan_interval': self.scan_interval
        }


@dataclass
class SearchConfig:
    """搜索配置 - ✅ 已完成"""
    max_results: int = 50
    semantic_weight: float = 0.7
    keyword_weight: float = 0.3
    rerank_top_k: int = 10
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'max_results': self.max_results,
            'semantic_weight': self.semantic_weight,
            'keyword_weight': self.keyword_weight,
            'rerank_top_k': self.rerank_top_k
        }


@dataclass
class DatabaseConfig:
    """数据库配置 - ✅ 已完成"""
    url: str
    echo: bool = False
    pool_size: int = 5
    max_overflow: int = 10
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'url': self.url,
            'echo': self.echo,
            'pool_size': self.pool_size,
            'max_overflow': self.max_overflow
        }


@dataclass
class MCPConfig:
    """MCP配置 - ✅ 已完成"""
    enabled: bool = True
    server_name: str = "rag-agent-tools"
    file_operations: bool = True
    search_operations: bool = True
    rag_operations: bool = True
    stdio_mode: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'enabled': self.enabled,
            'server_name': self.server_name,
            'file_operations': self.file_operations,
            'search_operations': self.search_operations,
            'rag_operations': self.rag_operations,
            'stdio_mode': self.stdio_mode
        }


@dataclass
class AppConfig:
    """应用配置 - ✅ 已完成"""
    name: str
    version: str
    llm: ModelConfig
    vector_db: VectorDBConfig
    file_monitor: FileMonitorConfig
    search: SearchConfig
    database: DatabaseConfig
    mcp: MCPConfig
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'name': self.name,
            'version': self.version,
            'debug': self.debug,
            'host': self.host,
            'port': self.port,
            'llm': self.llm.to_dict(),
            'vector_db': self.vector_db.to_dict(),
            'file_monitor': self.file_monitor.to_dict(),
            'search': self.search.to_dict(),
            'database': self.database.to_dict(),
            'mcp': self.mcp.to_dict()
        }
