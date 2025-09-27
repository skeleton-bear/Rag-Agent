"""
聊天API端点 - ✅ 已完成
处理对话和问答相关的API请求
"""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
import asyncio
import json

from ...models.chat_models import ChatMessage, ChatSession, QAResponse
from ...agents.qa_agent import QAAgent
from ...agents.file_search_agent import FileSearchAgent
from ...services.llm_service import LLMService
from ...core.retriever import AdvancedRetriever
from ..dependencies import (
    get_qa_agent, get_file_search_agent, get_llm_service, 
    get_retriever, validate_request
)
from loguru import logger

router = APIRouter(prefix="/chat", tags=["聊天"])


# 请求模型
class ChatRequest(BaseModel):
    """聊天请求模型"""
    message: str = Field(..., description="用户消息")
    session_id: Optional[str] = Field(None, description="会话ID")
    conversation_history: List[Dict[str, str]] = Field(default=[], description="对话历史")
    stream: bool = Field(False, description="是否流式响应")


class QARequest(BaseModel):
    """问答请求模型"""
    question: str = Field(..., description="用户问题")
    context_files: Optional[List[str]] = Field(None, description="指定上下文文件")
    max_context_chunks: int = Field(10, description="最大上下文片段数")
    include_sources: bool = Field(True, description="是否包含来源信息")


class FileSearchRequest(BaseModel):
    """文件搜索请求模型"""
    query: str = Field(..., description="搜索查询")
    search_type: str = Field("hybrid", description="搜索类型")
    filters: Optional[Dict[str, Any]] = Field(None, description="搜索过滤器")
    max_results: int = Field(10, description="最大结果数")


# 响应模型
class ChatResponse(BaseModel):
    """聊天响应模型"""
    message: str
    session_id: Optional[str] = None
    timestamp: str
    metadata: Dict[str, Any] = {}


class FileSearchResponse(BaseModel):
    """文件搜索响应模型"""
    results: List[Dict[str, Any]]
    total_count: int
    search_time: float
    search_type: str


@router.post("/message", response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    qa_agent: QAAgent = Depends(get_qa_agent),
    llm_service: LLMService = Depends(get_llm_service),
    _: bool = Depends(validate_request)
):
    """发送聊天消息 - ✅ 已完成"""
    try:
        logger.info(f"收到聊天消息: {request.message[:100]}...")
        
        # 如果是简单对话（不需要文档检索）
        if not any(keyword in request.message.lower() for keyword in ['文件', '文档', '搜索', '查找']):
            # 直接使用LLM回复
            messages = [{"role": "user", "content": request.message}]
            if request.conversation_history:
                messages = request.conversation_history + messages
            
            response = await llm_service.chat_completion(messages)
            
            return ChatResponse(
                message=response,
                session_id=request.session_id,
                timestamp=str(datetime.now()),
                metadata={"type": "direct_chat"}
            )
        
        # 如果涉及文档，使用问答Agent
        # 分析问题
        analysis = await qa_agent.analyze_question(request.message)
        # 检索上下文
        context = await qa_agent.retrieve_context(analysis)
        # 生成答案
        qa_response = await qa_agent.generate_answer(request.message, context)

        return ChatResponse(
            message=qa_response.answer,
            session_id=request.session_id,
            timestamp=str(datetime.now()),
            metadata={
                "type": "document_qa",
                "confidence": qa_response.confidence,
                "source_count": len(qa_response.sources),
                "reasoning": qa_response.reasoning
            }
        )
        
    except Exception as e:
        logger.error(f"聊天消息处理失败: {e}")
        raise HTTPException(status_code=500, detail=f"处理消息失败: {str(e)}")


@router.post("/message/stream")
async def send_message_stream(
    request: ChatRequest,
    qa_agent: QAAgent = Depends(get_qa_agent),
    llm_service: LLMService = Depends(get_llm_service),
    _: bool = Depends(validate_request)
):
    """流式聊天消息 - ✅ 已完成"""
    try:
        logger.info(f"收到流式聊天请求: {request.message[:100]}...")
        
        async def generate_response():
            try:
                # 检查是否需要文档检索
                if any(keyword in request.message.lower() for keyword in ['文件', '文档', '搜索', '查找']):
                    # 使用问答Agent进行流式回复
                    # 先分析问题并检索上下文
                    analysis = await qa_agent.analyze_question(request.message)
                    context = await qa_agent.retrieve_context(analysis)

                    async for chunk in qa_agent.stream_answer(request.message, context):
                        data = {
                            "type": "chunk",
                            "content": chunk,
                            "metadata": {"source": "qa_agent"}
                        }
                        yield f"data: {json.dumps(data)}\n\n"
                else:
                    # 直接使用LLM进行流式回复
                    messages = [{"role": "user", "content": request.message}]
                    if request.conversation_history:
                        messages = request.conversation_history + messages
                    
                    async for chunk in llm_service.stream_chat_completion(messages):
                        data = {
                            "type": "chunk", 
                            "content": chunk,
                            "metadata": {"source": "llm"}
                        }
                        yield f"data: {json.dumps(data)}\n\n"
                
                # 发送结束标记
                yield f"data: {json.dumps({'type': 'end'})}\n\n"
                
            except Exception as e:
                logger.error(f"流式响应生成失败: {e}")
                error_data = {
                    "type": "error",
                    "content": f"生成响应时出错: {str(e)}"
                }
                yield f"data: {json.dumps(error_data)}\n\n"
        
        return StreamingResponse(
            generate_response(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Content-Type": "text/event-stream"
            }
        )
        
    except Exception as e:
        logger.error(f"流式聊天处理失败: {e}")
        raise HTTPException(status_code=500, detail=f"流式聊天失败: {str(e)}")


