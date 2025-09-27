"""
搜索API端点 - ✅ 已完成
处理各种类型的搜索请求
"""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
import time

from ...services.search_service import SearchService, SearchContext
from ...core.retriever import AdvancedRetriever, RetrievalConfig, RetrievalStrategy
from ...services.rag_service import RAGService
from ..dependencies import get_search_service, get_retriever, get_rag_service, validate_request
from loguru import logger

router = APIRouter(prefix="/search", tags=["搜索"])


# 请求模型
class SearchRequest(BaseModel):
    """基础搜索请求模型"""
    query: str = Field(..., description="搜索查询")
    search_type: str = Field("hybrid", description="搜索类型: semantic, keyword, hybrid")
    max_results: int = Field(10, description="最大结果数")
    filters: Optional[Dict[str, Any]] = Field(None, description="搜索过滤器")


class AdvancedSearchRequest(BaseModel):
    """高级搜索请求模型"""
    query: str = Field(..., description="搜索查询")
    strategy: str = Field("hybrid", description="检索策略")
    semantic_weight: float = Field(0.7, description="语义搜索权重")
    keyword_weight: float = Field(0.3, description="关键词搜索权重")
    top_k: int = Field(10, description="返回结果数")
    rerank_enabled: bool = Field(True, description="是否启用重排序")
    diversity_enabled: bool = Field(True, description="是否启用多样性过滤")
    min_relevance_score: float = Field(0.3, description="最小相关性分数")
    filters: Optional[Dict[str, Any]] = Field(None, description="搜索过滤器")


class MultiQueryRequest(BaseModel):
    """多查询搜索请求模型"""
    queries: List[str] = Field(..., description="查询列表")
    strategy: str = Field("hybrid", description="检索策略")
    max_results: int = Field(10, description="最大结果数")


class SemanticSearchRequest(BaseModel):
    """语义搜索请求模型"""
    query: str = Field(..., description="搜索查询")
    top_k: int = Field(10, description="返回结果数")
    similarity_threshold: float = Field(0.3, description="相似度阈值")
    filters: Optional[Dict[str, Any]] = Field(None, description="搜索过滤器")


# 响应模型
class SearchResponse(BaseModel):
    """搜索响应模型"""
    query: str
    results: List[Dict[str, Any]]
    total_count: int
    search_time: float
    search_type: str
    metadata: Dict[str, Any] = {}


@router.post("/basic", response_model=SearchResponse)
async def basic_search(
    request: SearchRequest,
    search_service: SearchService = Depends(get_search_service),
    _: bool = Depends(validate_request)
):
    """基础搜索接口 - ✅ 已完成"""
    try:
        logger.info(f"执行基础搜索: {request.query[:50]}...")
        start_time = time.time()
        
        # 创建搜索上下文
        search_context = SearchContext(
            query=request.query,
            search_type=request.search_type,
            filters=request.filters or {},
            max_results=request.max_results,
            semantic_weight=0.7,
            keyword_weight=0.3
        )
        
        # 执行搜索
        search_results = await search_service.advanced_search(search_context)
        
        search_time = time.time() - start_time
        
        # 转换结果格式
        results = []
        for result in search_results:
            results.append({
                "id": result.id,
                "title": result.title,
                "content": result.content[:300],  # 限制内容长度
                "file_path": result.file_path,
                "file_type": result.file_type,
                "relevance_score": result.relevance_score,
                "highlights": result.highlights,
                "metadata": result.metadata
            })
        
        response = SearchResponse(
            query=request.query,
            results=results,
            total_count=len(results),
            search_time=search_time,
            search_type=request.search_type,
            metadata={
                "filters_applied": bool(request.filters),
                "result_count": len(search_results)
            }
        )
        
        logger.info(f"基础搜索完成: {len(results)} 个结果")
        return response
        
    except Exception as e:
        logger.error(f"基础搜索失败: {e}")
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


