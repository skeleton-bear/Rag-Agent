"""
检索器模块 - ✅ 已完成
高级检索和重排序功能
"""

import asyncio
import re
from typing import List, Dict, Any, Optional, Tuple, Union
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from ..services.rag_service import DocumentChunk
from ..services.search_service import SearchService, SearchResult
from ..services.llm_service import LLMService
from ..core.vector_store import vector_store_manager
from ..utils.text_processing import calculate_text_similarity, extract_keywords
from ..utils.config import get_config
from loguru import logger


class RetrievalStrategy(Enum):
    """检索策略 - ✅ 已完成"""
    SEMANTIC = "semantic"
    KEYWORD = "keyword"
    HYBRID = "hybrid"
    DENSE = "dense"
    SPARSE = "sparse"


@dataclass
class RetrievalConfig:
    """检索配置 - ✅ 已完成"""
    strategy: RetrievalStrategy
    top_k: int
    semantic_weight: float
    keyword_weight: float
    rerank_enabled: bool
    rerank_top_k: int
    diversity_enabled: bool
    min_relevance_score: float


@dataclass
class RetrievalResult:
    """检索结果 - ✅ 已完成"""
    query: str
    chunks: List[DocumentChunk]
    strategy_used: str
    total_retrieved: int
    reranked: bool
    retrieval_time: float
    metadata: Dict[str, Any]


