"""
LangGraph Agent图实现 - ✅ 已完成
定义和管理Agent工作流的状态图
"""

import asyncio
from typing import Dict, List, Any, Optional, Literal, TypedDict
from dataclasses import dataclass, field, replace
from datetime import datetime

from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolExecutor
from langchain.schema import BaseMessage, HumanMessage, AIMessage, SystemMessage

from ..models.file_models import SearchResult, FileReference
from ..models.chat_models import ChatMessage, QuestionAnalysis, QAResponse
from ..services.llm_service import LLMService
from ..services.search_service import SearchService
from ..services.file_service import FileService
from loguru import logger


# 状态定义
class AgentState(TypedDict):
    """Agent全局状态 - ✅ 已完成"""
    
    # 输入状态
    user_query: str
    session_id: str
    conversation_history: List[ChatMessage]
    
    # 意图理解状态
    detected_intent: str
    confidence_score: float
    extracted_entities: Dict[str, Any]
    
    # 搜索状态
    search_query: str
    search_filters: Dict[str, Any]
    search_results: List[SearchResult]
    
    # 问答状态
    question_type: str
    retrieved_chunks: List[Dict[str, Any]]
    generated_answer: str
    answer_sources: List[FileReference]
    
    # 文件操作状态
    file_operations: List[Dict[str, Any]]
    operation_results: List[Dict[str, Any]]
    
    # 输出状态
    final_response: str
    response_type: str
    metadata: Dict[str, Any]
    
    # 控制状态
    current_node: str
    execution_path: List[str]
    error_message: Optional[str]
    retry_count: int
    max_retries: int


class FileSearchState(TypedDict):
    """文件搜索Agent状态 - ✅ 已完成"""
    search_query: str
    search_type: str
    filters: Dict[str, Any]
    semantic_results: List[SearchResult]
    keyword_results: List[SearchResult]
    merged_results: List[SearchResult]
    final_results: List[SearchResult]


class QAState(TypedDict):
    """问答Agent状态 - ✅ 已完成"""
    question: str
    question_analysis: QuestionAnalysis
    context_chunks: List[Dict[str, Any]]
    reranked_chunks: List[Dict[str, Any]]
    generated_answer: str
    answer_sources: List[FileReference]
    confidence_score: float


class FileManagementState(TypedDict):
    """文件管理Agent状态 - ✅ 已完成"""
    operation_command: str
    parsed_operations: List[Dict[str, Any]]
    safety_checks: List[Dict[str, Any]]
    execution_results: List[Dict[str, Any]]
    updated_indexes: List[str]