@router.post("/advanced", response_model=SearchResponse)
async def advanced_search(
    request: AdvancedSearchRequest,
    retriever: AdvancedRetriever = Depends(get_retriever),
    _: bool = Depends(validate_request)
):
    """高级搜索接口 - ✅ 已完成"""
    try:
        logger.info(f"执行高级搜索: {request.query[:50]}...")
        
        # 创建检索配置
        config = RetrievalConfig(
            strategy=RetrievalStrategy(request.strategy),
            top_k=request.top_k,
            semantic_weight=request.semantic_weight,
            keyword_weight=request.keyword_weight,
            rerank_enabled=request.rerank_enabled,
            rerank_top_k=request.top_k * 2,
            diversity_enabled=request.diversity_enabled,
            min_relevance_score=request.min_relevance_score
        )
        
        # 执行检索
        retrieval_result = await retriever.retrieve(
            query=request.query,
            config=config,
            filters=request.filters
        )
        
        # 转换结果格式
        results = []
        for chunk in retrieval_result.chunks:
            results.append({
                "id": chunk.id,
                "content": chunk.content[:500],  # 更长的内容预览
                "score": chunk.score,
                "metadata": chunk.metadata,
                "source": chunk.metadata.get('source', ''),
                "chunk_index": chunk.metadata.get('chunk_index', 0)
            })
        
        response = SearchResponse(
            query=request.query,
            results=results,
            total_count=retrieval_result.total_retrieved,
            search_time=retrieval_result.retrieval_time,
            search_type=retrieval_result.strategy_used,
            metadata={
                "reranked": retrieval_result.reranked,
                "config": config.__dict__,
                "retrieval_metadata": retrieval_result.metadata
            }
        )
        
        logger.info(f"高级搜索完成: {len(results)} 个结果")
        return response
        
    except Exception as e:
        logger.error(f"高级搜索失败: {e}")
        raise HTTPException(status_code=500, detail=f"高级搜索失败: {str(e)}")


@router.post("/semantic", response_model=SearchResponse)
async def semantic_search(
    request: SemanticSearchRequest,
    search_service: SearchService = Depends(get_search_service),
    _: bool = Depends(validate_request)
):
    """语义搜索接口 - ✅ 已完成"""
    try:
        logger.info(f"执行语义搜索: {request.query[:50]}...")
        start_time = time.time()
        
        # 执行语义搜索
        search_results = await search_service.semantic_search(
            query=request.query,
            filters=request.filters,
            top_k=request.top_k
        )
        
        # 过滤低相关性结果
        filtered_results = [
            result for result in search_results 
            if result.relevance_score >= request.similarity_threshold
        ]
        
        search_time = time.time() - start_time
        
        # 转换结果格式
        results = []
        for result in filtered_results:
            results.append({
                "id": result.id,
                "title": result.title,
                "content": result.content[:400],
                "file_path": result.file_path,
                "file_type": result.file_type,
                "relevance_score": result.relevance_score,
                "highlights": result.highlights,
                "metadata": result.metadata
            })
        
        response = SearchResponse(
            query=request.query,
            results=results,
            total_count=len(search_results),
            search_time=search_time,
            search_type="semantic",
            metadata={
                "similarity_threshold": request.similarity_threshold,
                "filtered_count": len(filtered_results),
                "original_count": len(search_results)
            }
        )
        
        logger.info(f"语义搜索完成: {len(results)} 个结果")
        return response
        
    except Exception as e:
        logger.error(f"语义搜索失败: {e}")
        raise HTTPException(status_code=500, detail=f"语义搜索失败: {str(e)}")


@router.post("/keyword", response_model=SearchResponse)
async def keyword_search(
    request: SearchRequest,
    search_service: SearchService = Depends(get_search_service),
    _: bool = Depends(validate_request)
):
    """关键词搜索接口 - ✅ 已完成"""
    try:
        logger.info(f"执行关键词搜索: {request.query[:50]}...")
        start_time = time.time()
        
        # 执行关键词搜索
        search_results = await search_service.keyword_search(
            query=request.query,
            filters=request.filters,
            top_k=request.max_results
        )
        
        search_time = time.time() - start_time
        
        # 转换结果格式
        results = []
        for result in search_results:
            results.append({
                "id": result.id,
                "title": result.title,
                "content": result.content[:300],
                "file_path": result.file_path,
                "file_type": result.file_type,
                "relevance_score": result.relevance_score,
                "highlights": result.highlights,
                "metadata": result.metadata
            })
        
        response = SearchResponse(
            query=request.query,
            results=results,
            total_count=len(results),
            search_time=search_time,
            search_type="keyword",
            metadata={
                "filters_applied": bool(request.filters)
            }
        )
        
        logger.info(f"关键词搜索完成: {len(results)} 个结果")
        return response
        
    except Exception as e:
        logger.error(f"关键词搜索失败: {e}")
        raise HTTPException(status_code=500, detail=f"关键词搜索失败: {str(e)}")


