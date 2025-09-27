"""
配置管理工具 - ✅ 已完成
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from ..models.config_models import (
    AppConfig,
    ModelConfig,
    VectorDBConfig,
    FileMonitorConfig,
    SearchConfig,
    DatabaseConfig,
    MCPConfig,
    LLMProvider,
    VectorDBProvider
)


class ConfigManager:
    """配置管理器 - ✅ 已完成"""
    
    def __init__(self, config_path: Optional[str] = None):
        """初始化配置管理器
        
        Args:
            config_path: 配置文件路径
        """
        self.config_path = config_path or self._find_config_file()
        self._config_data: Optional[Dict[str, Any]] = None
        self._app_config: Optional[AppConfig] = None
    
    def _find_config_file(self) -> str:
        """查找配置文件路径"""
        # 查找顺序：环境变量 -> 当前目录 -> 上级目录 -> config目录
        env_path = os.getenv("RAG_AGENT_CONFIG")
        if env_path and Path(env_path).exists():
            return env_path
        
        # 从当前文件开始向上查找
        current_dir = Path(__file__).parent
        for _ in range(5):  # 最多向上查找5级
            config_file = current_dir / "config" / "settings.yaml"
            if config_file.exists():
                return str(config_file)
            current_dir = current_dir.parent
        
        # 默认路径
        return "./config/settings.yaml"
    
    def load_config(self) -> Dict[str, Any]:
        """加载配置文件
        
        Returns:
            Dict[str, Any]: 配置数据
        """
        if self._config_data is not None:
            return self._config_data
        
        config_path = Path(self.config_path)
        if not config_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {config_path}")
        
        with open(config_path, 'r', encoding='utf-8') as f:
            self._config_data = yaml.safe_load(f)
        
        return self._config_data
    
    def get_app_config(self) -> AppConfig:
        """获取应用配置对象
        
        Returns:
            AppConfig: 应用配置
        """
        if self._app_config is not None:
            return self._app_config
        
        config_data = self.load_config()
        
        # 解析LLM配置
        llm_data = config_data.get('llm', {})
        llm_config = ModelConfig(
            provider=LLMProvider(llm_data.get('provider', 'qwen')),
            model_name=llm_data.get('model_name', 'qwen2.5:7b'),
            api_key=llm_data.get('api_key'),
            base_url=llm_data.get('base_url'),
            temperature=llm_data.get('temperature', 0.7),
            max_tokens=llm_data.get('max_tokens', 2048),
            timeout=llm_data.get('timeout', 30)
        )
        
        # 解析向量数据库配置
        vector_db_data = config_data.get('vector_db', {})
        vector_db_config = VectorDBConfig(
            provider=VectorDBProvider(vector_db_data.get('provider', 'chroma')),
            persist_directory=vector_db_data.get('persist_directory', './data/vector_db'),
            collection_name=vector_db_data.get('collection_name', 'documents'),
            embedding_model=vector_db_data.get('embedding_model', 'sentence-transformers/all-MiniLM-L6-v2'),
            chunk_size=vector_db_data.get('chunk_size', 1000),
            chunk_overlap=vector_db_data.get('chunk_overlap', 200)
        )
        
        # 解析文件监控配置
        file_monitor_data = config_data.get('file_monitor', {})
        file_monitor_config = FileMonitorConfig(
            watch_paths=file_monitor_data.get('watch_paths', []),
            ignore_patterns=file_monitor_data.get('ignore_patterns', []),
            max_file_size=file_monitor_data.get('max_file_size', 104857600),
            scan_interval=file_monitor_data.get('scan_interval', 300)
        )
        
        # 解析搜索配置
        search_data = config_data.get('search', {})
        search_config = SearchConfig(
            max_results=search_data.get('max_results', 50),
            semantic_weight=search_data.get('semantic_weight', 0.7),
            keyword_weight=search_data.get('keyword_weight', 0.3),
            rerank_top_k=search_data.get('rerank_top_k', 10)
        )
        
        # 解析数据库配置
        database_data = config_data.get('database', {})
        database_config = DatabaseConfig(
            url=database_data.get('url', 'sqlite+aiosqlite:///./data/sqlite/app.db'),
            echo=database_data.get('echo', False),
            pool_size=database_data.get('pool_size', 5),
            max_overflow=database_data.get('max_overflow', 10)
        )
        
        # 解析MCP配置
        mcp_data = config_data.get('mcp', {})
        mcp_config = MCPConfig(
            enabled=mcp_data.get('enabled', True),
            server_name=mcp_data.get('server_name', 'rag-agent-tools'),
            file_operations=mcp_data.get('tools', {}).get('file_operations', True),
            search_operations=mcp_data.get('tools', {}).get('search_operations', True),
            rag_operations=mcp_data.get('tools', {}).get('rag_operations', True),
            stdio_mode=mcp_data.get('stdio_mode', True)
        )
        
        # 解析应用配置
        app_data = config_data.get('app', {})
        self._app_config = AppConfig(
            name=app_data.get('name', 'RAG Agent'),
            version=app_data.get('version', '1.0.0'),
            debug=app_data.get('debug', False),
            host=app_data.get('host', '0.0.0.0'),
            port=app_data.get('port', 8000),
            llm=llm_config,
            vector_db=vector_db_config,
            file_monitor=file_monitor_config,
            search=search_config,
            database=database_config,
            mcp=mcp_config
        )
        
        return self._app_config
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值
        
        Args:
            key: 配置键，支持点号分隔的嵌套键
            default: 默认值
            
        Returns:
            Any: 配置值
        """
        config_data = self.load_config()
        
        keys = key.split('.')
        value = config_data
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key: str, value: Any):
        """设置配置值
        
        Args:
            key: 配置键
            value: 配置值
        """
        config_data = self.load_config()
        
        keys = key.split('.')
        current = config_data
        
        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            current = current[k]
        
        current[keys[-1]] = value
        
        # 重置缓存
        self._app_config = None
    
    def save_config(self):
        """保存配置到文件"""
        if self._config_data is None:
            return
        
        with open(self.config_path, 'w', encoding='utf-8') as f:
            yaml.safe_dump(self._config_data, f, default_flow_style=False, allow_unicode=True)


# 全局配置管理器实例
config_manager = ConfigManager()


def get_config() -> AppConfig:
    """获取应用配置
    
    Returns:
        AppConfig: 应用配置对象
    """
    return config_manager.get_app_config()


def get_setting(key: str, default: Any = None) -> Any:
    """获取配置项
    
    Args:
        key: 配置键
        default: 默认值
        
    Returns:
        Any: 配置值
    """
    return config_manager.get(key, default)