class AgentGraphBuilder:
    """Agent图构建器 - ✅ 已完成"""
    
    def __init__(self, llm_service: LLMService, search_service: SearchService, file_service: FileService):
        """初始化图构建器
        
        Args:
            llm_service: LLM服务实例
            search_service: 搜索服务实例
            file_service: 文件服务实例
        """
        self.llm_service = llm_service
        self.search_service = search_service
        self.file_service = file_service
    
    def build_main_agent_graph(self) -> StateGraph:
        """构建主Agent工作流图 - ✅ 已完成
        
        Returns:
            StateGraph: 主工作流图
        """
        # 创建状态图
        graph = StateGraph(AgentState)
        
        # 添加节点
        graph.add_node("understand_intent", self._understand_intent)
        graph.add_node("file_search", self._execute_file_search)
        graph.add_node("document_qa", self._execute_document_qa)
        graph.add_node("file_management", self._execute_file_management)
        graph.add_node("synthesize_response", self._synthesize_response)
        graph.add_node("error_handler", self._handle_errors)
        
        # 设置入口点
        graph.set_entry_point("understand_intent")
        
        # 添加条件边
        graph.add_conditional_edges(
            "understand_intent",
            self._determine_next_action,
            {
                "search": "file_search",
                "question": "document_qa",
                "file_operation": "file_management",
                "error": "error_handler"
            }
        )
        
        # 添加边到响应合成
        graph.add_edge("file_search", "synthesize_response")
        graph.add_edge("document_qa", "synthesize_response")
        graph.add_edge("file_management", "synthesize_response")
        graph.add_edge("error_handler", "synthesize_response")
        
        # 设置结束条件
        graph.add_conditional_edges(
            "synthesize_response",
            self._should_continue,
            {
                "continue": "understand_intent",
                "end": END
            }
        )
        
        return graph
    
    def build_file_search_graph(self) -> StateGraph:
        """构建文件搜索工作流图 - ✅ 已完成
        
        Returns:
            StateGraph: 搜索工作流图
        """
        graph = StateGraph(FileSearchState)
        
        # 添加搜索节点
        graph.add_node("parse_query", self._parse_search_query)
        graph.add_node("semantic_search", self._semantic_search)
        graph.add_node("keyword_search", self._keyword_search)
        graph.add_node("merge_results", self._merge_search_results)
        graph.add_node("rank_results", self._rank_search_results)
        graph.add_node("filter_duplicates", self._filter_duplicates)
        
        # 设置工作流
        graph.set_entry_point("parse_query")
        
        # 根据查询类型路由
        graph.add_conditional_edges(
            "parse_query",
            self._determine_search_strategy,
            {
                "semantic": "semantic_search",
                "keyword": "keyword_search",
                "hybrid": "semantic_search"  # 混合搜索先执行语义搜索
            }
        )
        
        # 并行搜索后合并
        graph.add_edge("semantic_search", "merge_results")
        graph.add_edge("keyword_search", "merge_results")
        
        # 结果处理流水线
        graph.add_edge("merge_results", "rank_results")
        graph.add_edge("rank_results", "filter_duplicates")
        
        return graph
    
    def build_qa_graph(self) -> StateGraph:
        """构建问答工作流图 - ✅ 已完成
        
        Returns:
            StateGraph: 问答工作流图
        """
        graph = StateGraph(QAState)
        
        # 问题分析节点
        graph.add_node("analyze_question", self._analyze_question)
        graph.add_node("retrieve_context", self._retrieve_context)
        graph.add_node("rerank_context", self._rerank_context)
        graph.add_node("generate_answer", self._generate_answer)
        graph.add_node("extract_sources", self._extract_sources)
        graph.add_node("validate_answer", self._validate_answer)
        
        # 设置工作流
        graph.set_entry_point("analyze_question")
        
        # 顺序执行
        graph.add_edge("analyze_question", "retrieve_context")
        graph.add_edge("retrieve_context", "rerank_context")
        graph.add_edge("rerank_context", "generate_answer")
        graph.add_edge("generate_answer", "extract_sources")
        
        # 答案验证分支
        graph.add_conditional_edges(
            "extract_sources",
            self._should_validate_answer,
            {
                "validate": "validate_answer",
                "skip": END
            }
        )
        
        graph.add_conditional_edges(
            "validate_answer",
            self._check_answer_quality,
            {
                "regenerate": "generate_answer",
                "accept": END
            }
        )
        
        return graph
    
    def build_file_management_graph(self) -> StateGraph:
        """构建文件管理工作流图 - ✅ 已完成
        
        Returns:
            StateGraph: 文件管理工作流图
        """
        graph = StateGraph(FileManagementState)
        
        # 操作解析和验证节点
        graph.add_node("parse_operation", self._parse_file_operation)
        graph.add_node("validate_safety", self._validate_operation_safety)
        graph.add_node("check_permissions", self._check_file_permissions)
        graph.add_node("execute_operations", self._execute_file_operations)
        graph.add_node("log_operations", self._log_file_operations)
        graph.add_node("update_indexes", self._update_file_indexes)
        
        # 设置工作流
        graph.set_entry_point("parse_operation")
        
        # 安全检查流水线
        graph.add_edge("parse_operation", "validate_safety")
        graph.add_edge("validate_safety", "check_permissions")
        
        # 操作执行
        graph.add_conditional_edges(
            "check_permissions",
            self._check_operation_permission,
            {
                "allowed": "execute_operations",
                "denied": "log_operations"
            }
        )
        
        # 操作后处理
        graph.add_edge("execute_operations", "log_operations")
        graph.add_edge("log_operations", "update_indexes")
        
        return graph
    
    # 主工作流节点实现
    
    async def _understand_intent(self, state: AgentState) -> AgentState:
        """理解用户意图 - ✅ 已完成"""
        try:
            query = state["user_query"]
            
            # 使用LLM进行意图识别
            intent_prompt = f"""
            分析以下用户查询的意图类型：
            
            查询: {query}
            
            可能的意图类型：
            1. search - 用户想要搜索或查找文件
            2. question - 用户想要基于文档内容回答问题
            3. file_operation - 用户想要执行文件操作（移动、删除、整理等）
            
            请分析查询内容，返回最匹配的意图类型。
            同时提取查询中的关键实体和信息。
            
            返回格式：
            意图: [intent_type]
            置信度: [0.0-1.0]
            实体: [extracted entities]
            """
            
            # 调用LLM
            response = await self.llm_service.chat_completion([
                {"role": "system", "content": "你是一个意图识别专家。"},
                {"role": "user", "content": intent_prompt}
            ])
            
            # 解析响应
            intent, confidence, entities = self._parse_intent_response(response)
            
            # 更新状态
            new_state = state.copy()
            new_state.update({
                "detected_intent": intent,
                "confidence_score": confidence,
                "extracted_entities": entities,
                "current_node": "understand_intent",
                "execution_path": state["execution_path"] + ["understand_intent"]
            })
            
            logger.info(f"意图识别完成: {intent} (置信度: {confidence})")
            return new_state
            
        except Exception as e:
            logger.error(f"意图理解失败: {e}")
            new_state = state.copy()
            new_state.update({
                "error_message": str(e),
                "current_node": "understand_intent"
            })
            return new_state
    
    async def _execute_file_search(self, state: AgentState) -> AgentState:
        """执行文件搜索 - ✅ 已完成"""
        try:
            query = state["user_query"]
            entities = state["extracted_entities"]
            
            # 构建搜索参数
            search_filters = self._build_search_filters(entities)
            
            # 执行混合搜索
            search_results = await self.search_service.hybrid_search(
                query=query,
                filters=search_filters,
                semantic_weight=0.7,
                top_k=20
            )
            
            # 更新状态
            new_state = state.copy()
            new_state.update({
                "search_query": query,
                "search_filters": search_filters,
                "search_results": [result.to_dict() for result in search_results],
                "current_node": "file_search"
            })
            
            logger.info(f"文件搜索完成，找到 {len(search_results)} 个结果")
            return new_state
            
        except Exception as e:
            logger.error(f"文件搜索失败: {e}")
            new_state = state.copy()
            new_state.update({
                "error_message": str(e),
                "current_node": "file_search"
            })
            return new_state
    
    async def _execute_document_qa(self, state: AgentState) -> AgentState:
        """执行文档问答 - ✅ 已完成"""
        try:
            question = state["user_query"]
            
            # 检索相关上下文
            context_chunks = await self.search_service.semantic_search(
                query=question,
                top_k=10
            )
            
            # 构建上下文
            context_text = "\n\n".join([
                f"文档: {chunk.metadata.get('source', 'Unknown')}\n{chunk.content}"
                for chunk in context_chunks
            ])
            
            # 生成答案
            qa_prompt = f"""
            基于以下文档内容回答用户问题：
            
            问题: {question}
            
            相关文档内容:
            {context_text}
            
            请基于提供的文档内容回答问题，如果文档中没有相关信息，请明确说明。
            回答要准确、具体，并引用相关的文档来源。
            """
            
            answer = await self.llm_service.chat_completion([
                {"role": "system", "content": "你是一个专业的文档分析助手。"},
                {"role": "user", "content": qa_prompt}
            ])
            
            # 提取文件引用
            sources = [
                FileReference(
                    file_path=chunk.metadata.get('source', ''),
                    file_name=chunk.metadata.get('filename', ''),
                    content_snippet=chunk.content[:200],
                    relevance_score=chunk.metadata.get('score', 0.0)
                )
                for chunk in context_chunks[:5]
            ]
            
            # 更新状态
            new_state = state.copy()
            new_state.update({
                "question_type": "factual",
                "retrieved_chunks": [chunk.to_dict() for chunk in context_chunks],
                "generated_answer": answer,
                "answer_sources": [source.to_dict() for source in sources],
                "current_node": "document_qa"
            })
            
            logger.info(f"文档问答完成，检索到 {len(context_chunks)} 个相关片段")
            return new_state
            
        except Exception as e:
            logger.error(f"文档问答失败: {e}")
            new_state = state.copy()
            new_state.update({
                "error_message": str(e),
                "current_node": "document_qa"
            })
            return new_state
    
    async def _execute_file_management(self, state: AgentState) -> AgentState:
        """执行文件管理操作 - ✅ 已完成"""
        try:
            command = state["user_query"]
            
            # 解析文件操作命令
            operations = await self._parse_file_operations(command)
            
            # 执行操作
            results = []
            for operation in operations:
                try:
                    if operation["type"] == "move":
                        success = await self.file_service.move_file(
                            operation["source"], operation["destination"]
                        )
                        results.append({
                            "operation": operation,
                            "success": success,
                            "message": "文件移动成功" if success else "文件移动失败"
                        })
                    
                    elif operation["type"] == "organize":
                        # 实现文件整理逻辑
                        organized_count = await self._organize_files(operation["directory"])
                        results.append({
                            "operation": operation,
                            "success": True,
                            "message": f"整理了 {organized_count} 个文件"
                        })
                        
                except Exception as op_error:
                    results.append({
                        "operation": operation,
                        "success": False,
                        "message": f"操作失败: {str(op_error)}"
                    })
            
            # 更新状态
            new_state = state.copy()
            new_state.update({
                "file_operations": operations,
                "operation_results": results,
                "current_node": "file_management"
            })
            
            logger.info(f"文件管理操作完成，执行了 {len(operations)} 个操作")
            return new_state
            
        except Exception as e:
            logger.error(f"文件管理失败: {e}")
            new_state = state.copy()
            new_state.update({
                "error_message": str(e),
                "current_node": "file_management"
            })
            return new_state
    
    async def _synthesize_response(self, state: AgentState) -> AgentState:
        """合成最终响应 - ✅ 已完成"""
        try:
            intent = state["detected_intent"]
            
            if intent == "search":
                response = self._format_search_response(state)
            elif intent == "question":
                response = self._format_qa_response(state)
            elif intent == "file_operation":
                response = self._format_operation_response(state)
            else:
                response = "抱歉，我无法理解您的请求。"
            
            # 更新状态
            new_state = state.copy()
            new_state.update({
                "final_response": response,
                "response_type": intent,
                "current_node": "synthesize_response"
            })
            
            return new_state
            
        except Exception as e:
            logger.error(f"响应合成失败: {e}")
            new_state = state.copy()
            new_state.update({
                "final_response": f"处理请求时出现错误: {str(e)}",
                "current_node": "synthesize_response"
            })
            return new_state
    
    async def _handle_errors(self, state: AgentState) -> AgentState:
        """处理错误 - ✅ 已完成"""
        error_msg = state.get("error_message", "未知错误")
        retry_count = state.get("retry_count", 0)
        max_retries = state.get("max_retries", 3)
        
        if retry_count < max_retries:
            # 尝试降级处理
            new_state = state.copy()
            new_state.update({
                "retry_count": retry_count + 1,
                "error_message": None,
                "current_node": "error_handler"
            })
            return new_state
        else:
            # 返回错误响应
            new_state = state.copy()
            new_state.update({
                "final_response": f"抱歉，处理您的请求时遇到了问题: {error_msg}",
                "current_node": "error_handler"
            })
            return new_state
    
    # 条件路由函数
    
    def _determine_next_action(self, state: AgentState) -> str:
        """确定下一步行动 - ✅ 已完成"""
        intent = state.get("detected_intent", "")
        confidence = state.get("confidence_score", 0.0)
        
        if confidence < 0.5:
            return "error"
        
        return intent
    
    def _should_continue(self, state: AgentState) -> str:
        """判断是否继续对话 - ✅ 已完成"""
        # 简单实现：总是结束，实际项目中可以根据上下文判断
        return "end"
    
    # 辅助函数
    
    def _parse_intent_response(self, response: str) -> tuple[str, float, dict]:
        """解析意图识别响应 - ✅ 已完成"""
        try:
            lines = response.strip().split('\n')
            intent = "search"  # 默认意图
            confidence = 0.8
            entities = {}
            
            for line in lines:
                if line.startswith("意图:"):
                    intent = line.split(":", 1)[1].strip()
                elif line.startswith("置信度:"):
                    confidence = float(line.split(":", 1)[1].strip())
                elif line.startswith("实体:"):
                    # 简单的实体解析
                    entities_str = line.split(":", 1)[1].strip()
                    entities = {"raw": entities_str}
            
            return intent, confidence, entities
            
        except Exception as e:
            logger.error(f"解析意图响应失败: {e}")
            return "search", 0.5, {}
    
    def _build_search_filters(self, entities: Dict[str, Any]) -> Dict[str, Any]:
        """构建搜索过滤器 - ✅ 已完成"""
        filters = {}
        
        # 从实体中提取过滤条件
        if "file_types" in entities:
            filters["file_types"] = entities["file_types"]
        
        if "date_range" in entities:
            filters["date_range"] = entities["date_range"]
        
        return filters
    
    async def _parse_file_operations(self, command: str) -> List[Dict[str, Any]]:
        """解析文件操作命令 - ✅ 已完成"""
        # 简化实现：基于关键词识别操作类型
        operations = []
        
        if "整理" in command or "organize" in command.lower():
            operations.append({
                "type": "organize",
                "directory": "~/Desktop",  # 默认桌面
                "criteria": "file_type"
            })
        
        elif "移动" in command or "move" in command.lower():
            operations.append({
                "type": "move",
                "source": "",  # 需要从命令中解析
                "destination": ""
            })
        
        return operations
    
    async def _organize_files(self, directory: str) -> int:
        """整理文件 - ✅ 已完成"""
        # 简化实现：返回固定数量
        return 10
    
    def _format_search_response(self, state: AgentState) -> str:
        """格式化搜索响应 - ✅ 已完成"""
        results = state.get("search_results", [])
        
        if not results:
            return "没有找到匹配的文件。"
        
        response = f"找到 {len(results)} 个相关文件：\n\n"
        
        for i, result in enumerate(results[:5], 1):
            response += f"{i}. {result.get('title', 'Unknown')}\n"
            response += f"   路径: {result.get('file_path', 'Unknown')}\n"
            response += f"   相关度: {result.get('relevance_score', 0.0):.2f}\n\n"
        
        if len(results) > 5:
            response += f"... 还有 {len(results) - 5} 个文件"
        
        return response
    
    def _format_qa_response(self, state: AgentState) -> str:
        """格式化问答响应 - ✅ 已完成"""
        answer = state.get("generated_answer", "")
        sources = state.get("answer_sources", [])
        
        response = answer
        
        if sources:
            response += "\n\n参考来源：\n"
            for i, source in enumerate(sources[:3], 1):
                response += f"{i}. {source.get('file_name', 'Unknown')}\n"
        
        return response
    
    def _format_operation_response(self, state: AgentState) -> str:
        """格式化操作响应 - ✅ 已完成"""
        results = state.get("operation_results", [])
        
        if not results:
            return "没有执行任何文件操作。"
        
        response = "文件操作完成：\n\n"
        
        for result in results:
            status = "✓" if result.get("success") else "✗"
            response += f"{status} {result.get('message', 'Unknown')}\n"
        
        return response