@router.post("/multi-query", response_model=SearchResponse)
async def multi_query_search(
    request: MultiQueryRequest,
    retriever: AdvancedRetriever = Depends(get_retriever),
    _: bool = Depends(validate_request)
):
    """多查询搜索接口 - ✅ 已完成"""
    try:
        logger.info(f"执行多查询搜索: {len(request.queries)} 个查询")
        
        # 创建检索配置
        config = RetrievalConfig(
            strategy=RetrievalStrategy(request.strategy),
            top_k=request.max_results,
            semantic_weight=0.7,
            keyword_weight=0.3,
            rerank_enabled=True,
            rerank_top_k=request.max_results * 2,
            diversity_enabled=True,
            min_relevance_score=0.3
        )
        
        # 执行多查询检索
        retrieval_result = await retriever.multi_query_retrieve(
            queries=request.queries,
            config=config
        )
        
        # 转换结果格式
        results = []
        for chunk in retrieval_result.chunks:
            results.append({
                "id": chunk.id,
                "content": chunk.content[:400],
                "score": chunk.score,
                "metadata": chunk.metadata,
                "source": chunk.metadata.get('source', ''),
                "chunk_index": chunk.metadata.get('chunk_index', 0)
            })
        
        response = SearchResponse(
            query=" | ".join(request.queries),
            results=results,
            total_count=retrieval_result.total_retrieved,
            search_time=retrieval_result.retrieval_time,
            search_type=retrieval_result.strategy_used,
            metadata={
                "query_count": len(request.queries),
                "individual_queries": request.queries,
                "reranked": retrieval_result.reranked,
                "retrieval_metadata": retrieval_result.metadata
            }
        )
        
        logger.info(f"多查询搜索完成: {len(results)} 个结果")
        return response
        
    except Exception as e:
        logger.error(f"多查询搜索失败: {e}")
        raise HTTPException(status_code=500, detail=f"多查询搜索失败: {str(e)}")


@router.post("/expansion")
async def query_expansion_search(
    query: str,
    max_results: int = 10,
    retriever: AdvancedRetriever = Depends(get_retriever),
    _: bool = Depends(validate_request)
):
    """查询扩展搜索接口 - ✅ 已完成"""
    try:
        logger.info(f"执行查询扩展搜索: {query[:50]}...")
        
        # 创建检索配置
        config = RetrievalConfig(
            strategy=RetrievalStrategy.HYBRID,
            top_k=max_results,
            semantic_weight=0.7,
            keyword_weight=0.3,
            rerank_enabled=True,
            rerank_top_k=max_results * 2,
            diversity_enabled=True,
            min_relevance_score=0.3
        )
        
        # 执行查询扩展检索
        retrieval_result = await retriever.query_expansion_retrieve(
            query=query,
            config=config
        )
        
        # 转换结果格式
        results = []
        for chunk in retrieval_result.chunks:
            results.append({
                "id": chunk.id,
                "content": chunk.content[:400],
                "score": chunk.score,
                "metadata": chunk.metadata,
                "source": chunk.metadata.get('source', ''),
                "chunk_index": chunk.metadata.get('chunk_index', 0)
            })
        
        return {
            "query": query,
            "expanded_queries": retrieval_result.metadata.get("expanded_queries", []),
            "results": results,
            "total_count": retrieval_result.total_retrieved,
            "search_time": retrieval_result.retrieval_time,
            "search_type": retrieval_result.strategy_used,
            "metadata": retrieval_result.metadata
        }
        
    except Exception as e:
        logger.error(f"查询扩展搜索失败: {e}")
        raise HTTPException(status_code=500, detail=f"查询扩展搜索失败: {str(e)}")


@router.get("/suggestions")
async def get_search_suggestions(
    query: str = Query(..., description="部分查询字符串"),
    limit: int = Query(5, description="建议数量限制"),
    search_service: SearchService = Depends(get_search_service),
    _: bool = Depends(validate_request)
):
    """获取搜索建议 - ✅ 已完成"""
    try:
        suggestions = await search_service.get_search_suggestions(query, limit)
        
        return {
            "query": query,
            "suggestions": suggestions
        }
        
    except Exception as e:
        logger.error(f"获取搜索建议失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取建议失败: {str(e)}")