class AdvancedRetriever:
    """高级检索器 - ✅ 已完成"""
    
    def __init__(self, search_service: SearchService, llm_service: LLMService):
        """初始化高级检索器
        
        Args:
            search_service: 搜索服务实例
            llm_service: LLM服务实例
        """
        self.search_service = search_service
        self.llm_service = llm_service
        self.config = get_config()
        
        # 默认检索配置
        self.default_config = RetrievalConfig(
            strategy=RetrievalStrategy.HYBRID,
            top_k=10,
            semantic_weight=0.7,
            keyword_weight=0.3,
            rerank_enabled=True,
            rerank_top_k=20,
            diversity_enabled=True,
            min_relevance_score=0.3
        )
        
        # 查询扩展缓存
        self._query_expansion_cache: Dict[str, List[str]] = {}
    
    async def retrieve(self, query: str, config: Optional[RetrievalConfig] = None, 
                      filters: Optional[Dict] = None) -> RetrievalResult:
        """执行检索 - ✅ 已完成
        
        Args:
            query: 查询字符串
            config: 检索配置
            filters: 搜索过滤器
            
        Returns:
            RetrievalResult: 检索结果
        """
        start_time = datetime.now()
        
        try:
            # 使用默认配置如果未提供
            retrieval_config = config or self.default_config
            
            # 查询预处理
            processed_query = await self._preprocess_query(query)
            
            # 根据策略执行检索
            if retrieval_config.strategy == RetrievalStrategy.SEMANTIC:
                chunks = await self._semantic_retrieve(processed_query, retrieval_config, filters)
            elif retrieval_config.strategy == RetrievalStrategy.KEYWORD:
                chunks = await self._keyword_retrieve(processed_query, retrieval_config, filters)
            elif retrieval_config.strategy == RetrievalStrategy.HYBRID:
                chunks = await self._hybrid_retrieve(processed_query, retrieval_config, filters)
            elif retrieval_config.strategy == RetrievalStrategy.DENSE:
                chunks = await self._dense_retrieve(processed_query, retrieval_config, filters)
            elif retrieval_config.strategy == RetrievalStrategy.SPARSE:
                chunks = await self._sparse_retrieve(processed_query, retrieval_config, filters)
            else:
                chunks = await self._hybrid_retrieve(processed_query, retrieval_config, filters)
            
            total_retrieved = len(chunks)
            
            # 过滤低相关性结果
            filtered_chunks = [
                chunk for chunk in chunks 
                if chunk.score >= retrieval_config.min_relevance_score
            ]
            
            # 多样性过滤
            if retrieval_config.diversity_enabled:
                filtered_chunks = self._apply_diversity_filter(filtered_chunks)
            
            # 重排序
            reranked = False
            if retrieval_config.rerank_enabled and len(filtered_chunks) > 1:
                filtered_chunks = await self._rerank_results(processed_query, filtered_chunks, retrieval_config)
                reranked = True
            
            # 限制最终结果数量
            final_chunks = filtered_chunks[:retrieval_config.top_k]
            
            retrieval_time = (datetime.now() - start_time).total_seconds()
            
            result = RetrievalResult(
                query=query,
                chunks=final_chunks,
                strategy_used=retrieval_config.strategy.value,
                total_retrieved=total_retrieved,
                reranked=reranked,
                retrieval_time=retrieval_time,
                metadata={
                    "processed_query": processed_query,
                    "filtered_count": len(filtered_chunks),
                    "config": retrieval_config.__dict__
                }
            )
            
            logger.info(f"检索完成: {query[:50]}... -> {len(final_chunks)} 个结果")
            return result
            
        except Exception as e:
            logger.error(f"检索失败: {e}")
            return RetrievalResult(
                query=query,
                chunks=[],
                strategy_used="error",
                total_retrieved=0,
                reranked=False,
                retrieval_time=(datetime.now() - start_time).total_seconds(),
                metadata={"error": str(e)}
            )
    
    async def multi_query_retrieve(self, queries: List[str], 
                                 config: Optional[RetrievalConfig] = None) -> RetrievalResult:
        """多查询检索 - ✅ 已完成
        
        Args:
            queries: 查询列表
            config: 检索配置
            
        Returns:
            RetrievalResult: 合并的检索结果
        """
        try:
            retrieval_config = config or self.default_config
            
            # 并行执行所有查询
            tasks = [self.retrieve(query, retrieval_config) for query in queries]
            results = await asyncio.gather(*tasks)
            
            # 合并结果
            all_chunks = []
            for result in results:
                all_chunks.extend(result.chunks)
            
            # 去重（基于内容哈希）
            unique_chunks = self._deduplicate_chunks(all_chunks)
            
            # 重新排序
            if retrieval_config.rerank_enabled:
                combined_query = " ".join(queries)
                unique_chunks = await self._rerank_results(combined_query, unique_chunks, retrieval_config)
            
            # 限制结果数量
            final_chunks = unique_chunks[:retrieval_config.top_k]
            
            return RetrievalResult(
                query=" | ".join(queries),
                chunks=final_chunks,
                strategy_used=f"multi_{retrieval_config.strategy.value}",
                total_retrieved=len(all_chunks),
                reranked=retrieval_config.rerank_enabled,
                retrieval_time=sum(r.retrieval_time for r in results),
                metadata={
                    "query_count": len(queries),
                    "individual_results": [len(r.chunks) for r in results]
                }
            )
            
        except Exception as e:
            logger.error(f"多查询检索失败: {e}")
            return RetrievalResult(
                query=" | ".join(queries),
                chunks=[],
                strategy_used="multi_error",
                total_retrieved=0,
                reranked=False,
                retrieval_time=0,
                metadata={"error": str(e)}
            )
    
    async def query_expansion_retrieve(self, query: str, 
                                     config: Optional[RetrievalConfig] = None) -> RetrievalResult:
        """查询扩展检索 - ✅ 已完成
        
        Args:
            query: 原始查询
            config: 检索配置
            
        Returns:
            RetrievalResult: 检索结果
        """
        try:
            # 生成扩展查询
            expanded_queries = await self._expand_query(query)
            
            # 使用多查询检索
            all_queries = [query] + expanded_queries
            result = await self.multi_query_retrieve(all_queries, config)
            
            result.strategy_used = f"expanded_{result.strategy_used}"
            result.metadata["expanded_queries"] = expanded_queries
            
            return result
            
        except Exception as e:
            logger.error(f"查询扩展检索失败: {e}")
            # 降级到普通检索
            return await self.retrieve(query, config)
    
    # 私有方法
    
    async def _preprocess_query(self, query: str) -> str:
        """查询预处理"""
        try:
            # 基础清理
            processed = query.strip()
            
            # 去除多余空格
            processed = re.sub(r'\s+', ' ', processed)
            
            # 这里可以添加更多预处理逻辑
            # 例如：拼写纠正、同义词替换等
            
            return processed
            
        except Exception as e:
            logger.error(f"查询预处理失败: {e}")
            return query
    
    async def _semantic_retrieve(self, query: str, config: RetrievalConfig, 
                               filters: Optional[Dict]) -> List[DocumentChunk]:
        """语义检索"""
        try:
            search_results = await self.search_service.semantic_search(
                query=query,
                filters=filters,
                top_k=config.rerank_top_k if config.rerank_enabled else config.top_k
            )
            
            # 转换为DocumentChunk
            chunks = []
            for result in search_results:
                chunk = DocumentChunk(
                    id=result.id,
                    content=result.content,
                    metadata=result.metadata,
                    score=result.relevance_score
                )
                chunks.append(chunk)
            
            return chunks
            
        except Exception as e:
            logger.error(f"语义检索失败: {e}")
            return []
    
    async def _keyword_retrieve(self, query: str, config: RetrievalConfig, 
                              filters: Optional[Dict]) -> List[DocumentChunk]:
        """关键词检索"""
        try:
            search_results = await self.search_service.keyword_search(
                query=query,
                filters=filters,
                top_k=config.rerank_top_k if config.rerank_enabled else config.top_k
            )
            
            # 转换为DocumentChunk
            chunks = []
            for result in search_results:
                chunk = DocumentChunk(
                    id=result.id,
                    content=result.content,
                    metadata=result.metadata,
                    score=result.relevance_score
                )
                chunks.append(chunk)
            
            return chunks
            
        except Exception as e:
            logger.error(f"关键词检索失败: {e}")
            return []
    
    async def _hybrid_retrieve(self, query: str, config: RetrievalConfig, 
                             filters: Optional[Dict]) -> List[DocumentChunk]:
        """混合检索"""
        try:
            search_results = await self.search_service.hybrid_search(
                query=query,
                semantic_weight=config.semantic_weight,
                filters=filters,
                top_k=config.rerank_top_k if config.rerank_enabled else config.top_k
            )
            
            # 转换为DocumentChunk
            chunks = []
            for result in search_results:
                chunk = DocumentChunk(
                    id=result.id,
                    content=result.content,
                    metadata=result.metadata,
                    score=result.relevance_score
                )
                chunks.append(chunk)
            
            return chunks
            
        except Exception as e:
            logger.error(f"混合检索失败: {e}")
            return []
    
    async def _dense_retrieve(self, query: str, config: RetrievalConfig, 
                            filters: Optional[Dict]) -> List[DocumentChunk]:
        """密集检索（纯向量）"""
        try:
            # 直接使用向量存储的语义搜索
            vector_results = await vector_store_manager.search_similar(
                query=query,
                top_k=config.rerank_top_k if config.rerank_enabled else config.top_k,
                filters=filters
            )
            
            # 转换为DocumentChunk
            chunks = []
            for result in vector_results:
                chunk = DocumentChunk(
                    id=result.id,
                    content=result.content,
                    metadata=result.metadata,
                    score=result.score
                )
                chunks.append(chunk)
            
            return chunks
            
        except Exception as e:
            logger.error(f"密集检索失败: {e}")
            return []
    
    async def _sparse_retrieve(self, query: str, config: RetrievalConfig, 
                             filters: Optional[Dict]) -> List[DocumentChunk]:
        """稀疏检索（关键词为主）"""
        try:
            # 主要使用关键词搜索，少量语义搜索
            keyword_results = await self.search_service.keyword_search(
                query=query,
                filters=filters,
                top_k=int(config.top_k * 0.8)
            )
            
            semantic_results = await self.search_service.semantic_search(
                query=query,
                filters=filters,
                top_k=int(config.top_k * 0.2)
            )
            
            # 合并结果
            all_results = keyword_results + semantic_results
            
            # 转换为DocumentChunk
            chunks = []
            seen_ids = set()
            
            for result in all_results:
                if result.id not in seen_ids:
                    chunk = DocumentChunk(
                        id=result.id,
                        content=result.content,
                        metadata=result.metadata,
                        score=result.relevance_score
                    )
                    chunks.append(chunk)
                    seen_ids.add(result.id)
            
            # 按分数排序
            chunks.sort(key=lambda x: x.score, reverse=True)
            
            return chunks[:config.top_k]
            
        except Exception as e:
            logger.error(f"稀疏检索失败: {e}")
            return []
    
    def _apply_diversity_filter(self, chunks: List[DocumentChunk], 
                              max_per_source: int = 3) -> List[DocumentChunk]:
        """应用多样性过滤"""
        try:
            source_counts = {}
            diverse_chunks = []
            
            for chunk in chunks:
                source = chunk.metadata.get('source', 'unknown')
                count = source_counts.get(source, 0)
                
                if count < max_per_source:
                    diverse_chunks.append(chunk)
                    source_counts[source] = count + 1
            
            return diverse_chunks
            
        except Exception as e:
            logger.error(f"多样性过滤失败: {e}")
            return chunks
    
    async def _rerank_results(self, query: str, chunks: List[DocumentChunk], 
                            config: RetrievalConfig) -> List[DocumentChunk]:
        """重排序结果"""
        try:
            if len(chunks) <= 1:
                return chunks
            
            # 使用LLM进行重排序
            rerank_prompt = f"""
            根据查询相关性对以下文档片段进行重新排序。

            查询: {query}

            文档片段:
            {self._format_chunks_for_reranking(chunks[:config.rerank_top_k])}

            请返回重新排序后的索引（0-{len(chunks[:config.rerank_top_k])-1}），按相关性从高到低排列。
            只返回数字，用逗号分隔：
            """
            
            response = await self.llm_service.chat_completion([
                {"role": "system", "content": "你是一个文档相关性评估专家。"},
                {"role": "user", "content": rerank_prompt}
            ])
            
            # 解析重排序结果
            new_order = self._parse_rerank_response(response, len(chunks[:config.rerank_top_k]))
            
            # 应用新的排序
            reranked_chunks = []
            used_indices = set()
            
            for idx in new_order:
                if 0 <= idx < len(chunks) and idx not in used_indices:
                    reranked_chunks.append(chunks[idx])
                    used_indices.add(idx)
            
            # 添加剩余的片段
            for i, chunk in enumerate(chunks):
                if i not in used_indices:
                    reranked_chunks.append(chunk)
            
            logger.info(f"重排序完成，调整了前 {len(new_order)} 个结果")
            return reranked_chunks
            
        except Exception as e:
            logger.error(f"重排序失败: {e}")
            # 如果重排序失败，按原始分数排序
            return sorted(chunks, key=lambda x: x.score, reverse=True)
    
    async def _expand_query(self, query: str) -> List[str]:
        """扩展查询"""
        try:
            # 检查缓存
            if query in self._query_expansion_cache:
                return self._query_expansion_cache[query]
            
            expansion_prompt = f"""
            为以下查询生成2-3个相关的扩展查询，以提高检索覆盖率：

            原查询: {query}

            要求：
            1. 保持原意的基础上使用不同表述
            2. 包含相关的同义词或近义词
            3. 每行一个扩展查询
            4. 不要重复原查询

            扩展查询：
            """
            
            response = await self.llm_service.chat_completion([
                {"role": "system", "content": "你是一个查询扩展专家。"},
                {"role": "user", "content": expansion_prompt}
            ])
            
            # 解析扩展查询
            expanded_queries = []
            for line in response.strip().split('\n'):
                expanded_query = line.strip().strip('-').strip('*').strip()
                if expanded_query and expanded_query != query and len(expanded_query) > 5:
                    expanded_queries.append(expanded_query)
            
            # 限制数量
            expanded_queries = expanded_queries[:3]
            
            # 缓存结果
            self._query_expansion_cache[query] = expanded_queries
            
            logger.debug(f"查询扩展完成: {query} -> {len(expanded_queries)} 个扩展")
            return expanded_queries
            
        except Exception as e:
            logger.error(f"查询扩展失败: {e}")
            return []
    
    def _deduplicate_chunks(self, chunks: List[DocumentChunk]) -> List[DocumentChunk]:
        """去重文档块"""
        try:
            seen_ids = set()
            unique_chunks = []
            
            for chunk in chunks:
                if chunk.id not in seen_ids:
                    unique_chunks.append(chunk)
                    seen_ids.add(chunk.id)
                else:
                    # 如果ID重复但分数更高，替换
                    for i, existing_chunk in enumerate(unique_chunks):
                        if existing_chunk.id == chunk.id and chunk.score > existing_chunk.score:
                            unique_chunks[i] = chunk
                            break
            
            return unique_chunks
            
        except Exception as e:
            logger.error(f"去重失败: {e}")
            return chunks
    
    def _format_chunks_for_reranking(self, chunks: List[DocumentChunk]) -> str:
        """格式化文档块用于重排序"""
        try:
            formatted = []
            for i, chunk in enumerate(chunks):
                source = chunk.metadata.get('source', 'Unknown')
                content_preview = chunk.content[:200] + "..." if len(chunk.content) > 200 else chunk.content
                
                formatted.append(
                    f"{i}. 来源: {source}\n"
                    f"   分数: {chunk.score:.3f}\n"
                    f"   内容: {content_preview}\n"
                )
            
            return "\n".join(formatted)
            
        except Exception as e:
            logger.error(f"格式化文档块失败: {e}")
            return ""
    
    def _parse_rerank_response(self, response: str, max_index: int) -> List[int]:
        """解析重排序响应"""
        try:
            # 提取数字
            numbers = re.findall(r'\b\d+\b', response)
            indices = []
            
            for num_str in numbers:
                num = int(num_str)
                if 0 <= num < max_index and num not in indices:
                    indices.append(num)
            
            return indices
            
        except Exception as e:
            logger.error(f"解析重排序响应失败: {e}")
            return list(range(min(max_index, 10)))


# 创建全局检索器实例（需要在服务初始化后创建）
retriever: Optional[AdvancedRetriever] = None

def initialize_retriever(search_service: SearchService, llm_service: LLMService):
    """初始化全局检索器"""
    global retriever
    retriever = AdvancedRetriever(search_service, llm_service)
    logger.info("高级检索器初始化完成")

