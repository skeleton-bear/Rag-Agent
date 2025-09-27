"""
聊天相关数据模型
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any, Literal
from enum import Enum


class MessageRole(Enum):
    """消息角色枚举"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


@dataclass
class FileReference:
    """文件引用模型 - ✅ 已完成"""
    file_path: str
    file_name: str
    content_snippet: str
    page_number: Optional[int] = None
    line_number: Optional[int] = None
    relevance_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'file_path': self.file_path,
            'file_name': self.file_name,
            'content_snippet': self.content_snippet,
            'page_number': self.page_number,
            'line_number': self.line_number,
            'relevance_score': self.relevance_score
        }


@dataclass
class ChatMessage:
    """聊天消息模型 - ✅ 已完成"""
    id: str
    session_id: str
    role: Literal["user", "assistant", "system"]
    content: str
    timestamp: datetime
    sources: List[FileReference] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def add_source(self, source: FileReference):
        """添加文件引用"""
        self.sources.append(source)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'id': self.id,
            'session_id': self.session_id,
            'role': self.role,
            'content': self.content,
            'timestamp': self.timestamp.isoformat(),
            'sources': [source.to_dict() for source in self.sources],
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ChatMessage':
        """从字典创建实例"""
        sources = [FileReference(**source) for source in data.get('sources', [])]
        return cls(
            id=data['id'],
            session_id=data['session_id'],
            role=data['role'],
            content=data['content'],
            timestamp=datetime.fromisoformat(data['timestamp']),
            sources=sources,
            metadata=data.get('metadata', {})
        )


@dataclass
class ChatSession:
    """聊天会话模型 - ✅ 已完成"""
    id: str
    created_at: datetime
    updated_at: datetime
    title: Optional[str] = None
    messages: List[ChatMessage] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    
    def add_message(self, message: ChatMessage):
        """添加消息到会话"""
        self.messages.append(message)
        self.updated_at = datetime.now()
    
    def get_message_count(self) -> int:
        """获取消息数量"""
        return len(self.messages)
    
    def get_last_message(self) -> Optional[ChatMessage]:
        """获取最后一条消息"""
        return self.messages[-1] if self.messages else None
    
    def clear_messages(self):
        """清空消息"""
        self.messages.clear()
        self.updated_at = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'id': self.id,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'title': self.title,
            'message_count': self.get_message_count(),
            'context': self.context
        }


@dataclass
class ChatRequest:
    """聊天请求模型 - ✅ 已完成"""
    message: str
    session_id: str
    context: Dict[str, Any] = field(default_factory=dict)
    stream: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'message': self.message,
            'session_id': self.session_id,
            'context': self.context,
            'stream': self.stream
        }


@dataclass
class ChatResponse:
    """聊天响应模型 - ✅ 已完成"""
    message: ChatMessage
    sources: List[FileReference]
    took: float
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'message': self.message.to_dict(),
            'sources': [source.to_dict() for source in self.sources],
            'took': self.took
        }


@dataclass
class QuestionAnalysis:
    """问题分析结果模型 - ✅ 已完成"""
    question: str
    intent: str
    keywords: List[str]
    entities: List[str]
    question_type: str  # factual, comparison, summary, etc.
    confidence: float
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'question': self.question,
            'intent': self.intent,
            'keywords': self.keywords,
            'entities': self.entities,
            'question_type': self.question_type,
            'confidence': self.confidence
        }


@dataclass
class QAResponse:
    """问答响应模型 - ✅ 已完成"""
    answer: str
    confidence: float
    sources: List[FileReference]
    reasoning: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'answer': self.answer,
            'confidence': self.confidence,
            'sources': [source.to_dict() for source in self.sources],
            'reasoning': self.reasoning
        }
