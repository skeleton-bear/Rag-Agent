"""
文件搜索Agent - ✅ 已完成
专门处理文件搜索相关的智能任务
"""

import re
import asyncio
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta

from ..models.file_models import SearchResult, FileInfo
from ..services.search_service import SearchService
from ..services.llm_service import LLMService
from ..utils.text_processing import extract_keywords, clean_text
from loguru import logger


@dataclass
class SearchIntent:
    """搜索意图模型 - ✅ 已完成"""
    query_type: str  # semantic, keyword, file_type, hybrid
    keywords: List[str]
    file_types: List[str]
    date_range: Optional[Tuple[datetime, datetime]]
    size_range: Optional[Tuple[int, int]]
    semantic_query: str
    confidence: float


class FileSearchAgent:
    """文件搜索Agent类 - ✅ 已完成"""
    
    def __init__(self, search_service: SearchService, llm_service: LLMService):
        """初始化文件搜索Agent
        
        Args:
            search_service: 搜索服务实例
            llm_service: LLM服务实例
        """
        self.search_service = search_service
        self.llm_service = llm_service
        
        # 文件类型映射
        self.file_type_patterns = {
            'pdf': ['.pdf'],
            '文档': ['.doc', '.docx', '.txt', '.rtf'],
            '图片': ['.jpg', '.jpeg', '.png', '.gif', '.bmp'],
            '视频': ['.mp4', '.avi', '.mkv', '.mov', '.wmv'],
            '音频': ['.mp3', '.wav', '.flac', '.aac'],
            '代码': ['.py', '.js', '.java', '.cpp', '.c', '.h'],
            '表格': ['.xls', '.xlsx', '.csv'],
            '演示': ['.ppt', '.pptx'],
            '压缩': ['.zip', '.rar', '.7z', '.tar', '.gz']
        }
        
        # 时间关键词映射
        self.time_patterns = {
            '今天': 0,
            '昨天': 1,
            '本周': 7,
            '上周': 14,
            '本月': 30,
            '上月': 60,
            '今年': 365
        }
    
    async def understand_search_intent(self, query: str) -> SearchIntent:
        """理解用户搜索意图 - ✅ 已完成
        
        Args:
            query: 用户查询字符串
            
        Returns:
            SearchIntent: 解析后的搜索意图对象
        """
        try:
            # 清理查询
            cleaned_query = clean_text(query)
            
            # 提取关键词
            keywords = extract_keywords(cleaned_query, max_keywords=10)
            
            # 识别文件类型
            file_types = self._extract_file_types(query)
            
            # 识别时间范围
            date_range = self._extract_date_range(query)
            
            # 识别大小范围
            size_range = self._extract_size_range(query)
            
            # 确定搜索类型
            query_type = self._determine_search_type(query, file_types, date_range)
            
            # 生成语义查询
            semantic_query = await self._generate_semantic_query(query)
            
            # 计算置信度
            confidence = self._calculate_confidence(query, keywords, file_types)
            
            intent = SearchIntent(
                query_type=query_type,
                keywords=keywords,
                file_types=file_types,
                date_range=date_range,
                size_range=size_range,
                semantic_query=semantic_query,
                confidence=confidence
            )
            
            logger.info(f"搜索意图解析完成: {query_type}, 置信度: {confidence}")
            return intent
            
        except Exception as e:
            logger.error(f"搜索意图理解失败: {e}")
            # 返回默认意图
            return SearchIntent(
                query_type="semantic",
                keywords=extract_keywords(query, max_keywords=5),
                file_types=[],
                date_range=None,
                size_range=None,
                semantic_query=query,
                confidence=0.5
            )
    
    async def execute_search(self, intent: SearchIntent) -> List[SearchResult]:
        """执行搜索操作 - ✅ 已完成
        
        Args:
            intent: 搜索意图对象
            
        Returns:
            List[SearchResult]: 搜索结果列表
        """
        try:
            # 构建搜索过滤器
            filters = self._build_search_filters(intent)
            
            # 根据搜索类型执行不同的搜索策略
            if intent.query_type == "semantic":
                results = await self.search_service.semantic_search(
                    query=intent.semantic_query,
                    filters=filters,
                    top_k=20
                )
            
            elif intent.query_type == "keyword":
                results = await self.search_service.keyword_search(
                    query=" ".join(intent.keywords),
                    filters=filters,
                    top_k=20
                )
            
            elif intent.query_type == "hybrid":
                results = await self.search_service.hybrid_search(
                    query=intent.semantic_query,
                    semantic_weight=0.7,
                    filters=filters,
                    top_k=20
                )
            
            elif intent.query_type == "file_type":
                # 主要基于文件类型搜索
                results = await self.search_service.semantic_search(
                    query=intent.semantic_query,
                    filters=filters,
                    top_k=50  # 文件类型搜索可能需要更多结果
                )
            
            else:
                # 默认使用混合搜索
                results = await self.search_service.hybrid_search(
                    query=intent.semantic_query,
                    semantic_weight=0.6,
                    filters=filters,
                    top_k=20
                )
            
            logger.info(f"搜索执行完成，找到 {len(results)} 个结果")
            return results
            
        except Exception as e:
            logger.error(f"搜索执行失败: {e}")
            return []
    
    async def rank_results(self, results: List[SearchResult], query: str) -> List[SearchResult]:
        """对搜索结果进行智能排序 - ✅ 已完成
        
        Args:
            results: 原始搜索结果
            query: 原始查询
            
        Returns:
            List[SearchResult]: 排序后的结果
        """
        try:
            if not results:
                return results
            
            # 使用LLM进行智能重排序
            ranking_prompt = f"""
            用户查询: {query}
            
            请根据用户查询的意图，对以下搜索结果进行重新排序。
            考虑因素包括：
            1. 文件名与查询的匹配度
            2. 文件类型的相关性
            3. 文件内容的相关性
            4. 文件的新近性
            
            搜索结果：
            {self._format_results_for_ranking(results[:10])}
            
            请返回重新排序后的结果索引（0-9），按相关性从高到低排列：
            """
            
            # 调用LLM进行排序
            ranking_response = await self.llm_service.chat_completion([
                {"role": "system", "content": "你是一个搜索结果排序专家。"},
                {"role": "user", "content": ranking_prompt}
            ])
            
            # 解析排序结果
            new_order = self._parse_ranking_response(ranking_response, len(results))
            
            # 应用新的排序
            ranked_results = []
            for idx in new_order:
                if 0 <= idx < len(results):
                    ranked_results.append(results[idx])
            
            # 添加剩余的结果
            used_indices = set(new_order)
            for i, result in enumerate(results):
                if i not in used_indices:
                    ranked_results.append(result)
            
            logger.info(f"结果重排序完成，调整了前 {len(new_order)} 个结果")
            return ranked_results
            
        except Exception as e:
            logger.error(f"结果排序失败: {e}")
            # 如果LLM排序失败，使用原始相关性分数排序
            return sorted(results, key=lambda x: x.relevance_score, reverse=True)
    
    async def generate_search_summary(self, results: List[SearchResult]) -> str:
        """生成搜索结果摘要 - ✅ 已完成
        
        Args:
            results: 搜索结果列表
            
        Returns:
            str: 搜索摘要文本
        """
        try:
            if not results:
                return "没有找到匹配的文件。"
            
            # 统计信息
            total_count = len(results)
            file_types = {}
            size_total = 0
            
            for result in results:
                # 统计文件类型
                file_type = result.file_type
                file_types[file_type] = file_types.get(file_type, 0) + 1
                
                # 统计大小
                size_total += result.size
            
            # 生成摘要
            summary = f"找到 {total_count} 个相关文件"
            
            # 添加文件类型统计
            if file_types:
                type_summary = []
                for ftype, count in sorted(file_types.items(), key=lambda x: x[1], reverse=True):
                    type_summary.append(f"{ftype}: {count}个")
                
                if len(type_summary) <= 3:
                    summary += f"，包括 {', '.join(type_summary)}"
                else:
                    summary += f"，主要包括 {', '.join(type_summary[:3])} 等"
            
            # 添加大小信息
            if size_total > 0:
                size_mb = size_total / (1024 * 1024)
                if size_mb > 1024:
                    summary += f"，总大小约 {size_mb/1024:.1f}GB"
                else:
                    summary += f"，总大小约 {size_mb:.1f}MB"
            
            # 添加最相关的文件
            if total_count > 0:
                top_result = results[0]
                summary += f"\n\n最相关的文件是：{top_result.title}"
                if top_result.relevance_score > 0:
                    summary += f"（相关性：{top_result.relevance_score:.2f}）"
            
            return summary
            
        except Exception as e:
            logger.error(f"生成搜索摘要失败: {e}")
            return f"找到 {len(results)} 个文件，但生成摘要时出现错误。"
    
    # 私有辅助方法
    
    def _extract_file_types(self, query: str) -> List[str]:
        """从查询中提取文件类型 - ✅ 已完成"""
        file_types = []
        query_lower = query.lower()
        
        # 检查直接的文件扩展名
        for ext_pattern in [r'\.\w+']:
            matches = re.findall(ext_pattern, query)
            file_types.extend(matches)
        
        # 检查文件类型关键词
        for type_name, extensions in self.file_type_patterns.items():
            if type_name in query_lower:
                file_types.extend(extensions)
        
        return list(set(file_types))  # 去重
    
    def _extract_date_range(self, query: str) -> Optional[Tuple[datetime, datetime]]:
        """从查询中提取时间范围 - ✅ 已完成"""
        now = datetime.now()
        query_lower = query.lower()
        
        for time_keyword, days_ago in self.time_patterns.items():
            if time_keyword in query_lower:
                if days_ago == 0:  # 今天
                    start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
                    end_date = now
                elif days_ago == 1:  # 昨天
                    start_date = (now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
                    end_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
                else:
                    start_date = now - timedelta(days=days_ago)
                    end_date = now
                
                return (start_date, end_date)
        
        # 检查具体日期模式（简化实现）
        date_patterns = [
            r'(\d{4})年(\d{1,2})月(\d{1,2})日',
            r'(\d{4})-(\d{1,2})-(\d{1,2})',
            r'(\d{1,2})/(\d{1,2})/(\d{4})'
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, query)
            if match:
                try:
                    if '年' in pattern:
                        year, month, day = map(int, match.groups())
                    elif '-' in pattern:
                        year, month, day = map(int, match.groups())
                    else:  # mm/dd/yyyy
                        month, day, year = map(int, match.groups())
                    
                    target_date = datetime(year, month, day)
                    return (target_date, target_date + timedelta(days=1))
                except ValueError:
                    continue
        
        return None
    
    def _extract_size_range(self, query: str) -> Optional[Tuple[int, int]]:
        """从查询中提取大小范围 - ✅ 已完成"""
        size_patterns = [
            (r'小于\s*(\d+(?:\.\d+)?)\s*(kb|mb|gb)', 'max'),
            (r'大于\s*(\d+(?:\.\d+)?)\s*(kb|mb|gb)', 'min'),
            (r'(\d+(?:\.\d+)?)\s*(kb|mb|gb)\s*以下', 'max'),
            (r'(\d+(?:\.\d+)?)\s*(kb|mb|gb)\s*以上', 'min')
        ]
        
        min_size = None
        max_size = None
        
        for pattern, size_type in size_patterns:
            match = re.search(pattern, query.lower())
            if match:
                size_value = float(match.group(1))
                unit = match.group(2).lower()
                
                # 转换为字节
                multipliers = {'kb': 1024, 'mb': 1024*1024, 'gb': 1024*1024*1024}
                size_bytes = int(size_value * multipliers.get(unit, 1))
                
                if size_type == 'min':
                    min_size = size_bytes
                else:
                    max_size = size_bytes
        
        if min_size is not None or max_size is not None:
            return (min_size or 0, max_size or float('inf'))
        
        return None
    
    def _determine_search_type(self, query: str, file_types: List[str], date_range: Optional[Tuple]) -> str:
        """确定搜索类型 - ✅ 已完成"""
        # 分析查询特征
        semantic_indicators = ['关于', '相关', '类似', '描述', '内容', 'about', 'related', 'similar']
        keyword_indicators = len(query.split()) <= 3
        
        has_semantic = any(indicator in query.lower() for indicator in semantic_indicators)
        has_file_types = len(file_types) > 0
        has_temporal = date_range is not None
        
        if has_file_types and not has_semantic:
            return "file_type"
        elif has_semantic and not keyword_indicators:
            return "semantic"
        elif keyword_indicators and not has_semantic:
            return "keyword"
        else:
            return "hybrid"
    
    async def _generate_semantic_query(self, query: str) -> str:
        """生成语义查询 - ✅ 已完成"""
        try:
            # 使用LLM优化查询
            optimization_prompt = f"""
            用户原始查询: {query}
            
            请将这个查询优化为更适合语义搜索的形式。
            要求：
            1. 保持原意不变
            2. 使用更加描述性的语言
            3. 去除不必要的修饰词
            4. 突出核心概念
            
            优化后的查询：
            """
            
            optimized_query = await self.llm_service.chat_completion([
                {"role": "system", "content": "你是一个查询优化专家。"},
                {"role": "user", "content": optimization_prompt}
            ])
            
            return optimized_query.strip()
            
        except Exception as e:
            logger.error(f"生成语义查询失败: {e}")
            return query
    
    def _calculate_confidence(self, query: str, keywords: List[str], file_types: List[str]) -> float:
        """计算搜索置信度 - ✅ 已完成"""
        confidence = 0.5  # 基础置信度
        
        # 根据查询长度调整
        if len(query.split()) >= 3:
            confidence += 0.2
        
        # 根据关键词数量调整
        if len(keywords) >= 2:
            confidence += 0.1
        
        # 根据文件类型调整
        if file_types:
            confidence += 0.1
        
        # 根据查询清晰度调整
        if any(word in query.lower() for word in ['找', '搜索', '查找', 'find', 'search']):
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def _build_search_filters(self, intent: SearchIntent) -> Dict[str, Any]:
        """构建搜索过滤器 - ✅ 已完成"""
        filters = {}
        
        if intent.file_types:
            filters['file_types'] = intent.file_types
        
        if intent.date_range:
            filters['date_range'] = {
                'start': intent.date_range[0].isoformat(),
                'end': intent.date_range[1].isoformat()
            }
        
        if intent.size_range:
            filters['size_range'] = {
                'min': intent.size_range[0],
                'max': intent.size_range[1]
            }
        
        return filters
    
    def _format_results_for_ranking(self, results: List[SearchResult]) -> str:
        """格式化结果用于排序 - ✅ 已完成"""
        formatted = []
        for i, result in enumerate(results):
            formatted.append(
                f"{i}. {result.title}\n"
                f"   类型: {result.file_type}\n"
                f"   路径: {result.file_path}\n"
                f"   相关性: {result.relevance_score:.2f}\n"
            )
        return "\n".join(formatted)
    
    def _parse_ranking_response(self, response: str, max_index: int) -> List[int]:
        """解析排序响应 - ✅ 已完成"""
        try:
            # 提取数字
            numbers = re.findall(r'\b\d+\b', response)
            indices = []
            
            for num_str in numbers:
                num = int(num_str)
                if 0 <= num < max_index and num not in indices:
                    indices.append(num)
            
            return indices[:min(len(indices), 10)]  # 最多返回10个
            
        except Exception as e:
            logger.error(f"解析排序响应失败: {e}")
            return list(range(min(max_index, 10)))  # 返回原始顺序
    
    async def parallel_search(self, intent: SearchIntent) -> List[SearchResult]:
        """并行执行多种搜索策略 - ✅ 已完成
        
        Args:
            intent: 搜索意图
            
        Returns:
            List[SearchResult]: 合并后的搜索结果
        """
        try:
            filters = self._build_search_filters(intent)
            
            # 准备并行搜索任务
            tasks = []
            
            # 语义搜索
            if intent.semantic_query:
                tasks.append(
                    self.search_service.semantic_search(
                        query=intent.semantic_query,
                        filters=filters,
                        top_k=15
                    )
                )
            
            # 关键词搜索
            if intent.keywords:
                tasks.append(
                    self.search_service.keyword_search(
                        query=" ".join(intent.keywords),
                        filters=filters,
                        top_k=15
                    )
                )
            
            # 执行并行搜索
            results_list = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 合并结果
            all_results = []
            for results in results_list:
                if isinstance(results, list):
                    all_results.extend(results)
            
            # 去重和排序
            unique_results = self._deduplicate_results(all_results)
            
            return unique_results[:20]  # 返回前20个结果
            
        except Exception as e:
            logger.error(f"并行搜索失败: {e}")
            return []
    
    def _deduplicate_results(self, results: List[SearchResult]) -> List[SearchResult]:
        """去重搜索结果 - ✅ 已完成"""
        seen_paths = set()
        unique_results = []
        
        # 按相关性分数排序
        sorted_results = sorted(results, key=lambda x: x.relevance_score, reverse=True)
        
        for result in sorted_results:
            if result.file_path not in seen_paths:
                seen_paths.add(result.file_path)
                unique_results.append(result)
        
        return unique_results