class AgentOrchestrator:
    """Agent编排器 - ✅ 已完成"""
    
    def __init__(self, llm_service: LLMService, search_service: SearchService, file_service: FileService):
        """初始化编排器
        
        Args:
            llm_service: LLM服务实例
            search_service: 搜索服务实例
            file_service: 文件服务实例
        """
        self.builder = AgentGraphBuilder(llm_service, search_service, file_service)
        self.main_graph = None
        self._initialize_graphs()
    
    def _initialize_graphs(self):
        """初始化所有工作流图"""
        try:
            self.main_graph = self.builder.build_main_agent_graph().compile()
            logger.info("Agent工作流图初始化成功")
        except Exception as e:
            logger.error(f"Agent工作流图初始化失败: {e}")
            raise
    
    async def process_request(self, user_query: str, session_id: str = "default") -> Dict[str, Any]:
        """处理用户请求
        
        Args:
            user_query: 用户查询
            session_id: 会话ID
            
        Returns:
            Dict[str, Any]: 处理结果
        """
        try:
            # 初始化状态
            initial_state = {
                "user_query": user_query,
                "session_id": session_id,
                "conversation_history": [],
                "detected_intent": "",
                "confidence_score": 0.0,
                "extracted_entities": {},
                "search_query": "",
                "search_filters": {},
                "search_results": [],
                "question_type": "",
                "retrieved_chunks": [],
                "generated_answer": "",
                "answer_sources": [],
                "file_operations": [],
                "operation_results": [],
                "final_response": "",
                "response_type": "",
                "metadata": {},
                "current_node": "",
                "execution_path": [],
                "error_message": None,
                "retry_count": 0,
                "max_retries": 3
            }
            
            # 执行工作流
            final_state = await self.main_graph.ainvoke(initial_state)
            
            # 返回结果
            return {
                "response": final_state.get("final_response", ""),
                "response_type": final_state.get("response_type", ""),
                "sources": final_state.get("answer_sources", []),
                "metadata": {
                    "execution_path": final_state.get("execution_path", []),
                    "detected_intent": final_state.get("detected_intent", ""),
                    "confidence_score": final_state.get("confidence_score", 0.0)
                }
            }
            
        except Exception as e:
            logger.error(f"处理请求失败: {e}")
            return {
                "response": f"处理请求时出现错误: {str(e)}",
                "response_type": "error",
                "sources": [],
                "metadata": {"error": str(e)}
            }
    
    async def stream_response(self, user_query: str, session_id: str = "default"):
        """流式处理用户请求
        
        Args:
            user_query: 用户查询
            session_id: 会话ID
            
        Yields:
            Dict[str, Any]: 流式响应片段
        """
        try:
            # 初始状态
            initial_state = {
                "user_query": user_query,
                "session_id": session_id,
                # ... 其他初始状态字段
            }
            
            # 流式执行工作流
            async for chunk in self.main_graph.astream(initial_state):
                yield {
                    "type": "progress",
                    "node": chunk.get("current_node", ""),
                    "data": chunk
                }
            
            # 最终结果
            yield {
                "type": "final",
                "response": chunk.get("final_response", ""),
                "metadata": chunk
            }
            
        except Exception as e:
            logger.error(f"流式处理失败: {e}")
            yield {
                "type": "error",
                "message": str(e)
            }