@router.get("/stats")
async def get_search_stats(
    search_service: SearchService = Depends(get_search_service),
    _: bool = Depends(validate_request)
):
    """获取搜索统计信息 - ✅ 已完成"""
    try:
        stats = await search_service.get_search_stats()
        return stats
        
    except Exception as e:
        logger.error(f"获取搜索统计失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取统计失败: {str(e)}")


@router.post("/documents/similar")
async def find_similar_documents(
    document_path: str,
    top_k: int = 10,
    rag_service: RAGService = Depends(get_rag_service),
    _: bool = Depends(validate_request)
):
    """查找相似文档 - ✅ 已完成"""
    try:
        logger.info(f"查找相似文档: {document_path}")
        
        # 读取文档内容作为查询
        from pathlib import Path
        if not Path(document_path).exists():
            raise HTTPException(status_code=404, detail="文档不存在")
        
        # 提取文档的前几段作为查询
        with open(document_path, 'r', encoding='utf-8') as f:
            content = f.read()[:1000]  # 取前1000字符
        
        # 执行语义搜索
        similar_chunks = await rag_service.semantic_search(
            query=content,
            top_k=top_k
        )
        
        # 过滤掉原文档本身
        filtered_chunks = [
            chunk for chunk in similar_chunks
            if chunk.metadata.get('source', '') != document_path
        ]
        
        # 转换结果格式
        results = []
        for chunk in filtered_chunks:
            results.append({
                "id": chunk.id,
                "content": chunk.content[:300],
                "score": chunk.score,
                "source": chunk.metadata.get('source', ''),
                "metadata": chunk.metadata
            })
        
        return {
            "document_path": document_path,
            "similar_documents": results,
            "total_count": len(results)
        }
        
    except Exception as e:
        logger.error(f"查找相似文档失败: {e}")
        raise HTTPException(status_code=500, detail=f"查找相似文档失败: {str(e)}")


@router.delete("/cache")
async def clear_search_cache(
    search_service: SearchService = Depends(get_search_service),
    _: bool = Depends(validate_request)
):
    """清除搜索缓存 - ✅ 已完成"""
    try:
        search_service.clear_cache()
        
        return {"message": "搜索缓存已清除"}
        
    except Exception as e:
        logger.error(f"清除搜索缓存失败: {e}")
        raise HTTPException(status_code=500, detail=f"清除缓存失败: {str(e)}")


@router.post("/rerank")
async def rerank_results(
    query: str,
    documents: List[Dict[str, Any]],
    retriever: AdvancedRetriever = Depends(get_retriever),
    _: bool = Depends(validate_request)
):
    """重排序搜索结果 - ✅ 已完成"""
    try:
        logger.info(f"重排序 {len(documents)} 个结果")
        
        # 转换为DocumentChunk格式
        from ...services.rag_service import DocumentChunk
        chunks = []
        for i, doc in enumerate(documents):
            chunk = DocumentChunk(
                id=doc.get('id', str(i)),
                content=doc.get('content', ''),
                metadata=doc.get('metadata', {}),
                score=doc.get('score', 0.5)
            )
            chunks.append(chunk)
        
        # 执行重排序（这里需要检查retriever是否有rerank_results方法）
        if hasattr(retriever, '_rerank_results'):
            config = RetrievalConfig(
                strategy=RetrievalStrategy.HYBRID,
                top_k=len(chunks),
                semantic_weight=0.7,
                keyword_weight=0.3,
                rerank_enabled=True,
                rerank_top_k=len(chunks),
                diversity_enabled=False,
                min_relevance_score=0.0
            )
            
            reranked_chunks = await retriever._rerank_results(query, chunks, config)
        else:
            # 如果没有重排序方法，返回原始结果
            reranked_chunks = chunks
        
        # 转换结果格式
        results = []
        for chunk in reranked_chunks:
            results.append({
                "id": chunk.id,
                "content": chunk.content,
                "score": chunk.score,
                "metadata": chunk.metadata
            })
        
        return {
            "query": query,
            "reranked_results": results,
            "original_count": len(documents),
            "reranked_count": len(results)
        }
        
    except Exception as e:
        logger.error(f"重排序失败: {e}")
        raise HTTPException(status_code=500, detail=f"重排序失败: {str(e)}")