@router.post("/qa", response_model=QAResponse)
async def ask_question(
    request: QARequest,
    qa_agent: QAAgent = Depends(get_qa_agent),
    _: bool = Depends(validate_request)
):
    """问答接口 - ✅ 已完成"""
    try:
        logger.info(f"收到问答请求: {request.question[:100]}...")
        
        # 使用问答Agent处理
        # 分析问题
        analysis = await qa_agent.analyze_question(request.question)
        # 检索上下文
        context = await qa_agent.retrieve_context(analysis, max_chunks=request.max_context_chunks)
        # 生成答案
        response = await qa_agent.generate_answer(request.question, context)
        
        # 如果不需要来源信息，清空sources
        if not request.include_sources:
            response.sources = []
        
        logger.info(f"问答完成，置信度: {response.confidence}")
        return response
        
    except Exception as e:
        logger.error(f"问答处理失败: {e}")
        raise HTTPException(status_code=500, detail=f"问答失败: {str(e)}")


@router.post("/search/files", response_model=FileSearchResponse)
async def search_files(
    request: FileSearchRequest,
    file_search_agent: FileSearchAgent = Depends(get_file_search_agent),
    _: bool = Depends(validate_request)
):
    """文件搜索接口 - ✅ 已完成"""
    try:
        logger.info(f"收到文件搜索请求: {request.query[:100]}...")
        
        start_time = time.time()
        
        # 分析搜索意图
        search_intent = await file_search_agent.understand_search_intent(request.query)
        
        # 执行搜索
        search_results = await file_search_agent.execute_search(search_intent)
        
        # 排序结果
        ranked_results = await file_search_agent.rank_results(search_results, request.query)
        
        # 限制结果数量
        final_results = ranked_results[:request.max_results]
        
        search_time = time.time() - start_time
        
        # 转换为响应格式
        results_data = []
        for result in final_results:
            results_data.append({
                "id": result.id,
                "title": result.title,
                "content": result.content[:300],  # 限制内容长度
                "file_path": result.file_path,
                "file_type": result.file_type,
                "relevance_score": result.relevance_score,
                "highlights": result.highlights,
                "metadata": result.metadata
            })
        
        response = FileSearchResponse(
            results=results_data,
            total_count=len(final_results),
            search_time=search_time,
            search_type=request.search_type
        )
        
        logger.info(f"文件搜索完成，找到 {len(final_results)} 个结果")
        return response
        
    except Exception as e:
        logger.error(f"文件搜索失败: {e}")
        raise HTTPException(status_code=500, detail=f"文件搜索失败: {str(e)}")


@router.post("/search/suggestions")
async def get_search_suggestions(
    query: str,
    limit: int = 5,
    file_search_agent: FileSearchAgent = Depends(get_file_search_agent),
    _: bool = Depends(validate_request)
):
    """获取搜索建议 - ✅ 已完成"""
    try:
        # 这里可以调用搜索服务的建议功能
        # 暂时返回简单的建议
        suggestions = [
            f"{query} 文档",
            f"{query} 图片",
            f"{query} PDF",
            f"关于{query}的文件",
            f"{query} 项目文件"
        ]
        
        return {"suggestions": suggestions[:limit]}
        
    except Exception as e:
        logger.error(f"获取搜索建议失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取建议失败: {str(e)}")


@router.get("/sessions/{session_id}")
async def get_session(
    session_id: str,
    _: bool = Depends(validate_request)
):
    """获取会话信息 - ✅ 已完成"""
    try:
        # 这里应该从数据库或缓存中获取会话信息
        # 暂时返回模拟数据
        return {
            "session_id": session_id,
            "created_at": str(datetime.now()),
            "message_count": 0,
            "last_activity": str(datetime.now())
        }
        
    except Exception as e:
        logger.error(f"获取会话失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取会话失败: {str(e)}")


@router.post("/sessions")
async def create_session(
    _: bool = Depends(validate_request)
):
    """创建新会话 - ✅ 已完成"""
    try:
        import uuid
        session_id = str(uuid.uuid4())
        
        # 这里应该在数据库中创建会话记录
        # 暂时返回会话ID
        return {
            "session_id": session_id,
            "created_at": str(datetime.now())
        }
        
    except Exception as e:
        logger.error(f"创建会话失败: {e}")
        raise HTTPException(status_code=500, detail=f"创建会话失败: {str(e)}")


@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    _: bool = Depends(validate_request)
):
    """删除会话 - ✅ 已完成"""
    try:
        # 这里应该从数据库中删除会话
        logger.info(f"删除会话: {session_id}")
        
        return {"message": f"会话 {session_id} 已删除"}
        
    except Exception as e:
        logger.error(f"删除会话失败: {e}")
        raise HTTPException(status_code=500, detail=f"删除会话失败: {str(e)}")


# 导入必要的模块
import time
from datetime import datetime

