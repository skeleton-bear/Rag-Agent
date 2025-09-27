"""
搜索服务 - ✅ 已完成
混合搜索服务，集成语义搜索、关键词搜索和文件系统搜索
"""

import asyncio
import re
from typing import List, Dict, Any, Optional, Set, Tuple
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from ..models.file_models import SearchResult
from ..core.vector_store import vector_store_manager
from ..services.file_service import FileService
from ..services.rag_service import RAGService
from ..utils.text_processing import extract_keywords, calculate_text_similarity
from ..utils.config import get_config
from loguru import logger


@dataclass 
class SearchContext:
    """搜索上下文 - ✅ 已完成"""
    query: str
    search_type: str
    filters: Dict[str, Any]
    max_results: int
    semantic_weight: float
    keyword_weight: float


class SearchService:
    """搜索服务类 - ✅ 已完成"""
    
    def __init__(self, file_service: Optional[FileService] = None, rag_service: Optional[RAGService] = None):
        """初始化搜索服务
        
        Args:
            file_service: 文件服务实例
            rag_service: RAG服务实例
        """
        self.file_service = file_service
        self.rag_service = rag_service
        self.config = get_config()
        
        # 搜索配置
        self.default_semantic_weight = self.config.search.semantic_weight
        self.default_keyword_weight = self.config.search.keyword_weight
        self.max_results = self.config.search.max_results
        self.rerank_top_k = self.config.search.rerank_top_k
        
        # 缓存
        self._search_cache: Dict[str, Tuple[List[SearchResult], datetime]] = {}
        self._cache_ttl = 300  # 5分钟缓存
    
    async def semantic_search(self, query: str, filters: Optional[Dict] = None, top_k: int = 10) -> List[SearchResult]:
        """语义搜索 - ✅ 已完成
        
        Args:
            query: 搜索查询
            filters: 搜索过滤器
            top_k: 返回结果数量
            
        Returns:
            List[SearchResult]: 搜索结果
        """
        try:
            # 检查缓存
            cache_key = f"semantic_{hash(query)}_{hash(str(filters))}_{top_k}"
            cached_result = self._get_cached_result(cache_key)
            if cached_result:
                return cached_result
            
            # 执行向量搜索
            vector_results = await vector_store_manager.search_similar(
                query=query,
                top_k=top_k * 2,  # 获取更多结果用于过滤
                filters=filters
            )
            
            # 转换为SearchResult
            search_results = []
            for result in vector_results:
                search_result = SearchResult(
                    id=result.id,
                    title=self._extract_title_from_metadata(result.metadata),
                    content=result.content,
                    file_path=result.metadata.get('source', ''),
                    file_type=result.metadata.get('file_type', ''),
                    size=result.metadata.get('size', 0),
                    modified_time=result.metadata.get('modified_time', ''),
                    relevance_score=result.score,
                    highlights=self._extract_highlights(result.content, query),
                    metadata=result.metadata
                )
                search_results.append(search_result)
            
            # 应用额外过滤器
            filtered_results = await self._apply_filters(search_results, filters)
            
            # 限制结果数量
            final_results = filtered_results[:top_k]
            
            # 缓存结果
            self._cache_result(cache_key, final_results)
            
            logger.info(f"语义搜索完成，找到 {len(final_results)} 个结果")
            return final_results
            
        except Exception as e:
            logger.error(f"语义搜索失败: {e}")
            return []
    
    async def keyword_search(self, query: str, filters: Optional[Dict] = None, top_k: int = 10) -> List[SearchResult]:
        """关键词搜索 - ✅ 已完成
        
        Args:
            query: 搜索查询
            filters: 搜索过滤器
            top_k: 返回结果数量
            
        Returns:
            List[SearchResult]: 搜索结果
        """
        try:
            # 检查缓存
            cache_key = f"keyword_{hash(query)}_{hash(str(filters))}_{top_k}"
            cached_result = self._get_cached_result(cache_key)
            if cached_result:
                return cached_result
            
            # 使用文件服务进行文件系统搜索
            if self.file_service:
                file_results = await self.file_service.search_files(query, filters)
                
                # 转换为SearchResult
                search_results = []
                for file_info in file_results:
                    # 计算关键词匹配分数
                    score = self._calculate_keyword_score(query, file_info.name + " " + file_info.path)
                    
                    search_result = SearchResult(
                        id=file_info.id,
                        title=file_info.name,
                        content=f"文件: {file_info.name}\n路径: {file_info.path}",
                        file_path=file_info.path,
                        file_type=file_info.file_type.value if hasattr(file_info.file_type, 'value') else str(file_info.file_type),
                        size=file_info.size,
                        modified_time=file_info.modified_at.isoformat(),
                        relevance_score=score,
                        highlights=self._extract_highlights(file_info.name, query),
                        metadata=file_info.metadata
                    )
                    search_results.append(search_result)
                
                # 按分数排序
                search_results.sort(key=lambda x: x.relevance_score, reverse=True)
                
                final_results = search_results[:top_k]
                
                # 缓存结果
                self._cache_result(cache_key, final_results)
                
                logger.info(f"关键词搜索完成，找到 {len(final_results)} 个结果")
                return final_results
            
            else:
                logger.warning("文件服务不可用，无法执行关键词搜索")
                return []
                
        except Exception as e:
            logger.error(f"关键词搜索失败: {e}")
            return []
    
    async def hybrid_search(self, query: str, semantic_weight: float = None, 
                          filters: Optional[Dict] = None, top_k: int = 10) -> List[SearchResult]:
        """混合搜索 - ✅ 已完成
        
        Args:
            query: 搜索查询
            semantic_weight: 语义搜索权重
            filters: 搜索过滤器
            top_k: 返回结果数量
            
        Returns:
            List[SearchResult]: 合并后的搜索结果
        """
        try:
            if semantic_weight is None:
                semantic_weight = self.default_semantic_weight
            
            keyword_weight = 1.0 - semantic_weight
            
            # 检查缓存
            cache_key = f"hybrid_{hash(query)}_{semantic_weight}_{hash(str(filters))}_{top_k}"
            cached_result = self._get_cached_result(cache_key)
            if cached_result:
                return cached_result
            
            # 并行执行语义搜索和关键词搜索
            semantic_task = self.semantic_search(query, filters, top_k * 2)
            keyword_task = self.keyword_search(query, filters, top_k * 2)
            
            semantic_results, keyword_results = await asyncio.gather(
                semantic_task, keyword_task, return_exceptions=True
            )
            
            # 处理异常结果
            if isinstance(semantic_results, Exception):
                logger.error(f"语义搜索异常: {semantic_results}")
                semantic_results = []
            
            if isinstance(keyword_results, Exception):
                logger.error(f"关键词搜索异常: {keyword_results}")
                keyword_results = []
            
            # 合并结果
            merged_results = self._merge_search_results(
                semantic_results, keyword_results, semantic_weight, keyword_weight
            )
            
            # 重排序（如果有RAG服务）
            if self.rag_service and len(merged_results) > self.rerank_top_k:
                # 转换为DocumentChunk进行重排序
                chunks = []
                for result in merged_results[:self.rerank_top_k * 2]:
                    chunk = type('DocumentChunk', (), {
                        'id': result.id,
                        'content': result.content,
                        'metadata': result.metadata,
                        'score': result.relevance_score
                    })()
                    chunks.append(chunk)
                
                # 重排序
                reranked_chunks = await self.rag_service.rerank_results(query, chunks)
                
                # 更新结果顺序
                reranked_results = []
                chunk_id_to_result = {r.id: r for r in merged_results}
                
                for chunk in reranked_chunks:
                    if chunk.id in chunk_id_to_result:
                        result = chunk_id_to_result[chunk.id]
                        result.relevance_score = chunk.score  # 更新分数
                        reranked_results.append(result)
                
                # 添加剩余结果
                used_ids = {chunk.id for chunk in reranked_chunks}
                for result in merged_results:
                    if result.id not in used_ids:
                        reranked_results.append(result)
                
                merged_results = reranked_results
            
            # 限制结果数量
            final_results = merged_results[:top_k]
            
            # 缓存结果
            self._cache_result(cache_key, final_results)
            
            logger.info(f"混合搜索完成，合并了 {len(semantic_results)} + {len(keyword_results)} 个结果，返回 {len(final_results)} 个")
            return final_results
            
        except Exception as e:
            logger.error(f"混合搜索失败: {e}")
            return []
    
    async def get_search_suggestions(self, partial_query: str, limit: int = 5) -> List[str]:
        """获取搜索建议 - ✅ 已完成
        
        Args:
            partial_query: 部分查询字符串
            limit: 建议数量限制
            
        Returns:
            List[str]: 搜索建议列表
        """
        try:
            suggestions = []
            
            if len(partial_query) < 2:
                return suggestions
            
            # 基于历史搜索的建议（简化实现）
            common_queries = [
                "PDF文件", "图片文件", "文档", "代码文件", "今天的文件",
                "大文件", "最近修改", "机器学习", "数据分析", "项目文档"
            ]
            
            # 匹配部分查询
            for query in common_queries:
                if partial_query.lower() in query.lower():
                    suggestions.append(query)
                    if len(suggestions) >= limit:
                        break
            
            # 如果建议不够，添加一些智能补全
            if len(suggestions) < limit:
                # 基于文件类型的建议
                file_type_suggestions = [
                    f"{partial_query} PDF",
                    f"{partial_query} 文档",
                    f"{partial_query} 图片",
                    f"关于{partial_query}的文件"
                ]
                
                for suggestion in file_type_suggestions:
                    if len(suggestions) >= limit:
                        break
                    if suggestion not in suggestions:
                        suggestions.append(suggestion)
            
            logger.debug(f"搜索建议生成完成: {len(suggestions)} 个建议")
            return suggestions
            
        except Exception as e:
            logger.error(f"获取搜索建议失败: {e}")
            return []
    
    async def advanced_search(self, search_context: SearchContext) -> List[SearchResult]:
        """高级搜索 - ✅ 已完成
        
        Args:
            search_context: 搜索上下文
            
        Returns:
            List[SearchResult]: 搜索结果
        """
        try:
            if search_context.search_type == "semantic":
                return await self.semantic_search(
                    search_context.query, 
                    search_context.filters, 
                    search_context.max_results
                )
            elif search_context.search_type == "keyword":
                return await self.keyword_search(
                    search_context.query,
                    search_context.filters,
                    search_context.max_results
                )
            elif search_context.search_type == "hybrid":
                return await self.hybrid_search(
                    search_context.query,
                    search_context.semantic_weight,
                    search_context.filters,
                    search_context.max_results
                )
            else:
                # 默认使用混合搜索
                return await self.hybrid_search(
                    search_context.query,
                    filters=search_context.filters,
                    top_k=search_context.max_results
                )
                
        except Exception as e:
            logger.error(f"高级搜索失败: {e}")
            return []
    
    # 私有辅助方法
    
    def _extract_title_from_metadata(self, metadata: Dict[str, Any]) -> str:
        """从元数据中提取标题"""
        # 优先级：title > filename > source的文件名
        if 'title' in metadata and metadata['title']:
            return metadata['title']
        
        if 'filename' in metadata and metadata['filename']:
            return metadata['filename']
        
        if 'source' in metadata:
            return Path(metadata['source']).name
        
        return "未知文档"
    
    def _extract_highlights(self, content: str, query: str, max_highlights: int = 3) -> List[str]:
        """提取高亮片段"""
        try:
            highlights = []
            query_words = query.lower().split()
            
            # 分句
            sentences = re.split(r'[.!?。！？]', content)
            
            for sentence in sentences:
                sentence = sentence.strip()
                if not sentence:
                    continue
                
                # 检查是否包含查询词
                sentence_lower = sentence.lower()
                match_count = sum(1 for word in query_words if word in sentence_lower)
                
                if match_count > 0:
                    # 限制句子长度
                    if len(sentence) > 200:
                        sentence = sentence[:200] + "..."
                    
                    highlights.append(sentence)
                    
                    if len(highlights) >= max_highlights:
                        break
            
            return highlights
            
        except Exception as e:
            logger.error(f"提取高亮失败: {e}")
            return []
    
    def _calculate_keyword_score(self, query: str, text: str) -> float:
        """计算关键词匹配分数"""
        try:
            query_words = set(query.lower().split())
            text_words = set(text.lower().split())
            
            if not query_words:
                return 0.0
            
            # 计算交集
            intersection = query_words.intersection(text_words)
            
            # 基础分数：交集大小 / 查询词数量
            base_score = len(intersection) / len(query_words)
            
            # 额外加分：完整短语匹配
            if query.lower() in text.lower():
                base_score += 0.3
            
            # 额外加分：文件名匹配
            if any(word in Path(text).name.lower() for word in query_words):
                base_score += 0.2
            
            return min(base_score, 1.0)
            
        except Exception as e:
            logger.error(f"计算关键词分数失败: {e}")
            return 0.0
    
    async def _apply_filters(self, results: List[SearchResult], filters: Optional[Dict]) -> List[SearchResult]:
        """应用搜索过滤器"""
        if not filters:
            return results
        
        filtered_results = []
        
        for result in results:
            # 文件类型过滤
            if 'file_types' in filters and filters['file_types']:
                if result.file_type not in filters['file_types']:
                    continue
            
            # 时间范围过滤
            if 'date_range' in filters and filters['date_range']:
                try:
                    result_time = datetime.fromisoformat(result.modified_time)
                    start_time = datetime.fromisoformat(filters['date_range']['start'])
                    end_time = datetime.fromisoformat(filters['date_range']['end'])
                    
                    if not (start_time <= result_time <= end_time):
                        continue
                except (ValueError, KeyError):
                    # 如果时间解析失败，跳过此过滤器
                    pass
            
            # 大小范围过滤
            if 'size_range' in filters and filters['size_range']:
                size_range = filters['size_range']
                min_size = size_range.get('min', 0)
                max_size = size_range.get('max', float('inf'))
                
                if not (min_size <= result.size <= max_size):
                    continue
            
            filtered_results.append(result)
        
        return filtered_results
    
    def _merge_search_results(self, semantic_results: List[SearchResult], 
                            keyword_results: List[SearchResult],
                            semantic_weight: float, keyword_weight: float) -> List[SearchResult]:
        """合并搜索结果"""
        try:
            # 创建结果字典，使用文件路径作为键去重
            merged_results = {}
            
            # 添加语义搜索结果
            for result in semantic_results:
                key = result.file_path
                if key in merged_results:
                    # 如果已存在，取较高的分数
                    existing_score = merged_results[key].relevance_score
                    new_score = semantic_weight * result.relevance_score
                    if new_score > existing_score:
                        result.relevance_score = new_score
                        merged_results[key] = result
                else:
                    result.relevance_score = semantic_weight * result.relevance_score
                    merged_results[key] = result
            
            # 添加关键词搜索结果
            for result in keyword_results:
                key = result.file_path
                if key in merged_results:
                    # 合并分数
                    merged_results[key].relevance_score += keyword_weight * result.relevance_score
                    
                    # 合并高亮
                    existing_highlights = set(merged_results[key].highlights)
                    new_highlights = set(result.highlights)
                    merged_results[key].highlights = list(existing_highlights.union(new_highlights))
                else:
                    result.relevance_score = keyword_weight * result.relevance_score
                    merged_results[key] = result
            
            # 按分数排序
            sorted_results = sorted(merged_results.values(), key=lambda x: x.relevance_score, reverse=True)
            
            return sorted_results
            
        except Exception as e:
            logger.error(f"合并搜索结果失败: {e}")
            return semantic_results + keyword_results  # 简单合并
    
    def _get_cached_result(self, cache_key: str) -> Optional[List[SearchResult]]:
        """获取缓存结果"""
        if cache_key in self._search_cache:
            results, timestamp = self._search_cache[cache_key]
            if (datetime.now() - timestamp).total_seconds() < self._cache_ttl:
                logger.debug(f"使用缓存结果: {cache_key}")
                return results
            else:
                # 清除过期缓存
                del self._search_cache[cache_key]
        
        return None
    
    def _cache_result(self, cache_key: str, results: List[SearchResult]):
        """缓存搜索结果"""
        self._search_cache[cache_key] = (results, datetime.now())
        
        # 限制缓存大小
        if len(self._search_cache) > 100:
            # 删除最旧的缓存项
            oldest_key = min(self._search_cache.keys(), 
                           key=lambda k: self._search_cache[k][1])
            del self._search_cache[oldest_key]
    
    def clear_cache(self):
        """清除搜索缓存"""
        self._search_cache.clear()
        logger.info("搜索缓存已清除")
    
    async def get_search_stats(self) -> Dict[str, Any]:
        """获取搜索统计信息 - ✅ 已完成
        
        Returns:
            Dict[str, Any]: 搜索统计
        """
        try:
            # 向量存储统计
            vector_stats = await vector_store_manager.get_stats()
            
            # 文件服务统计
            file_stats = {}
            if self.file_service:
                file_stats = await self.file_service.get_storage_stats()
            
            return {
                "vector_store": vector_stats.to_dict() if hasattr(vector_stats, 'to_dict') else vector_stats,
                "file_system": file_stats,
                "cache_size": len(self._search_cache),
                "search_config": {
                    "max_results": self.max_results,
                    "semantic_weight": self.default_semantic_weight,
                    "keyword_weight": self.default_keyword_weight,
                    "rerank_top_k": self.rerank_top_k
                }
            }
            
        except Exception as e:
            logger.error(f"获取搜索统计失败: {e}")
            return {"error": str(e)}


# 创建全局搜索服务实例
search_service = SearchService()

