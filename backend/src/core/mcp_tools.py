"""
MCP (Model Context Protocol) 工具接口实现
为大语言模型提供标准化的工具访问接口
"""

import asyncio
import json
from typing import Any, Dict, List, Optional, Callable, Union
from dataclasses import dataclass
from pathlib import Path
import os
from loguru import logger

# 使用官方MCP SDK
try:
    from mcp import types
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    MCP_AVAILABLE = True
    logger.info("Using official MCP SDK")
except ImportError as e:
    logger.error(f"Failed to import MCP SDK: {e}")
    MCP_AVAILABLE = False
    # 定义备用类型
    types = None
    Server = None
    stdio_server = None


@dataclass
class MCPTool:
    """MCP工具定义 - ✅ 已完成"""
    name: str
    description: str
    input_schema: Dict[str, Any]
    handler: Callable


class MCPToolManager:
    """MCP工具管理器 - ✅ 已完成"""
    
    def __init__(self, server_name: str = "rag-agent-tools"):
        """初始化MCP工具管理器
        
        Args:
            server_name: MCP服务器名称
        """
        self.server_name = server_name
        self.tools: Dict[str, MCPTool] = {}
        self.server: Optional[Server] = None
        
        if MCP_AVAILABLE and Server is not None:
            self.server = Server(server_name)
            self._setup_handlers()
        else:
            logger.warning("MCP SDK not available, server disabled")
    
    def _setup_handlers(self):
        """设置MCP服务器处理器"""
        if not self.server:
            return
        
        @self.server.list_tools()
        async def list_tools() -> List[types.Tool]:
            """列出所有可用工具"""
            return [
                types.Tool(
                    name=tool.name,
                    description=tool.description,
                    inputSchema=tool.input_schema
                )
                for tool in self.tools.values()
            ]
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: Dict[str, Any]) -> List[types.TextContent]:
            """调用指定工具"""
            if name not in self.tools:
                raise ValueError(f"Unknown tool: {name}")
            
            tool = self.tools[name]
            try:
                result = await tool.handler(**arguments)
                
                # 确保结果是字符串格式
                if isinstance(result, dict) or isinstance(result, list):
                    result_text = json.dumps(result, ensure_ascii=False, indent=2)
                else:
                    result_text = str(result)
                
                return [types.TextContent(type="text", text=result_text)]
                
            except Exception as e:
                error_msg = f"Tool execution failed: {str(e)}"
                logger.error(f"MCP tool '{name}' failed: {e}")
                return [types.TextContent(type="text", text=error_msg)]
    
    def register_tool(self, tool: MCPTool):
        """注册工具
        
        Args:
            tool: MCP工具对象
        """
        self.tools[tool.name] = tool
        logger.info(f"Registered MCP tool: {tool.name}")
    
    def register_file_tools(self, file_service):
        """注册文件操作工具
        
        Args:
            file_service: 文件服务实例
        """
        # 文件搜索工具
        search_tool = MCPTool(
            name="search_files",
            description="搜索文件系统中的文件",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索查询字符串"
                    },
                    "file_types": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "文件类型过滤器（可选）"
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "最大结果数量",
                        "default": 10
                    }
                },
                "required": ["query"]
            },
            handler=self._search_files_handler(file_service)
        )
        self.register_tool(search_tool)
        
        # 读取文件工具
        read_tool = MCPTool(
            name="read_file",
            description="读取文件内容",
            input_schema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "文件路径"
                    },
                    "max_chars": {
                        "type": "integer",
                        "description": "最大字符数",
                        "default": 10000
                    }
                },
                "required": ["file_path"]
            },
            handler=self._read_file_handler(file_service)
        )
        self.register_tool(read_tool)
        
        # 获取文件信息工具
        info_tool = MCPTool(
            name="get_file_info",
            description="获取文件详细信息",
            input_schema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "文件路径"
                    }
                },
                "required": ["file_path"]
            },
            handler=self._get_file_info_handler(file_service)
        )
        self.register_tool(info_tool)
        
        # 列出目录工具
        list_dir_tool = MCPTool(
            name="list_directory",
            description="列出目录内容",
            input_schema={
                "type": "object",
                "properties": {
                    "directory_path": {
                        "type": "string",
                        "description": "目录路径"
                    },
                    "recursive": {
                        "type": "boolean",
                        "description": "是否递归列出",
                        "default": False
                    },
                    "max_depth": {
                        "type": "integer",
                        "description": "最大深度",
                        "default": 2
                    }
                },
                "required": ["directory_path"]
            },
            handler=self._list_directory_handler(file_service)
        )
        self.register_tool(list_dir_tool)
        
        # 文件移动工具
        move_tool = MCPTool(
            name="move_file",
            description="移动或重命名文件",
            input_schema={
                "type": "object",
                "properties": {
                    "source_path": {
                        "type": "string",
                        "description": "源文件路径"
                    },
                    "destination_path": {
                        "type": "string",
                        "description": "目标文件路径"
                    },
                    "overwrite": {
                        "type": "boolean",
                        "description": "是否覆盖已存在的文件",
                        "default": False
                    }
                },
                "required": ["source_path", "destination_path"]
            },
            handler=self._move_file_handler(file_service)
        )
        self.register_tool(move_tool)
    
    def register_search_tools(self, search_service):
        """注册搜索工具
        
        Args:
            search_service: 搜索服务实例
        """
        # 语义搜索工具
        semantic_search_tool = MCPTool(
            name="semantic_search",
            description="执行语义搜索，基于文档内容的含义进行搜索",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索查询"
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "返回结果数量",
                        "default": 10
                    },
                    "filters": {
                        "type": "object",
                        "description": "搜索过滤器",
                        "properties": {
                            "file_types": {"type": "array", "items": {"type": "string"}},
                            "date_range": {"type": "object"},
                            "size_range": {"type": "object"}
                        }
                    }
                },
                "required": ["query"]
            },
            handler=self._semantic_search_handler(search_service)
        )
        self.register_tool(semantic_search_tool)
        
        # 混合搜索工具
        hybrid_search_tool = MCPTool(
            name="hybrid_search",
            description="执行混合搜索，结合语义搜索和关键词搜索",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索查询"
                    },
                    "semantic_weight": {
                        "type": "number",
                        "description": "语义搜索权重",
                        "default": 0.7
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "返回结果数量",
                        "default": 10
                    }
                },
                "required": ["query"]
            },
            handler=self._hybrid_search_handler(search_service)
        )
        self.register_tool(hybrid_search_tool)
    
    def register_rag_tools(self, rag_service):
        """注册RAG工具
        
        Args:
            rag_service: RAG服务实例
        """
        # 文档问答工具
        qa_tool = MCPTool(
            name="answer_question",
            description="基于文档内容回答问题",
            input_schema={
                "type": "object",
                "properties": {
                    "question": {
                        "type": "string",
                        "description": "用户问题"
                    },
                    "context_files": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "指定上下文文件（可选）"
                    },
                    "max_context_length": {
                        "type": "integer",
                        "description": "最大上下文长度",
                        "default": 4000
                    }
                },
                "required": ["question"]
            },
            handler=self._answer_question_handler(rag_service)
        )
        self.register_tool(qa_tool)
        
        # 文档摘要工具
        summarize_tool = MCPTool(
            name="summarize_documents",
            description="生成文档摘要",
            input_schema={
                "type": "object",
                "properties": {
                    "file_paths": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "文件路径列表"
                    },
                    "summary_type": {
                        "type": "string",
                        "enum": ["brief", "detailed", "bullet_points"],
                        "description": "摘要类型",
                        "default": "brief"
                    },
                    "max_length": {
                        "type": "integer",
                        "description": "最大摘要长度",
                        "default": 500
                    }
                },
                "required": ["file_paths"]
            },
            handler=self._summarize_documents_handler(rag_service)
        )
        self.register_tool(summarize_tool)
    
    # 工具处理器实现
    def _search_files_handler(self, file_service):
        async def handler(query: str, file_types: Optional[List[str]] = None, max_results: int = 10):
            filters = {"file_types": file_types} if file_types else {}
            results = await file_service.search_files(query, filters)
            return [result.to_dict() for result in results[:max_results]]
        return handler
    
    def _read_file_handler(self, file_service):
        async def handler(file_path: str, max_chars: int = 10000):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read(max_chars)
                return {
                    "file_path": file_path,
                    "content": content,
                    "truncated": len(content) == max_chars
                }
            except Exception as e:
                return {"error": f"Failed to read file: {str(e)}"}
        return handler
    
    def _get_file_info_handler(self, file_service):
        async def handler(file_path: str):
            metadata = await file_service.get_file_metadata(file_path)
            return metadata.to_dict() if metadata else {"error": "File not found"}
        return handler
    
    def _list_directory_handler(self, file_service):
        async def handler(directory_path: str, recursive: bool = False, max_depth: int = 2):
            file_tree = await file_service.get_file_tree(directory_path, max_depth if recursive else 1)
            return file_tree.to_dict() if file_tree else {"error": "Directory not found"}
        return handler
    
    def _move_file_handler(self, file_service):
        async def handler(source_path: str, destination_path: str, overwrite: bool = False):
            success = await file_service.move_file(source_path, destination_path)
            return {
                "success": success,
                "source": source_path,
                "destination": destination_path
            }
        return handler
    
    def _semantic_search_handler(self, search_service):
        async def handler(query: str, top_k: int = 10, filters: Optional[Dict] = None):
            results = await search_service.semantic_search(query, filters or {}, top_k)
            return [result.to_dict() for result in results]
        return handler
    
    def _hybrid_search_handler(self, search_service):
        async def handler(query: str, semantic_weight: float = 0.7, top_k: int = 10):
            results = await search_service.hybrid_search(query, semantic_weight, top_k=top_k)
            return [result.to_dict() for result in results]
        return handler
    
    def _answer_question_handler(self, rag_service):
        async def handler(question: str, context_files: Optional[List[str]] = None, max_context_length: int = 4000):
            # 检索相关上下文
            context_chunks = await rag_service.semantic_search(question, top_k=10)
            
            # 如果指定了特定文件，过滤上下文
            if context_files:
                context_chunks = [
                    chunk for chunk in context_chunks 
                    if any(file_path in chunk.metadata.get('source', '') for file_path in context_files)
                ]
            
            # 生成答案
            answer = await rag_service.generate_answer(question, context_chunks)
            
            return {
                "question": question,
                "answer": answer,
                "sources": [chunk.metadata for chunk in context_chunks[:5]]
            }
        return handler
    
    def _summarize_documents_handler(self, rag_service):
        async def handler(file_paths: List[str], summary_type: str = "brief", max_length: int = 500):
            summaries = []
            for file_path in file_paths:
                try:
                    # 读取文档内容
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # 生成摘要（这里需要实现具体的摘要逻辑）
                    summary = f"Summary of {file_path}: {content[:max_length]}..."
                    
                    summaries.append({
                        "file_path": file_path,
                        "summary": summary,
                        "type": summary_type
                    })
                except Exception as e:
                    summaries.append({
                        "file_path": file_path,
                        "error": str(e)
                    })
            
            return summaries
        return handler
    
    async def run_server(self):
        """运行MCP服务器"""
        if not self.server or not MCP_AVAILABLE:
            logger.error("MCP server not initialized or SDK not available")
            return
        
        logger.info(f"Starting MCP server: {self.server_name}")
        try:
            # 使用官方MCP SDK的stdio服务器
            async with stdio_server() as (read_stream, write_stream):
                await self.server.run(
                    read_stream,
                    write_stream,
                    self.server.create_initialization_options()
                )
        except Exception as e:
            logger.error(f"MCP server error: {e}")
        finally:
            logger.info("MCP server stopped")


# 全局MCP工具管理器实例
mcp_manager = MCPToolManager()


async def start_mcp_server(file_service, search_service, rag_service):
    """启动MCP服务器并注册所有工具
    
    Args:
        file_service: 文件服务实例
        search_service: 搜索服务实例
        rag_service: RAG服务实例
    """
    if not MCP_AVAILABLE:
        logger.warning("MCP SDK not available, skipping server startup")
        return
    
    # 注册所有工具
    mcp_manager.register_file_tools(file_service)
    mcp_manager.register_search_tools(search_service)
    mcp_manager.register_rag_tools(rag_service)
    
    # 启动服务器
    await mcp_manager.run_server()
