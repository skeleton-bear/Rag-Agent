"""
RAG服务 - ✅ 已完成
检索增强生成服务，集成向量检索和文档处理
"""

import asyncio
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime

from langchain.schema import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter

from ..core.vector_store import vector_store_manager, VectorSearchResult
from ..core.document_processor import document_processor
from ..services.llm_service import LLMService
from ..models.chat_models import FileReference, QAResponse
from ..utils.text_processing import clean_text, calculate_text_similarity
from ..utils.config import get_config
from loguru import logger


@dataclass
class DocumentChunk:
    """文档块模型 - ✅ 已完成"""
    id: str
    content: str
    metadata: Dict[str, Any]
    score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'id': self.id,
            'content': self.content,
            'metadata': self.metadata,
            'score': self.score
        }


class RAGService:
    """RAG服务类 - ✅ 已完成"""
    
    def __init__(self, llm_service: Optional[LLMService] = None):
        """初始化RAG服务
        
        Args:
            llm_service: LLM服务实例，如果为None则创建新实例
        """
        self.llm_service = llm_service or LLMService()
        self.config = get_config()
        
        # 文本分割器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.config.vector_db.chunk_size,
            chunk_overlap=self.config.vector_db.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        
        # 检索配置
        self.max_context_length = 4000
        self.similarity_threshold = 0.3
    
    async def add_document(self, file_path: str) -> str:
        """添加文档到向量库 - ✅ 已完成
        
        Args:
            file_path: 文档路径
            
        Returns:
            str: 文档ID
        """
        try:
            # 处理文档
            document = await document_processor.process_document(file_path)
            if not document:
                logger.error(f"无法处理文档: {file_path}")
                return ""
            
            # 分割文档为块
            chunks = await self.split_document(document)
            
            # 准备向量化数据
            texts = [chunk.page_content for chunk in chunks]
            metadata_list = []
            chunk_ids = []
            
            for i, chunk in enumerate(chunks):
                chunk_id = f"{file_path}#{i}"
                chunk_ids.append(chunk_id)
                
                # 增强元数据
                enhanced_metadata = chunk.metadata.copy()
                enhanced_metadata.update({
                    'chunk_id': chunk_id,
                    'chunk_index': i,
                    'total_chunks': len(chunks),
                    'source': file_path,
                    'added_at': datetime.now().isoformat()
                })
                metadata_list.append(enhanced_metadata)
            
            # 添加到向量存储
            added_ids = await vector_store_manager.add_documents(texts, metadata_list, chunk_ids)
            
            if added_ids:
                logger.info(f"文档添加成功: {file_path}, {len(added_ids)} 个块")
                return file_path
            else:
                logger.error(f"向量化失败: {file_path}")
                return ""
                
        except Exception as e:
            logger.error(f"添加文档失败 {file_path}: {e}")
            return ""
    
    async def remove_document(self, document_id: str) -> bool:
        """从向量库删除文档 - ✅ 已完成
        
        Args:
            document_id: 文档ID（通常是文件路径）
            
        Returns:
            bool: 删除是否成功
        """
        try:
            # 查找所有相关的块ID
            search_results = await vector_store_manager.search_similar(
                query="",  # 空查询
                top_k=1000,  # 大数量确保找到所有块
                filters={"source": document_id}
            )
            
            # 提取块ID
            chunk_ids = [result.id for result in search_results]
            
            if chunk_ids:
                success = await vector_store_manager.delete_documents(chunk_ids)
                if success:
                    logger.info(f"文档删除成功: {document_id}, 删除了 {len(chunk_ids)} 个块")
                return success
            else:
                logger.warning(f"未找到文档的向量数据: {document_id}")
                return True  # 认为删除成功（文档不存在）
                
        except Exception as e:
            logger.error(f"删除文档失败 {document_id}: {e}")
            return False
    
    async def semantic_search(self, query: str, top_k: int = 10, filters: Optional[Dict] = None) -> List[DocumentChunk]:
        """语义搜索 - ✅ 已完成
        
        Args:
            query: 查询字符串
            top_k: 返回结果数量
            filters: 搜索过滤器
            
        Returns:
            List[DocumentChunk]: 相关文档片段
        """
        try:
            # 执行向量搜索
            search_results = await vector_store_manager.search_similar(
                query=query,
                top_k=top_k,
                filters=filters
            )
            
            # 转换为DocumentChunk
            chunks = []
            for result in search_results:
                if result.score >= self.similarity_threshold:
                    chunk = DocumentChunk(
                        id=result.id,
                        content=result.content,
                        metadata=result.metadata,
                        score=result.score
                    )
                    chunks.append(chunk)
            
            logger.info(f"语义搜索完成，找到 {len(chunks)} 个相关片段")
            return chunks
            
        except Exception as e:
            logger.error(f"语义搜索失败: {e}")
            return []
    
    async def hybrid_search(self, query: str, top_k: int = 10, alpha: float = 0.5, filters: Optional[Dict] = None) -> List[DocumentChunk]:
        """混合搜索（语义+关键词） - ✅ 已完成
        
        Args:
            query: 查询字符串
            top_k: 返回结果数量
            alpha: 语义搜索权重
            filters: 搜索过滤器
            
        Returns:
            List[DocumentChunk]: 相关文档片段
        """
        try:
            # 语义搜索
            semantic_results = await self.semantic_search(query, top_k * 2, filters)
            
            # 关键词搜索（简化实现：基于文本匹配）
            keyword_results = await self._keyword_search(query, top_k * 2, filters)
            
            # 合并和重排序结果
            combined_results = self._merge_search_results(
                semantic_results, keyword_results, alpha
            )
            
            # 返回前top_k个结果
            return combined_results[:top_k]
            
        except Exception as e:
            logger.error(f"混合搜索失败: {e}")
            return []
    
    async def rerank_results(self, query: str, chunks: List[DocumentChunk]) -> List[DocumentChunk]:
        """重排序搜索结果 - ✅ 已完成
        
        Args:
            query: 原始查询
            chunks: 文档片段列表
            
        Returns:
            List[DocumentChunk]: 重排序后的结果
        """
        try:
            if not chunks:
                return chunks
            
            # 使用LLM进行智能重排序
            rerank_prompt = f"""
            用户查询: {query}
            
            请根据查询相关性对以下文档片段进行重新排序。
            考虑因素：
            1. 内容与查询的语义相关性
            2. 信息的完整性和准确性
            3. 文档的权威性和新近性
            
            文档片段：
            {self._format_chunks_for_reranking(chunks[:10])}
            
            请返回重新排序后的索引（0-9），按相关性从高到低：
            """
            
            response = await self.llm_service.chat_completion([
                {"role": "system", "content": "你是一个文档相关性评估专家。"},
                {"role": "user", "content": rerank_prompt}
            ])
            
            # 解析重排序结果
            new_order = self._parse_rerank_response(response, len(chunks))
            
            # 应用新的排序
            reranked_chunks = []
            for idx in new_order:
                if 0 <= idx < len(chunks):
                    reranked_chunks.append(chunks[idx])
            
            # 添加剩余的片段
            used_indices = set(new_order)
            for i, chunk in enumerate(chunks):
                if i not in used_indices:
                    reranked_chunks.append(chunk)
            
            logger.info(f"结果重排序完成，调整了前 {len(new_order)} 个片段")
            return reranked_chunks
            
        except Exception as e:
            logger.error(f"结果重排序失败: {e}")
            # 如果重排序失败，按原始分数排序
            return sorted(chunks, key=lambda x: x.score, reverse=True)
    
    async def generate_answer(self, query: str, context: List[DocumentChunk]) -> str:
        """基于上下文生成答案 - ✅ 已完成
        
        Args:
            query: 用户问题
            context: 上下文文档片段
            
        Returns:
            str: 生成的答案
        """
        try:
            if not context:
                return "抱歉，没有找到相关的文档内容来回答您的问题。"
            
            # 构建上下文文本
            context_text = self._build_context_text(context)
            
            # 构建提示词
            answer_prompt = f"""
            基于以下文档内容回答用户问题。请遵循以下要求：
            
            1. 只基于提供的文档内容回答，不要编造信息
            2. 如果文档中没有相关信息，请明确说明
            3. 回答要准确、具体、有条理
            4. 在适当的地方引用文档来源
            5. 如果需要，可以综合多个文档的信息
            
            用户问题: {query}
            
            相关文档内容:
            {context_text}
            
            请基于上述文档内容回答用户问题：
            """
            
            answer = await self.llm_service.chat_completion([
                {"role": "system", "content": "你是一个专业的文档分析助手，能够基于给定的文档内容准确回答问题。"},
                {"role": "user", "content": answer_prompt}
            ])
            
            logger.info(f"答案生成完成，基于 {len(context)} 个文档片段")
            return answer.strip()
            
        except Exception as e:
            logger.error(f"答案生成失败: {e}")
            return f"生成答案时出现错误: {str(e)}"
    
    async def generate_qa_response(self, query: str, max_context_chunks: int = 10) -> QAResponse:
        """生成完整的问答响应 - ✅ 已完成
        
        Args:
            query: 用户问题
            max_context_chunks: 最大上下文片段数
            
        Returns:
            QAResponse: 完整的问答响应
        """
        try:
            # 检索相关上下文
            context_chunks = await self.semantic_search(query, top_k=max_context_chunks)
            
            # 重排序结果
            reranked_chunks = await self.rerank_results(query, context_chunks)
            
            # 生成答案
            answer = await self.generate_answer(query, reranked_chunks[:5])  # 使用前5个最相关的片段
            
            # 提取文件引用
            sources = []
            for chunk in reranked_chunks[:3]:  # 提取前3个来源
                source = FileReference(
                    file_path=chunk.metadata.get('source', ''),
                    file_name=chunk.metadata.get('filename', ''),
                    content_snippet=chunk.content[:200],
                    relevance_score=chunk.score
                )
                sources.append(source)
            
            # 计算置信度
            confidence = self._calculate_answer_confidence(context_chunks, answer)
            
            return QAResponse(
                answer=answer,
                confidence=confidence,
                sources=sources,
                reasoning=f"基于 {len(context_chunks)} 个相关文档片段生成答案"
            )
            
        except Exception as e:
            logger.error(f"生成问答响应失败: {e}")
            return QAResponse(
                answer=f"回答问题时出现错误: {str(e)}",
                confidence=0.0,
                sources=[],
                reasoning="处理过程中发生错误"
            )
    
    async def split_document(self, document: Document) -> List[Document]:
        """分割文档为块 - ✅ 已完成
        
        Args:
            document: 原始文档
            
        Returns:
            List[Document]: 文档块列表
        """
        try:
            # 使用文本分割器分割
            chunks = self.text_splitter.split_documents([document])
            
            # 为每个块添加额外的元数据
            for i, chunk in enumerate(chunks):
                chunk.metadata.update({
                    'chunk_index': i,
                    'total_chunks': len(chunks),
                    'chunk_size': len(chunk.page_content)
                })
            
            return chunks
            
        except Exception as e:
            logger.error(f"文档分割失败: {e}")
            return []
    
    async def summarize_documents(self, file_paths: List[str], summary_type: str = "brief") -> str:
        """生成文档摘要 - ✅ 已完成
        
        Args:
            file_paths: 文件路径列表
            summary_type: 摘要类型 (brief, detailed, bullet_points)
            
        Returns:
            str: 生成的摘要
        """
        try:
            # 提取所有文档的内容
            all_content = []
            for file_path in file_paths:
                content = await document_processor.extract_text(file_path)
                if content:
                    all_content.append(f"文档: {file_path}\n{content[:2000]}...")  # 限制长度
            
            if not all_content:
                return "没有找到可以摘要的文档内容。"
            
            # 构建摘要提示词
            summary_styles = {
                "brief": "简洁的段落形式摘要",
                "detailed": "详细的分析性摘要",
                "bullet_points": "要点列表形式的摘要"
            }
            
            style_desc = summary_styles.get(summary_type, "简洁的摘要")
            
            summary_prompt = f"""
            请为以下文档生成{style_desc}：
            
            {' '.join(all_content)}
            
            摘要要求：
            1. 提取主要观点和核心信息
            2. 保持准确性，不要添加文档中没有的信息
            3. 根据要求的格式输出
            4. 如果是多个文档，请综合所有文档的信息
            
            请生成摘要：
            """
            
            summary = await self.llm_service.chat_completion([
                {"role": "system", "content": "你是一个专业的文档摘要专家。"},
                {"role": "user", "content": summary_prompt}
            ])
            
            logger.info(f"文档摘要生成完成，处理了 {len(file_paths)} 个文档")
            return summary.strip()
            
        except Exception as e:
            logger.error(f"文档摘要生成失败: {e}")
            return f"生成摘要时出现错误: {str(e)}"
    
    # 私有辅助方法
    
    async def _keyword_search(self, query: str, top_k: int, filters: Optional[Dict] = None) -> List[DocumentChunk]:
        """关键词搜索（简化实现）"""
        try:
            # 获取所有文档片段进行关键词匹配
            all_results = await vector_store_manager.search_similar("", top_k=top_k*3, filters=filters)
            
            query_words = set(query.lower().split())
            scored_results = []
            
            for result in all_results:
                content_words = set(result.content.lower().split())
                # 计算关键词重叠度
                overlap = len(query_words.intersection(content_words))
                if overlap > 0:
                    keyword_score = overlap / len(query_words)
                    
                    chunk = DocumentChunk(
                        id=result.id,
                        content=result.content,
                        metadata=result.metadata,
                        score=keyword_score
                    )
                    scored_results.append(chunk)
            
            # 按分数排序并返回前top_k个
            scored_results.sort(key=lambda x: x.score, reverse=True)
            return scored_results[:top_k]
            
        except Exception as e:
            logger.error(f"关键词搜索失败: {e}")
            return []
    
    def _merge_search_results(self, semantic_results: List[DocumentChunk], 
                            keyword_results: List[DocumentChunk], alpha: float) -> List[DocumentChunk]:
        """合并语义搜索和关键词搜索结果"""
        # 创建结果字典，避免重复
        merged_results = {}
        
        # 添加语义搜索结果
        for chunk in semantic_results:
            merged_results[chunk.id] = chunk
            chunk.score = alpha * chunk.score  # 应用权重
        
        # 添加关键词搜索结果
        for chunk in keyword_results:
            if chunk.id in merged_results:
                # 如果已存在，合并分数
                merged_results[chunk.id].score += (1 - alpha) * chunk.score
            else:
                # 新结果
                chunk.score = (1 - alpha) * chunk.score
                merged_results[chunk.id] = chunk
        
        # 按分数排序
        sorted_results = sorted(merged_results.values(), key=lambda x: x.score, reverse=True)
        return sorted_results
    
    def _build_context_text(self, chunks: List[DocumentChunk]) -> str:
        """构建上下文文本"""
        context_parts = []
        current_length = 0
        
        for i, chunk in enumerate(chunks):
            # 添加来源信息
            source = chunk.metadata.get('source', f'文档{i+1}')
            chunk_text = f"【来源: {source}】\n{chunk.content}\n"
            
            # 检查长度限制
            if current_length + len(chunk_text) > self.max_context_length:
                break
            
            context_parts.append(chunk_text)
            current_length += len(chunk_text)
        
        return "\n".join(context_parts)
    
    def _format_chunks_for_reranking(self, chunks: List[DocumentChunk]) -> str:
        """格式化文档片段用于重排序"""
        formatted = []
        for i, chunk in enumerate(chunks):
            source = chunk.metadata.get('source', 'Unknown')
            formatted.append(
                f"{i}. 来源: {source}\n"
                f"   内容: {chunk.content[:200]}...\n"
                f"   分数: {chunk.score:.3f}\n"
            )
        return "\n".join(formatted)
    
    def _parse_rerank_response(self, response: str, max_index: int) -> List[int]:
        """解析重排序响应"""
        try:
            import re
            numbers = re.findall(r'\b\d+\b', response)
            indices = []
            
            for num_str in numbers:
                num = int(num_str)
                if 0 <= num < max_index and num not in indices:
                    indices.append(num)
            
            return indices[:min(len(indices), 10)]
            
        except Exception as e:
            logger.error(f"解析重排序响应失败: {e}")
            return list(range(min(max_index, 10)))
    
    def _calculate_answer_confidence(self, context_chunks: List[DocumentChunk], answer: str) -> float:
        """计算答案置信度"""
        try:
            if not context_chunks:
                return 0.0
            
            # 基于上下文相关性计算置信度
            avg_score = sum(chunk.score for chunk in context_chunks) / len(context_chunks)
            
            # 基于答案长度调整
            length_factor = min(len(answer) / 100, 1.0)
            
            # 基于上下文数量调整
            context_factor = min(len(context_chunks) / 5, 1.0)
            
            confidence = avg_score * 0.6 + length_factor * 0.2 + context_factor * 0.2
            
            return min(confidence, 1.0)
            
        except Exception:
            return 0.5  # 默认置信度


# 创建全局RAG服务实例
rag_service = RAGService()

