"""
问答Agent - ✅ 已完成
处理基于文档的智能问答任务
"""

import re
import asyncio
from typing import List, Dict, Any, Optional, Tuple, AsyncGenerator
from dataclasses import dataclass
from datetime import datetime

from ..models.chat_models import QuestionAnalysis, QAResponse, FileReference
from ..services.rag_service import RAGService, DocumentChunk
from ..services.llm_service import LLMService
from ..utils.text_processing import extract_keywords, clean_text
from loguru import logger


@dataclass
class QuestionContext:
    """问题上下文 - ✅ 已完成"""
    question: str
    conversation_history: List[Dict[str, str]]
    user_preferences: Dict[str, Any]
    session_context: Dict[str, Any]


@dataclass
class AnswerValidation:
    """答案验证结果 - ✅ 已完成"""
    is_valid: bool
    confidence_score: float
    issues: List[str]
    suggestions: List[str]


class QAAgent:
    """问答Agent类 - ✅ 已完成"""
    
    def __init__(self, llm_service: LLMService, rag_service: RAGService):
        """初始化问答Agent
        
        Args:
            llm_service: LLM服务实例
            rag_service: RAG服务实例
        """
        self.llm_service = llm_service
        self.rag_service = rag_service
        
        # 问题类型分类
        self.question_types = {
            "factual": ["什么", "谁", "哪里", "when", "what", "who", "where"],
            "explanatory": ["为什么", "如何", "怎么", "why", "how"],
            "comparison": ["比较", "对比", "区别", "相同", "不同", "compare", "difference"],
            "summary": ["总结", "摘要", "概括", "summarize", "summary"],
            "analytical": ["分析", "评估", "判断", "analyze", "evaluate"],
            "procedural": ["步骤", "流程", "方法", "procedure", "process", "method"]
        }
        
        # 答案质量阈值
        self.min_confidence_threshold = 0.6
        self.min_context_relevance = 0.5
    
    async def analyze_question(self, question: str) -> QuestionAnalysis:
        """分析用户问题 - ✅ 已完成
        
        Args:
            question: 用户问题
            
        Returns:
            QuestionAnalysis: 问题分析结果
        """
        try:
            # 清理问题文本
            cleaned_question = clean_text(question)
            
            # 提取关键词
            keywords = extract_keywords(cleaned_question, max_keywords=8)
            
            # 识别问题类型
            question_type = self._identify_question_type(cleaned_question)
            
            # 提取实体
            entities = await self._extract_entities(cleaned_question)
            
            # 使用LLM进行深度分析
            intent = await self._analyze_question_intent(cleaned_question)
            
            # 计算分析置信度
            confidence = self._calculate_analysis_confidence(cleaned_question, keywords, entities)
            
            analysis = QuestionAnalysis(
                question=cleaned_question,
                intent=intent,
                keywords=keywords,
                entities=entities,
                question_type=question_type,
                confidence=confidence
            )
            
            logger.info(f"问题分析完成: {question_type}, 置信度: {confidence}")
            return analysis
            
        except Exception as e:
            logger.error(f"问题分析失败: {e}")
            # 返回基础分析
            return QuestionAnalysis(
                question=question,
                intent="factual",
                keywords=extract_keywords(question, max_keywords=5),
                entities=[],
                question_type="factual",
                confidence=0.5
            )
    
    async def retrieve_context(self, analysis: QuestionAnalysis, max_chunks: int = 10) -> List[DocumentChunk]:
        """检索相关上下文 - ✅ 已完成
        
        Args:
            analysis: 问题分析结果
            max_chunks: 最大上下文片段数
            
        Returns:
            List[DocumentChunk]: 相关文档片段
        """
        try:
            # 构建检索查询
            retrieval_query = await self._build_retrieval_query(analysis)
            
            # 执行语义搜索
            context_chunks = await self.rag_service.semantic_search(
                query=retrieval_query,
                top_k=max_chunks * 2  # 获取更多候选结果
            )
            
            # 过滤低质量结果
            filtered_chunks = [
                chunk for chunk in context_chunks 
                if chunk.score >= self.min_context_relevance
            ]
            
            # 多样性过滤（避免来源过于集中）
            diverse_chunks = self._ensure_source_diversity(filtered_chunks)
            
            logger.info(f"上下文检索完成，找到 {len(diverse_chunks)} 个相关片段")
            return diverse_chunks[:max_chunks]
            
        except Exception as e:
            logger.error(f"上下文检索失败: {e}")
            return []
    
    async def generate_answer(self, question: str, context: List[DocumentChunk]) -> QAResponse:
        """生成答案 - ✅ 已完成
        
        Args:
            question: 用户问题
            context: 相关上下文片段
            
        Returns:
            QAResponse: 完整的问答响应
        """
        try:
            if not context:
                return QAResponse(
                    answer="抱歉，我没有找到相关的文档内容来回答您的问题。",
                    confidence=0.0,
                    sources=[],
                    reasoning="未找到相关上下文"
                )
            
            # 分析问题以确定回答策略
            analysis = await self.analyze_question(question)
            
            # 生成答案
            answer = await self._generate_contextual_answer(question, context, analysis)
            
            # 提取来源引用
            sources = self._extract_answer_sources(context[:5])  # 最多5个来源
            
            # 计算答案置信度
            confidence = await self._calculate_answer_confidence(question, answer, context)
            
            # 生成推理过程说明
            reasoning = self._generate_reasoning_explanation(analysis, context)
            
            response = QAResponse(
                answer=answer,
                confidence=confidence,
                sources=sources,
                reasoning=reasoning
            )
            
            logger.info(f"答案生成完成，置信度: {confidence}")
            return response
            
        except Exception as e:
            logger.error(f"答案生成失败: {e}")
            return QAResponse(
                answer=f"生成答案时出现错误: {str(e)}",
                confidence=0.0,
                sources=[],
                reasoning="处理过程中发生错误"
            )
    
    async def stream_answer(self, question: str, context: List[DocumentChunk]) -> AsyncGenerator[str, None]:
        """流式生成答案 - ✅ 已完成
        
        Args:
            question: 用户问题
            context: 相关上下文片段
            
        Yields:
            str: 答案片段
        """
        try:
            if not context:
                yield "抱歉，我没有找到相关的文档内容来回答您的问题。"
                return
            
            # 分析问题
            analysis = await self.analyze_question(question)
            
            # 构建流式提示词
            prompt = await self._build_streaming_prompt(question, context, analysis)
            
            # 流式生成答案
            async for chunk in self.llm_service.stream_chat_completion([
                {"role": "system", "content": "你是一个专业的文档分析助手，能够基于给定的文档内容准确回答问题。"},
                {"role": "user", "content": prompt}
            ]):
                yield chunk
                
        except Exception as e:
            logger.error(f"流式答案生成失败: {e}")
            yield f"生成答案时出现错误: {str(e)}"
    
    async def validate_answer(self, question: str, answer: str, context: List[DocumentChunk]) -> AnswerValidation:
        """验证答案质量 - ✅ 已完成
        
        Args:
            question: 原始问题
            answer: 生成的答案
            context: 使用的上下文
            
        Returns:
            AnswerValidation: 验证结果
        """
        try:
            issues = []
            suggestions = []
            
            # 1. 检查答案长度
            if len(answer.strip()) < 10:
                issues.append("答案过于简短")
                suggestions.append("提供更详细的回答")
            elif len(answer) > 2000:
                issues.append("答案过于冗长")
                suggestions.append("简化回答内容")
            
            # 2. 检查是否基于上下文
            context_relevance = await self._check_context_relevance(answer, context)
            if context_relevance < 0.3:
                issues.append("答案与提供的文档内容关联度较低")
                suggestions.append("更紧密地基于文档内容回答")
            
            # 3. 检查是否直接回答了问题
            question_relevance = await self._check_question_relevance(question, answer)
            if question_relevance < 0.5:
                issues.append("答案没有直接回答用户问题")
                suggestions.append("确保答案直接针对用户问题")
            
            # 4. 使用LLM进行质量评估
            llm_validation = await self._llm_validate_answer(question, answer, context)
            
            # 计算总体置信度
            confidence_factors = [
                min(len(answer) / 100, 1.0) * 0.2,  # 长度因素
                context_relevance * 0.3,  # 上下文相关性
                question_relevance * 0.3,  # 问题相关性
                llm_validation.get('quality_score', 0.5) * 0.2  # LLM评分
            ]
            
            confidence = sum(confidence_factors)
            is_valid = confidence >= self.min_confidence_threshold and len(issues) == 0
            
            return AnswerValidation(
                is_valid=is_valid,
                confidence_score=confidence,
                issues=issues,
                suggestions=suggestions
            )
            
        except Exception as e:
            logger.error(f"答案验证失败: {e}")
            return AnswerValidation(
                is_valid=False,
                confidence_score=0.0,
                issues=[f"验证过程出错: {str(e)}"],
                suggestions=["请重新生成答案"]
            )
    
    async def improve_answer(self, question: str, original_answer: str, 
                           validation: AnswerValidation, context: List[DocumentChunk]) -> str:
        """改进答案 - ✅ 已完成
        
        Args:
            question: 原始问题
            original_answer: 原始答案
            validation: 验证结果
            context: 上下文片段
            
        Returns:
            str: 改进后的答案
        """
        try:
            if validation.is_valid:
                return original_answer
            
            # 构建改进提示词
            improvement_prompt = f"""
            原始问题: {question}
            
            原始答案:
            {original_answer}
            
            发现的问题:
            {'; '.join(validation.issues)}
            
            改进建议:
            {'; '.join(validation.suggestions)}
            
            相关文档内容:
            {self._format_context_for_improvement(context)}
            
            请根据发现的问题和建议，重新生成一个更好的答案。要求：
            1. 解决所有提到的问题
            2. 严格基于提供的文档内容
            3. 直接回答用户问题
            4. 保持适当的长度和详细程度
            
            改进后的答案：
            """
            
            improved_answer = await self.llm_service.chat_completion([
                {"role": "system", "content": "你是一个专业的答案改进专家。"},
                {"role": "user", "content": improvement_prompt}
            ])
            
            logger.info("答案改进完成")
            return improved_answer.strip()
            
        except Exception as e:
            logger.error(f"答案改进失败: {e}")
            return original_answer
    
    async def multi_turn_qa(self, current_question: str, conversation_history: List[Dict[str, str]]) -> QAResponse:
        """多轮问答 - ✅ 已完成
        
        Args:
            current_question: 当前问题
            conversation_history: 对话历史
            
        Returns:
            QAResponse: 问答响应
        """
        try:
            # 构建包含历史上下文的问题
            contextual_question = await self._build_contextual_question(current_question, conversation_history)
            
            # 分析问题
            analysis = await self.analyze_question(contextual_question)
            
            # 检索上下文
            context = await self.retrieve_context(analysis)
            
            # 生成答案
            response = await self.generate_answer(contextual_question, context)
            
            # 更新推理说明以包含多轮对话信息
            response.reasoning = f"基于多轮对话上下文和 {len(context)} 个文档片段生成答案"
            
            return response
            
        except Exception as e:
            logger.error(f"多轮问答失败: {e}")
            return QAResponse(
                answer=f"处理多轮对话时出现错误: {str(e)}",
                confidence=0.0,
                sources=[],
                reasoning="多轮对话处理失败"
            )
    
    # 私有辅助方法
    
    def _identify_question_type(self, question: str) -> str:
        """识别问题类型"""
        question_lower = question.lower()
        
        # 统计各类型关键词出现次数
        type_scores = {}
        for qtype, keywords in self.question_types.items():
            score = sum(1 for keyword in keywords if keyword in question_lower)
            if score > 0:
                type_scores[qtype] = score
        
        # 返回得分最高的类型
        if type_scores:
            return max(type_scores, key=type_scores.get)
        
        return "factual"  # 默认类型
    
    async def _extract_entities(self, question: str) -> List[str]:
        """提取问题中的实体"""
        try:
            entity_prompt = f"""
            从以下问题中提取关键实体（人名、地名、组织名、产品名、概念等）：
            
            问题: {question}
            
            请列出主要的实体，每行一个：
            """
            
            response = await self.llm_service.chat_completion([
                {"role": "system", "content": "你是一个实体提取专家。"},
                {"role": "user", "content": entity_prompt}
            ])
            
            # 解析实体
            entities = []
            for line in response.strip().split('\n'):
                entity = line.strip().strip('-').strip('*').strip()
                if entity and len(entity) > 1:
                    entities.append(entity)
            
            return entities[:10]  # 最多返回10个实体
            
        except Exception as e:
            logger.error(f"实体提取失败: {e}")
            return []
    
    async def _analyze_question_intent(self, question: str) -> str:
        """分析问题意图"""
        try:
            intent_prompt = f"""
            分析以下问题的主要意图：
            
            问题: {question}
            
            可能的意图类型：
            1. factual - 寻求事实信息
            2. explanatory - 寻求解释说明
            3. comparison - 进行比较分析
            4. summary - 需要总结概括
            5. analytical - 需要深度分析
            6. procedural - 寻求操作方法
            
            请选择最符合的意图类型：
            """
            
            response = await self.llm_service.chat_completion([
                {"role": "system", "content": "你是一个意图分析专家。"},
                {"role": "user", "content": intent_prompt}
            ])
            
            # 提取意图
            intent = response.strip().lower()
            if intent in self.question_types:
                return intent
            
            return "factual"  # 默认意图
            
        except Exception as e:
            logger.error(f"意图分析失败: {e}")
            return "factual"
    
    def _calculate_analysis_confidence(self, question: str, keywords: List[str], entities: List[str]) -> float:
        """计算分析置信度"""
        confidence = 0.5  # 基础置信度
        
        # 根据问题长度调整
        if len(question.split()) >= 5:
            confidence += 0.2
        
        # 根据关键词数量调整
        if len(keywords) >= 3:
            confidence += 0.1
        
        # 根据实体数量调整
        if len(entities) >= 2:
            confidence += 0.1
        
        # 根据问题清晰度调整
        if any(word in question.lower() for word in ['什么', '如何', '为什么', 'what', 'how', 'why']):
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    async def _build_retrieval_query(self, analysis: QuestionAnalysis) -> str:
        """构建检索查询"""
        try:
            # 基础查询：原问题 + 关键词
            query_parts = [analysis.question]
            
            # 添加关键词
            if analysis.keywords:
                query_parts.extend(analysis.keywords[:5])  # 最多5个关键词
            
            # 添加实体
            if analysis.entities:
                query_parts.extend(analysis.entities[:3])  # 最多3个实体
            
            # 根据问题类型调整查询
            if analysis.question_type == "comparison":
                query_parts.append("比较 对比 区别")
            elif analysis.question_type == "summary":
                query_parts.append("总结 概述 摘要")
            elif analysis.question_type == "procedural":
                query_parts.append("步骤 方法 流程")
            
            retrieval_query = " ".join(query_parts)
            return retrieval_query[:500]  # 限制查询长度
            
        except Exception as e:
            logger.error(f"构建检索查询失败: {e}")
            return analysis.question
    
    def _ensure_source_diversity(self, chunks: List[DocumentChunk], max_per_source: int = 3) -> List[DocumentChunk]:
        """确保来源多样性"""
        source_counts = {}
        diverse_chunks = []
        
        for chunk in chunks:
            source = chunk.metadata.get('source', 'unknown')
            source_count = source_counts.get(source, 0)
            
            if source_count < max_per_source:
                diverse_chunks.append(chunk)
                source_counts[source] = source_count + 1
        
        return diverse_chunks
    
    async def _generate_contextual_answer(self, question: str, context: List[DocumentChunk], 
                                        analysis: QuestionAnalysis) -> str:
        """生成基于上下文的答案"""
        try:
            # 构建上下文文本
            context_text = "\n\n".join([
                f"文档 {i+1}：{chunk.metadata.get('source', '未知来源')}\n{chunk.content}"
                for i, chunk in enumerate(context[:5])
            ])
            
            # 根据问题类型选择回答策略
            if analysis.question_type == "summary":
                strategy = "请提供简洁的总结性回答"
            elif analysis.question_type == "comparison":
                strategy = "请进行详细的比较分析"
            elif analysis.question_type == "explanatory":
                strategy = "请提供详细的解释说明"
            elif analysis.question_type == "procedural":
                strategy = "请提供清晰的步骤说明"
            else:
                strategy = "请提供准确的事实性回答"
            
            answer_prompt = f"""
            基于以下文档内容回答用户问题。
            
            用户问题: {question}
            问题类型: {analysis.question_type}
            回答策略: {strategy}
            
            相关文档内容:
            {context_text}
            
            回答要求：
            1. 严格基于提供的文档内容
            2. 直接回答用户问题
            3. 保持逻辑清晰、条理分明
            4. 在适当地方引用文档来源
            5. 如果文档中没有完整信息，请明确说明
            
            请回答：
            """
            
            answer = await self.llm_service.chat_completion([
                {"role": "system", "content": "你是一个专业的文档分析助手。"},
                {"role": "user", "content": answer_prompt}
            ])
            
            return answer.strip()
            
        except Exception as e:
            logger.error(f"生成上下文答案失败: {e}")
            return "生成答案时出现错误，请稍后重试。"
    
    def _extract_answer_sources(self, context: List[DocumentChunk]) -> List[FileReference]:
        """提取答案来源"""
        sources = []
        
        for chunk in context:
            source = FileReference(
                file_path=chunk.metadata.get('source', ''),
                file_name=chunk.metadata.get('filename', ''),
                content_snippet=chunk.content[:200],
                relevance_score=chunk.score
            )
            sources.append(source)
        
        return sources
    
    async def _calculate_answer_confidence(self, question: str, answer: str, 
                                         context: List[DocumentChunk]) -> float:
        """计算答案置信度"""
        try:
            confidence_factors = []
            
            # 1. 上下文质量因素
            if context:
                avg_context_score = sum(chunk.score for chunk in context) / len(context)
                confidence_factors.append(avg_context_score * 0.4)
            
            # 2. 答案长度因素
            answer_length_score = min(len(answer) / 200, 1.0)
            confidence_factors.append(answer_length_score * 0.2)
            
            # 3. 问题-答案相关性
            qa_relevance = await self._check_question_relevance(question, answer)
            confidence_factors.append(qa_relevance * 0.3)
            
            # 4. 答案完整性
            completeness_score = 1.0 if "抱歉" not in answer and "不知道" not in answer else 0.5
            confidence_factors.append(completeness_score * 0.1)
            
            return sum(confidence_factors)
            
        except Exception as e:
            logger.error(f"计算答案置信度失败: {e}")
            return 0.5
    
    def _generate_reasoning_explanation(self, analysis: QuestionAnalysis, 
                                      context: List[DocumentChunk]) -> str:
        """生成推理过程说明"""
        reasoning_parts = []
        
        reasoning_parts.append(f"识别问题类型为：{analysis.question_type}")
        reasoning_parts.append(f"提取关键词：{', '.join(analysis.keywords[:3])}")
        
        if analysis.entities:
            reasoning_parts.append(f"识别实体：{', '.join(analysis.entities[:3])}")
        
        reasoning_parts.append(f"检索到 {len(context)} 个相关文档片段")
        
        if context:
            sources = list(set(chunk.metadata.get('source', 'unknown') for chunk in context[:3]))
            reasoning_parts.append(f"主要来源包括：{', '.join(sources)}")
        
        return "；".join(reasoning_parts)
    
    async def _build_streaming_prompt(self, question: str, context: List[DocumentChunk], 
                                    analysis: QuestionAnalysis) -> str:
        """构建流式生成的提示词"""
        context_text = "\n\n".join([
            f"【文档{i+1}】{chunk.content[:500]}"
            for i, chunk in enumerate(context[:3])
        ])
        
        return f"""
        基于以下文档内容回答问题。请逐步生成回答，确保基于文档内容。
        
        问题：{question}
        
        相关文档：
        {context_text}
        
        请开始回答：
        """
    
    async def _check_context_relevance(self, answer: str, context: List[DocumentChunk]) -> float:
        """检查答案与上下文的相关性"""
        try:
            if not context:
                return 0.0
            
            # 简化实现：检查答案中是否包含上下文的关键信息
            context_text = " ".join([chunk.content for chunk in context])
            
            # 使用文本相似度计算相关性
            from ..utils.text_processing import calculate_text_similarity
            return calculate_text_similarity(answer, context_text)
            
        except Exception as e:
            logger.error(f"检查上下文相关性失败: {e}")
            return 0.5
    
    async def _check_question_relevance(self, question: str, answer: str) -> float:
        """检查答案与问题的相关性"""
        try:
            from ..utils.text_processing import calculate_text_similarity
            return calculate_text_similarity(question, answer)
            
        except Exception as e:
            logger.error(f"检查问题相关性失败: {e}")
            return 0.5
    
    async def _llm_validate_answer(self, question: str, answer: str, 
                                 context: List[DocumentChunk]) -> Dict[str, Any]:
        """使用LLM验证答案质量"""
        try:
            validation_prompt = f"""
            请评估以下答案的质量：
            
            问题：{question}
            答案：{answer}
            
            评估标准：
            1. 是否直接回答了问题
            2. 答案是否基于提供的文档内容
            3. 答案是否逻辑清晰
            4. 答案是否完整
            
            请给出0-1之间的质量分数，并说明理由：
            """
            
            response = await self.llm_service.chat_completion([
                {"role": "system", "content": "你是一个答案质量评估专家。"},
                {"role": "user", "content": validation_prompt}
            ])
            
            # 提取分数（简化实现）
            import re
            score_match = re.search(r'(\d+\.?\d*)', response)
            quality_score = float(score_match.group(1)) if score_match else 0.5
            
            return {
                "quality_score": min(quality_score, 1.0),
                "evaluation": response
            }
            
        except Exception as e:
            logger.error(f"LLM答案验证失败: {e}")
            return {"quality_score": 0.5, "evaluation": "验证失败"}
    
    def _format_context_for_improvement(self, context: List[DocumentChunk]) -> str:
        """格式化上下文用于答案改进"""
        formatted_context = []
        
        for i, chunk in enumerate(context[:3]):
            formatted_context.append(
                f"文档{i+1}：{chunk.metadata.get('source', 'unknown')}\n"
                f"内容：{chunk.content[:300]}...\n"
            )
        
        return "\n".join(formatted_context)
    
    async def _build_contextual_question(self, current_question: str, 
                                       conversation_history: List[Dict[str, str]]) -> str:
        """构建包含对话历史的上下文问题"""
        try:
            if not conversation_history:
                return current_question
            
            # 获取最近几轮对话
            recent_history = conversation_history[-6:]  # 最多3轮对话
            
            context_prompt = f"""
            基于以下对话历史，重新表述当前问题，使其包含必要的上下文信息：
            
            对话历史：
            {self._format_conversation_history(recent_history)}
            
            当前问题：{current_question}
            
            请生成一个包含上下文的完整问题：
            """
            
            contextual_question = await self.llm_service.chat_completion([
                {"role": "system", "content": "你是一个对话上下文分析专家。"},
                {"role": "user", "content": context_prompt}
            ])
            
            return contextual_question.strip()
            
        except Exception as e:
            logger.error(f"构建上下文问题失败: {e}")
            return current_question
    
    def _format_conversation_history(self, history: List[Dict[str, str]]) -> str:
        """格式化对话历史"""
        formatted = []
        for i, turn in enumerate(history):
            role = turn.get("role", "unknown")
            content = turn.get("content", "")
            formatted.append(f"{role}: {content[:200]}")
        
        return "\n".join(formatted)

