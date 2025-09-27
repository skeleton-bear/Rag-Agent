"""
文件相关数据模型
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
from pathlib import Path


class FileType(Enum):
    """文件类型枚举"""
    TEXT = "text"
    PDF = "pdf"
    WORD = "word"
    EXCEL = "excel"
    POWERPOINT = "powerpoint"
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    CODE = "code"
    ARCHIVE = "archive"
    OTHER = "other"


@dataclass
class FileInfo:
    """文件信息模型 - ✅ 已完成"""
    id: str
    name: str
    path: str
    size: int
    mime_type: str
    created_at: datetime
    modified_at: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def file_type(self) -> FileType:
        """根据MIME类型推断文件类型"""
        if self.mime_type.startswith('text/'):
            return FileType.TEXT
        elif 'pdf' in self.mime_type:
            return FileType.PDF
        elif 'word' in self.mime_type or 'document' in self.mime_type:
            return FileType.WORD
        elif 'excel' in self.mime_type or 'sheet' in self.mime_type:
            return FileType.EXCEL
        elif 'powerpoint' in self.mime_type or 'presentation' in self.mime_type:
            return FileType.POWERPOINT
        elif self.mime_type.startswith('image/'):
            return FileType.IMAGE
        elif self.mime_type.startswith('video/'):
            return FileType.VIDEO
        elif self.mime_type.startswith('audio/'):
            return FileType.AUDIO
        elif any(ext in self.name.lower() for ext in ['.py', '.js', '.java', '.cpp', '.c', '.h']):
            return FileType.CODE
        elif any(ext in self.name.lower() for ext in ['.zip', '.rar', '.tar', '.gz']):
            return FileType.ARCHIVE
        else:
            return FileType.OTHER
    
    @property
    def extension(self) -> str:
        """获取文件扩展名"""
        return Path(self.path).suffix.lower()


@dataclass
class FileMetadata:
    """文件元数据模型 - ✅ 已完成"""
    file_path: str
    file_type: str
    encoding: str
    language: Optional[str] = None
    author: Optional[str] = None
    title: Optional[str] = None
    keywords: List[str] = field(default_factory=list)
    content_hash: Optional[str] = None
    word_count: Optional[int] = None
    page_count: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'file_path': self.file_path,
            'file_type': self.file_type,
            'encoding': self.encoding,
            'language': self.language,
            'author': self.author,
            'title': self.title,
            'keywords': self.keywords,
            'content_hash': self.content_hash,
            'word_count': self.word_count,
            'page_count': self.page_count
        }


@dataclass
class FileTreeNode:
    """文件树节点模型 - ✅ 已完成"""
    name: str
    path: str
    is_directory: bool
    size: Optional[int] = None
    children: List['FileTreeNode'] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def add_child(self, child: 'FileTreeNode'):
        """添加子节点"""
        self.children.append(child)
    
    def find_child(self, name: str) -> Optional['FileTreeNode']:
        """查找子节点"""
        for child in self.children:
            if child.name == name:
                return child
        return None
    
    def get_total_size(self) -> int:
        """计算总大小（包括子节点）"""
        if not self.is_directory:
            return self.size or 0
        
        total = 0
        for child in self.children:
            total += child.get_total_size()
        return total
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'name': self.name,
            'path': self.path,
            'is_directory': self.is_directory,
            'size': self.size,
            'children': [child.to_dict() for child in self.children],
            'metadata': self.metadata
        }


@dataclass
class FileTree:
    """文件树模型 - ✅ 已完成"""
    root: FileTreeNode
    total_files: int
    total_size: int
    
    @classmethod
    def from_path(cls, root_path: str, max_depth: int = 3) -> 'FileTree':
        """从路径创建文件树"""
        root_node = FileTreeNode(
            name=Path(root_path).name or root_path,
            path=root_path,
            is_directory=True
        )
        
        total_files = 0
        total_size = 0
        
        def build_tree(node: FileTreeNode, current_depth: int):
            nonlocal total_files, total_size
            
            if current_depth >= max_depth:
                return
            
            try:
                path = Path(node.path)
                if not path.exists() or not path.is_dir():
                    return
                
                for item in path.iterdir():
                    if item.name.startswith('.'):  # 跳过隐藏文件
                        continue
                    
                    child_node = FileTreeNode(
                        name=item.name,
                        path=str(item),
                        is_directory=item.is_dir(),
                        size=item.stat().st_size if item.is_file() else None
                    )
                    
                    node.add_child(child_node)
                    
                    if item.is_file():
                        total_files += 1
                        total_size += item.stat().st_size
                    elif item.is_dir():
                        build_tree(child_node, current_depth + 1)
                        
            except (PermissionError, OSError):
                # 跳过无权限访问的目录
                pass
        
        build_tree(root_node, 0)
        
        return cls(
            root=root_node,
            total_files=total_files,
            total_size=total_size
        )


@dataclass
class IndexingResult:
    """索引结果模型 - ✅ 已完成"""
    success: bool
    total_files: int
    indexed_files: int
    failed_files: int
    errors: List[str] = field(default_factory=list)
    duration: float = 0.0
    
    def add_error(self, error: str):
        """添加错误信息"""
        self.errors.append(error)
        self.failed_files += 1
    
    def add_success(self):
        """添加成功计数"""
        self.indexed_files += 1
    
    @property
    def success_rate(self) -> float:
        """计算成功率"""
        if self.total_files == 0:
            return 0.0
        return self.indexed_files / self.total_files


@dataclass
class SearchResult:
    """搜索结果模型 - ✅ 已完成"""
    id: str
    title: str
    content: str
    file_path: str
    file_type: str
    size: int
    modified_time: str
    relevance_score: float
    highlights: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'id': self.id,
            'title': self.title,
            'content': self.content,
            'file_path': self.file_path,
            'file_type': self.file_type,
            'size': self.size,
            'modified_time': self.modified_time,
            'relevance_score': self.relevance_score,
            'highlights': self.highlights,
            'metadata': self.metadata
        }


@dataclass
class FileReference:
    """文件引用 - ✅ 已完成"""
    file_path: str
    file_name: str
    content_snippet: str
    relevance_score: float


@dataclass
class FileOperation:
    """文件操作 - ✅ 已完成"""
    operation_type: str  # move, copy, delete, rename, organize
    source_path: str
    target_path: Optional[str] = None
    priority: int = 5
    description: str = ""


@dataclass
class OperationResult:
    """操作结果 - ✅ 已完成"""
    success: bool
    message: str
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass 
class FileOrganizationPlan:
    """文件整理计划 - ✅ 已完成"""
    source_directory: str
    strategy: str
    operations: List[FileOperation] = field(default_factory=list)
    estimated_time: int = 0  # 预估时间（秒）
    estimated_space_saved: int = 0  # 预估节省空间（字节）
