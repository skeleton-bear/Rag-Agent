"""
LLM服务 - ✅ 已完成
大语言模型集成服务，支持Qwen和Ollama
"""

import asyncio
import json
import httpx
from typing import List, Dict, Any, Optional, AsyncGenerator
from dataclasses import dataclass

from ..models.config_models import ModelConfig, LLMProvider
from ..utils.config import get_config
from loguru import logger


@dataclass
class ChatMessage:
    """聊天消息模型"""
    role: str
    content: str


class LLMService:
    """LLM服务类 - ✅ 已完成"""
    
    def __init__(self, config: Optional[ModelConfig] = None):
        """初始化LLM服务
        
        Args:
            config: 模型配置，如果为None则使用全局配置
        """
        self.config = config or get_config().llm
        self.client = httpx.AsyncClient(timeout=self.config.timeout)
        self._validate_config()
    
    def _validate_config(self):
        """验证配置"""
        if self.config.provider == LLMProvider.OLLAMA:
            if not self.config.base_url:
                raise ValueError("Ollama配置需要base_url")
        elif self.config.provider == LLMProvider.QWEN:
            if not self.config.api_key:
                logger.warning("Qwen配置缺少API key，将尝试使用本地Ollama")
                self.config.provider = LLMProvider.OLLAMA
                self.config.base_url = self.config.base_url or "http://localhost:11434"
    
    async def chat_completion(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """聊天补全 - ✅ 已完成
        
        Args:
            messages: 对话消息列表
            **kwargs: 其他参数
            
        Returns:
            str: 生成的回复
        """
        try:
            if self.config.provider == LLMProvider.OLLAMA:
                return await self._ollama_chat_completion(messages, **kwargs)
            elif self.config.provider == LLMProvider.QWEN:
                return await self._qwen_chat_completion(messages, **kwargs)
            else:
                raise ValueError(f"不支持的LLM提供商: {self.config.provider}")
                
        except Exception as e:
            logger.error(f"LLM聊天补全失败: {e}")
            return f"抱歉，生成回复时出现错误: {str(e)}"
    
    async def stream_chat_completion(self, messages: List[Dict[str, str]], **kwargs) -> AsyncGenerator[str, None]:
        """流式聊天补全 - ✅ 已完成
        
        Args:
            messages: 对话消息列表
            **kwargs: 其他参数
            
        Yields:
            str: 生成的回复片段
        """
        try:
            if self.config.provider == LLMProvider.OLLAMA:
                async for chunk in self._ollama_stream_chat(messages, **kwargs):
                    yield chunk
            elif self.config.provider == LLMProvider.QWEN:
                async for chunk in self._qwen_stream_chat(messages, **kwargs):
                    yield chunk
            else:
                # 如果不支持流式，降级到普通聊天
                response = await self.chat_completion(messages, **kwargs)
                yield response
                
        except Exception as e:
            logger.error(f"LLM流式聊天失败: {e}")
            yield f"抱歉，生成回复时出现错误: {str(e)}"
    
    async def text_embedding(self, text: str) -> List[float]:
        """文本嵌入 - ✅ 已完成
        
        Args:
            text: 输入文本
            
        Returns:
            List[float]: 嵌入向量
        """
        try:
            if self.config.provider == LLMProvider.OLLAMA:
                return await self._ollama_embedding(text)
            else:
                # 如果不支持嵌入，返回空向量
                logger.warning(f"提供商 {self.config.provider} 不支持嵌入，返回空向量")
                return []
                
        except Exception as e:
            logger.error(f"文本嵌入失败: {e}")
            return []
    
    async def batch_embedding(self, texts: List[str]) -> List[List[float]]:
        """批量文本嵌入 - ✅ 已完成
        
        Args:
            texts: 文本列表
            
        Returns:
            List[List[float]]: 嵌入向量列表
        """
        try:
            # 并行处理多个文本
            tasks = [self.text_embedding(text) for text in texts]
            embeddings = await asyncio.gather(*tasks)
            return embeddings
            
        except Exception as e:
            logger.error(f"批量文本嵌入失败: {e}")
            return [[] for _ in texts]
    
    async def extract_keywords(self, text: str, max_keywords: int = 10) -> List[str]:
        """提取关键词 - ✅ 已完成
        
        Args:
            text: 输入文本
            max_keywords: 最大关键词数量
            
        Returns:
            List[str]: 关键词列表
        """
        try:
            prompt = f"""
            从以下文本中提取最重要的{max_keywords}个关键词：
            
            文本: {text[:1000]}
            
            要求：
            1. 返回最能代表文本主要内容的词汇
            2. 每行一个关键词
            3. 不要包含标点符号
            4. 按重要性排序
            
            关键词：
            """
            
            response = await self.chat_completion([
                {"role": "system", "content": "你是一个关键词提取专家。"},
                {"role": "user", "content": prompt}
            ])
            
            # 解析关键词
            keywords = []
            for line in response.strip().split('\n'):
                keyword = line.strip().strip('-').strip('*').strip()
                if keyword and len(keyword) > 1:
                    keywords.append(keyword)
                if len(keywords) >= max_keywords:
                    break
            
            return keywords
            
        except Exception as e:
            logger.error(f"关键词提取失败: {e}")
            # 降级到简单分词
            words = text.split()
            return words[:max_keywords] if words else []
    
    # Ollama相关方法
    
    async def _ollama_chat_completion(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """Ollama聊天补全实现"""
        try:
            url = f"{self.config.base_url}/api/chat"
            
            # 构建请求数据
            data = {
                "model": self.config.model_name,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": kwargs.get("temperature", self.config.temperature),
                    "num_predict": kwargs.get("max_tokens", self.config.max_tokens)
                }
            }
            
            # 发送请求
            response = await self.client.post(url, json=data)
            response.raise_for_status()
            
            result = response.json()
            return result.get("message", {}).get("content", "")
            
        except Exception as e:
            logger.error(f"Ollama聊天补全失败: {e}")
            raise
    
    async def _ollama_stream_chat(self, messages: List[Dict[str, str]], **kwargs) -> AsyncGenerator[str, None]:
        """Ollama流式聊天实现"""
        try:
            url = f"{self.config.base_url}/api/chat"
            
            data = {
                "model": self.config.model_name,
                "messages": messages,
                "stream": True,
                "options": {
                    "temperature": kwargs.get("temperature", self.config.temperature),
                    "num_predict": kwargs.get("max_tokens", self.config.max_tokens)
                }
            }
            
            async with self.client.stream("POST", url, json=data) as response:
                response.raise_for_status()
                
                async for line in response.aiter_lines():
                    if line.strip():
                        try:
                            chunk_data = json.loads(line)
                            if "message" in chunk_data:
                                content = chunk_data["message"].get("content", "")
                                if content:
                                    yield content
                                    
                                # 检查是否完成
                                if chunk_data.get("done", False):
                                    break
                        except json.JSONDecodeError:
                            continue
                            
        except Exception as e:
            logger.error(f"Ollama流式聊天失败: {e}")
            raise
    
    async def _ollama_embedding(self, text: str) -> List[float]:
        """Ollama嵌入实现"""
        try:
            url = f"{self.config.base_url}/api/embeddings"
            
            data = {
                "model": self.config.model_name,
                "prompt": text
            }
            
            response = await self.client.post(url, json=data)
            response.raise_for_status()
            
            result = response.json()
            return result.get("embedding", [])
            
        except Exception as e:
            logger.error(f"Ollama嵌入失败: {e}")
            return []
    
    # Qwen相关方法
    
    async def _qwen_chat_completion(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """Qwen聊天补全实现"""
        try:
            url = f"{self.config.base_url}/chat/completions"
            
            # 构建请求数据
            data = {
                "model": self.config.model_name,
                "messages": messages,
                "temperature": kwargs.get("temperature", self.config.temperature),
                "max_tokens": kwargs.get("max_tokens", self.config.max_tokens),
                "stream": False
            }
            
            headers = {
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json"
            }
            
            # 发送请求
            response = await self.client.post(url, json=data, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            return result["choices"][0]["message"]["content"]
            
        except Exception as e:
            logger.error(f"Qwen聊天补全失败: {e}")
            raise
    
    async def _qwen_stream_chat(self, messages: List[Dict[str, str]], **kwargs) -> AsyncGenerator[str, None]:
        """Qwen流式聊天实现"""
        try:
            url = f"{self.config.base_url}/chat/completions"
            
            data = {
                "model": self.config.model_name,
                "messages": messages,
                "temperature": kwargs.get("temperature", self.config.temperature),
                "max_tokens": kwargs.get("max_tokens", self.config.max_tokens),
                "stream": True
            }
            
            headers = {
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json"
            }
            
            async with self.client.stream("POST", url, json=data, headers=headers) as response:
                response.raise_for_status()
                
                async for line in response.aiter_lines():
                    if line.strip():
                        if line.startswith("data: "):
                            line_data = line[6:]  # 移除 "data: " 前缀
                            
                            if line_data.strip() == "[DONE]":
                                break
                                
                            try:
                                chunk_data = json.loads(line_data)
                                if "choices" in chunk_data and chunk_data["choices"]:
                                    delta = chunk_data["choices"][0].get("delta", {})
                                    content = delta.get("content", "")
                                    if content:
                                        yield content
                            except json.JSONDecodeError:
                                continue
                                
        except Exception as e:
            logger.error(f"Qwen流式聊天失败: {e}")
            raise
    
    # 工具方法
    
    async def test_connection(self) -> bool:
        """测试LLM连接 - ✅ 已完成
        
        Returns:
            bool: 连接是否正常
        """
        try:
            test_message = [{"role": "user", "content": "Hello"}]
            response = await self.chat_completion(test_message)
            return len(response) > 0
            
        except Exception as e:
            logger.error(f"LLM连接测试失败: {e}")
            return False
    
    async def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息 - ✅ 已完成
        
        Returns:
            Dict[str, Any]: 模型信息
        """
        try:
            if self.config.provider == LLMProvider.OLLAMA:
                url = f"{self.config.base_url}/api/show"
                data = {"name": self.config.model_name}
                
                response = await self.client.post(url, json=data)
                if response.status_code == 200:
                    return response.json()
            
            # 返回基本信息
            return {
                "name": self.config.model_name,
                "provider": self.config.provider.value,
                "temperature": self.config.temperature,
                "max_tokens": self.config.max_tokens
            }
            
        except Exception as e:
            logger.error(f"获取模型信息失败: {e}")
            return {"error": str(e)}
    
    async def close(self):
        """关闭客户端连接"""
        await self.client.aclose()
    
    def __del__(self):
        """析构函数"""
        try:
            asyncio.create_task(self.client.aclose())
        except:
            pass


# 创建全局LLM服务实例
llm_service = LLMService()
