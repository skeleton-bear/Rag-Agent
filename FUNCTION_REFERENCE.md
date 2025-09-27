# RAG Agent 函数开发参考文档

## 目录
- [后端模块](#后端模块)
  - [Agent模块](#agent模块)
  - [服务层](#服务层)
  - [API接口层](#api接口层)
  - [核心组件](#核心组件)
  - [数据模型](#数据模型)
  - [工具函数](#工具函数)
- [前端模块](#前端模块)
  - [页面组件](#页面组件)
  - [通用组件](#通用组件)
  - [自定义Hooks](#自定义hooks)
  - [状态管理](#状态管理)
  - [API服务](#api服务)
  - [类型定义](#类型定义)

---

## 后端模块

### Agent模块

#### `backend/src/agents/file_search_agent.py`
**功能**: 文件搜索Agent，处理文件查找相关的智能任务

```python
class FileSearchAgent:
    """文件搜索Agent类"""
    
    def __init__(self, llm_service: LLMService, search_service: SearchService):
        """初始化文件搜索Agent
        
        Args:
            llm_service: LLM服务实例
            search_service: 搜索服务实例
        """
    
    async def understand_search_intent(self, query: str) -> SearchIntent:
        """理解用户搜索意图
        
        Args:
            query: 用户查询字符串
            
        Returns:
            SearchIntent: 解析后的搜索意图对象
        """
    
    async def execute_search(self, intent: SearchIntent) -> List[SearchResult]:
        """执行搜索操作
        
        Args:
            intent: 搜索意图对象
            
        Returns:
            List[SearchResult]: 搜索结果列表
        """
    
    async def rank_results(self, results: List[SearchResult], query: str) -> List[SearchResult]:
        """对搜索结果进行智能排序
        
        Args:
            results: 原始搜索结果
            query: 原始查询
            
        Returns:
            List[SearchResult]: 排序后的结果
        """
    
    async def generate_search_summary(self, results: List[SearchResult]) -> str:
        """生成搜索结果摘要
        
        Args:
            results: 搜索结果列表
            
        Returns:
            str: 搜索摘要文本
        """
```

#### `backend/src/agents/qa_agent.py`
**功能**: 问答Agent，处理基于文档的智能问答 - ✅ 已完成

```python
class QAAgent:
    """问答Agent类"""
    
    def __init__(self, llm_service: LLMService, rag_service: RAGService):
        """初始化问答Agent
        
        Args:
            llm_service: LLM服务实例
            rag_service: RAG服务实例
        """
    
    async def analyze_question(self, question: str) -> QuestionAnalysis:
        """分析用户问题
        
        Args:
            question: 用户问题
            
        Returns:
            QuestionAnalysis: 问题分析结果
        """
    
    async def retrieve_context(self, analysis: QuestionAnalysis) -> List[DocumentChunk]:
        """检索相关上下文
        
        Args:
            analysis: 问题分析结果
            
        Returns:
            List[DocumentChunk]: 相关文档片段
        """
    
    async def generate_answer(self, question: str, context: List[DocumentChunk]) -> QAResponse:
        """生成答案
        
        Args:
            question: 用户问题
            context: 相关上下文
            
        Returns:
            QAResponse: 完整的问答响应
        """
    
    async def stream_answer(self, question: str, context: List[DocumentChunk]) -> AsyncGenerator[str, None]:
        """流式生成答案
        
        Args:
            question: 用户问题
            context: 相关上下文
            
        Yields:
            str: 答案片段
        """
```

#### `backend/src/agents/file_manager_agent.py`
**功能**: 文件管理Agent，处理文件操作相关任务 - ✅ 已完成

```python
class FileManagerAgent:
    """文件管理Agent类"""
    
    def __init__(self, file_service: FileService):
        """初始化文件管理Agent
        
        Args:
            file_service: 文件服务实例
        """
    
    async def parse_operation(self, instruction: str) -> FileOperation:
        """解析文件操作指令
        
        Args:
            instruction: 操作指令字符串
            
        Returns:
            FileOperation: 解析后的操作对象
        """
    
    async def validate_operation(self, operation: FileOperation) -> OperationValidation:
        """验证操作的安全性和合法性
        
        Args:
            operation: 文件操作对象
            
        Returns:
            OperationValidation: 验证结果
        """
    
    async def execute_batch_operation(self, operations: List[FileOperation]) -> BatchOperationResult:
        """执行批量文件操作
        
        Args:
            operations: 文件操作列表
            
        Returns:
            BatchOperationResult: 批量操作结果
        """
    
    async def organize_files(self, directory: str, strategy: str) -> OrganizationResult:
        """智能整理文件
        
        Args:
            directory: 目标目录
            strategy: 整理策略
            
        Returns:
            OrganizationResult: 整理结果
        """
```

#### `backend/src/agents/agent_graph.py`
**功能**: LangGraph工作流定义，协调各个Agent的工作

```python
class AgentGraphBuilder:
    """Agent图构建器"""
    
    def __init__(self):
        """初始化图构建器"""
    
    def build_file_search_graph(self) -> StateGraph:
        """构建文件搜索工作流图
        
        Returns:
            StateGraph: 搜索工作流图
        """
    
    def build_qa_graph(self) -> StateGraph:
        """构建问答工作流图
        
        Returns:
            StateGraph: 问答工作流图
        """
    
    def build_file_management_graph(self) -> StateGraph:
        """构建文件管理工作流图
        
        Returns:
            StateGraph: 文件管理工作流图
        """

class AgentOrchestrator:
    """Agent编排器"""
    
    def __init__(self):
        """初始化编排器"""
    
    async def route_request(self, request: AgentRequest) -> str:
        """路由请求到合适的Agent
        
        Args:
            request: Agent请求对象
            
        Returns:
            str: 目标Agent名称
        """
    
    async def execute_workflow(self, workflow_name: str, input_data: dict) -> dict:
        """执行指定的工作流
        
        Args:
            workflow_name: 工作流名称
            input_data: 输入数据
            
        Returns:
            dict: 执行结果
        """
```

### 服务层

#### `backend/src/services/file_service.py`
**功能**: 文件索引、监控和基础操作服务 - ✅ 已完成

```python
class FileService:
    """文件服务类"""
    
    def __init__(self, db_manager: DatabaseManager):
        """初始化文件服务
        
        Args:
            db_manager: 数据库管理器
        """
    
    async def index_directory(self, directory_path: str, recursive: bool = True) -> IndexingResult:
        """索引目录下的文件
        
        Args:
            directory_path: 目录路径
            recursive: 是否递归索引
            
        Returns:
            IndexingResult: 索引结果
        """
    
    async def update_file_index(self, file_path: str) -> bool:
        """更新单个文件的索引
        
        Args:
            file_path: 文件路径
            
        Returns:
            bool: 更新是否成功
        """
    
    async def get_file_metadata(self, file_path: str) -> FileMetadata:
        """获取文件元数据
        
        Args:
            file_path: 文件路径
            
        Returns:
            FileMetadata: 文件元数据对象
        """
    
    async def search_files(self, query: str, filters: Dict[str, Any] = None) -> List[FileInfo]:
        """搜索文件
        
        Args:
            query: 搜索查询
            filters: 搜索过滤器
            
        Returns:
            List[FileInfo]: 文件信息列表
        """
    
    async def get_file_tree(self, root_path: str, max_depth: int = 3) -> FileTree:
        """获取文件树结构
        
        Args:
            root_path: 根路径
            max_depth: 最大深度
            
        Returns:
            FileTree: 文件树对象
        """
    
    async def move_file(self, source: str, destination: str) -> bool:
        """移动文件
        
        Args:
            source: 源路径
            destination: 目标路径
            
        Returns:
            bool: 操作是否成功
        """
    
    async def delete_file(self, file_path: str) -> bool:
        """删除文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            bool: 删除是否成功
        """
```

#### `backend/src/services/rag_service.py`
**功能**: RAG检索增强生成服务 - ✅ 已完成

```python
class RAGService:
    """RAG服务类"""
    
    def __init__(self, vector_store: VectorStore, llm_service: LLMService):
        """初始化RAG服务
        
        Args:
            vector_store: 向量存储实例
            llm_service: LLM服务实例
        """
    
    async def add_document(self, document: Document) -> str:
        """添加文档到向量库
        
        Args:
            document: 文档对象
            
        Returns:
            str: 文档ID
        """
    
    async def remove_document(self, document_id: str) -> bool:
        """从向量库删除文档
        
        Args:
            document_id: 文档ID
            
        Returns:
            bool: 删除是否成功
        """
    
    async def semantic_search(self, query: str, top_k: int = 10) -> List[DocumentChunk]:
        """语义搜索
        
        Args:
            query: 查询字符串
            top_k: 返回结果数量
            
        Returns:
            List[DocumentChunk]: 相关文档片段
        """
    
    async def hybrid_search(self, query: str, top_k: int = 10, alpha: float = 0.5) -> List[DocumentChunk]:
        """混合搜索（语义+关键词）
        
        Args:
            query: 查询字符串
            top_k: 返回结果数量
            alpha: 语义搜索权重
            
        Returns:
            List[DocumentChunk]: 相关文档片段
        """
    
    async def rerank_results(self, query: str, chunks: List[DocumentChunk]) -> List[DocumentChunk]:
        """重排序搜索结果
        
        Args:
            query: 原始查询
            chunks: 文档片段列表
            
        Returns:
            List[DocumentChunk]: 重排序后的结果
        """
    
    async def generate_answer(self, query: str, context: List[DocumentChunk]) -> str:
        """基于上下文生成答案
        
        Args:
            query: 用户问题
            context: 上下文文档片段
            
        Returns:
            str: 生成的答案
        """
```

#### `backend/src/services/llm_service.py`
**功能**: 大语言模型集成服务

```python
class LLMService:
    """LLM服务类"""
    
    def __init__(self, model_config: ModelConfig):
        """初始化LLM服务
        
        Args:
            model_config: 模型配置
        """
    
    async def chat_completion(self, messages: List[ChatMessage], **kwargs) -> str:
        """聊天补全
        
        Args:
            messages: 对话消息列表
            **kwargs: 其他参数
            
        Returns:
            str: 生成的回复
        """
    
    async def stream_chat_completion(self, messages: List[ChatMessage], **kwargs) -> AsyncGenerator[str, None]:
        """流式聊天补全
        
        Args:
            messages: 对话消息列表
            **kwargs: 其他参数
            
        Yields:
            str: 生成的回复片段
        """
    
    async def text_embedding(self, text: str) -> List[float]:
        """文本嵌入
        
        Args:
            text: 输入文本
            
        Returns:
            List[float]: 嵌入向量
        """
    
    async def batch_embedding(self, texts: List[str]) -> List[List[float]]:
        """批量文本嵌入
        
        Args:
            texts: 文本列表
            
        Returns:
            List[List[float]]: 嵌入向量列表
        """
    
    async def extract_keywords(self, text: str, max_keywords: int = 10) -> List[str]:
        """提取关键词
        
        Args:
            text: 输入文本
            max_keywords: 最大关键词数量
            
        Returns:
            List[str]: 关键词列表
        """
```

#### `backend/src/services/search_service.py`
**功能**: 混合搜索服务

```python
class SearchService:
    """搜索服务类"""
    
    def __init__(self, vector_store: VectorStore, keyword_index: KeywordIndex):
        """初始化搜索服务
        
        Args:
            vector_store: 向量存储
            keyword_index: 关键词索引
        """
    
    async def semantic_search(self, query: str, filters: Dict = None, top_k: int = 10) -> List[SearchResult]:
        """语义搜索
        
        Args:
            query: 搜索查询
            filters: 搜索过滤器
            top_k: 返回结果数量
            
        Returns:
            List[SearchResult]: 搜索结果
        """
    
    async def keyword_search(self, query: str, filters: Dict = None, top_k: int = 10) -> List[SearchResult]:
        """关键词搜索
        
        Args:
            query: 搜索查询
            filters: 搜索过滤器
            top_k: 返回结果数量
            
        Returns:
            List[SearchResult]: 搜索结果
        """
    
    async def hybrid_search(self, query: str, semantic_weight: float = 0.7, **kwargs) -> List[SearchResult]:
        """混合搜索
        
        Args:
            query: 搜索查询
            semantic_weight: 语义搜索权重
            **kwargs: 其他参数
            
        Returns:
            List[SearchResult]: 合并后的搜索结果
        """
    
    async def get_search_suggestions(self, partial_query: str, limit: int = 5) -> List[str]:
        """获取搜索建议
        
        Args:
            partial_query: 部分查询字符串
            limit: 建议数量限制
            
        Returns:
            List[str]: 搜索建议列表
        """
```

### API接口层

#### `backend/src/api/endpoints/search.py`
**功能**: 搜索相关API端点

```python
@router.post("/semantic")
async def semantic_search(request: SemanticSearchRequest) -> SemanticSearchResponse:
    """语义搜索API
    
    Args:
        request: 语义搜索请求
        
    Returns:
        SemanticSearchResponse: 搜索结果
    """

@router.post("/keyword")
async def keyword_search(request: KeywordSearchRequest) -> KeywordSearchResponse:
    """关键词搜索API
    
    Args:
        request: 关键词搜索请求
        
    Returns:
        KeywordSearchResponse: 搜索结果
    """

@router.post("/hybrid")
async def hybrid_search(request: HybridSearchRequest) -> HybridSearchResponse:
    """混合搜索API
    
    Args:
        request: 混合搜索请求
        
    Returns:
        HybridSearchResponse: 搜索结果
    """

@router.get("/suggestions")
async def get_search_suggestions(q: str, limit: int = 5) -> List[str]:
    """获取搜索建议
    
    Args:
        q: 查询字符串
        limit: 建议数量
        
    Returns:
        List[str]: 搜索建议
    """
```

#### `backend/src/api/endpoints/chat.py`
**功能**: 聊天相关API端点

```python
@router.post("/message")
async def send_message(request: ChatRequest) -> ChatResponse:
    """发送聊天消息
    
    Args:
        request: 聊天请求
        
    Returns:
        ChatResponse: 聊天响应
    """

@router.post("/stream")
async def stream_chat(request: ChatRequest) -> StreamingResponse:
    """流式聊天响应
    
    Args:
        request: 聊天请求
        
    Returns:
        StreamingResponse: 流式响应
    """

@router.get("/history/{session_id}")
async def get_chat_history(session_id: str, limit: int = 50) -> List[ChatMessage]:
    """获取聊天历史
    
    Args:
        session_id: 会话ID
        limit: 消息数量限制
        
    Returns:
        List[ChatMessage]: 聊天历史
    """

@router.delete("/session/{session_id}")
async def clear_chat_session(session_id: str) -> dict:
    """清除聊天会话
    
    Args:
        session_id: 会话ID
        
    Returns:
        dict: 操作结果
    """
```

#### `backend/src/api/endpoints/files.py`
**功能**: 文件管理API端点

```python
@router.get("/tree")
async def get_file_tree(root_path: str = "/", max_depth: int = 3) -> FileTreeResponse:
    """获取文件树
    
    Args:
        root_path: 根路径
        max_depth: 最大深度
        
    Returns:
        FileTreeResponse: 文件树结构
    """

@router.get("/{file_id}/content")
async def get_file_content(file_id: str) -> FileContentResponse:
    """获取文件内容
    
    Args:
        file_id: 文件ID
        
    Returns:
        FileContentResponse: 文件内容
    """

@router.post("/batch-operation")
async def batch_file_operation(request: BatchOperationRequest) -> BatchOperationResponse:
    """批量文件操作
    
    Args:
        request: 批量操作请求
        
    Returns:
        BatchOperationResponse: 操作结果
    """

@router.get("/recent")
async def get_recent_files(limit: int = 20) -> List[FileInfo]:
    """获取最近访问的文件
    
    Args:
        limit: 文件数量限制
        
    Returns:
        List[FileInfo]: 最近文件列表
    """
```

#### `backend/src/api/endpoints/websocket.py`
**功能**: WebSocket连接处理

```python
@router.websocket("/chat/{session_id}")
async def websocket_chat(websocket: WebSocket, session_id: str):
    """聊天WebSocket连接
    
    Args:
        websocket: WebSocket连接
        session_id: 会话ID
    """

@router.websocket("/file-monitor")
async def websocket_file_monitor(websocket: WebSocket):
    """文件监控WebSocket连接
    
    Args:
        websocket: WebSocket连接
    """

@router.websocket("/system")
async def websocket_system_status(websocket: WebSocket):
    """系统状态WebSocket连接
    
    Args:
        websocket: WebSocket连接
    """

class WebSocketManager:
    """WebSocket连接管理器"""
    
    def __init__(self):
        """初始化WebSocket管理器"""
    
    async def connect(self, websocket: WebSocket, client_id: str):
        """连接WebSocket客户端
        
        Args:
            websocket: WebSocket连接
            client_id: 客户端ID
        """
    
    async def disconnect(self, client_id: str):
        """断开WebSocket客户端
        
        Args:
            client_id: 客户端ID
        """
    
    async def broadcast_message(self, message: dict, channel: str = "default"):
        """广播消息
        
        Args:
            message: 消息内容
            channel: 广播频道
        """
```

### 核心组件

#### `backend/src/core/mcp_tools.py`
**功能**: MCP (Model Context Protocol) 工具接口实现 - ✅ 已完成（使用官方SDK）

```python
class MCPToolManager:
    """MCP工具管理器 - ✅ 已完成"""
    
    def __init__(self, server_name: str = "rag-agent-tools"):
        """初始化MCP工具管理器
        
        Args:
            server_name: MCP服务器名称
        """
    
    def register_tool(self, tool: MCPTool):
        """注册工具
        
        Args:
            tool: MCP工具对象
        """
    
    def register_file_tools(self, file_service):
        """注册文件操作工具
        
        Args:
            file_service: 文件服务实例
        """
    
    def register_search_tools(self, search_service):
        """注册搜索工具
        
        Args:
            search_service: 搜索服务实例
        """
    
    def register_rag_tools(self, rag_service):
        """注册RAG工具
        
        Args:
            rag_service: RAG服务实例
        """
    
    async def run_server(self):
        """运行MCP服务器"""

async def start_mcp_server(file_service, search_service, rag_service):
    """启动MCP服务器并注册所有工具 - ✅ 已完成
    
    Args:
        file_service: 文件服务实例
        search_service: 搜索服务实例
        rag_service: RAG服务实例
    """
```

#### `backend/src/core/document_processor.py`
**功能**: 文档解析和处理

```python
class DocumentProcessor:
    """文档处理器"""
    
    def __init__(self):
        """初始化文档处理器"""
    
    async def process_document(self, file_path: str) -> Document:
        """处理文档
        
        Args:
            file_path: 文件路径
            
        Returns:
            Document: 处理后的文档对象
        """
    
    async def extract_text(self, file_path: str) -> str:
        """提取文档文本
        
        Args:
            file_path: 文件路径
            
        Returns:
            str: 提取的文本内容
        """
    
    async def extract_metadata(self, file_path: str) -> Dict[str, Any]:
        """提取文档元数据
        
        Args:
            file_path: 文件路径
            
        Returns:
            Dict[str, Any]: 元数据字典
        """
    
    async def split_into_chunks(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """将文本分割成块
        
        Args:
            text: 输入文本
            chunk_size: 块大小
            overlap: 重叠大小
            
        Returns:
            List[str]: 文本块列表
        """

class PDFProcessor:
    """PDF文档处理器"""
    
    async def extract_text_with_layout(self, pdf_path: str) -> List[PageContent]:
        """提取PDF文本并保持布局
        
        Args:
            pdf_path: PDF文件路径
            
        Returns:
            List[PageContent]: 页面内容列表
        """
    
    async def extract_images(self, pdf_path: str, output_dir: str) -> List[str]:
        """提取PDF中的图片
        
        Args:
            pdf_path: PDF文件路径
            output_dir: 输出目录
            
        Returns:
            List[str]: 图片文件路径列表
        """

class DocxProcessor:
    """Word文档处理器"""
    
    async def extract_text_with_styles(self, docx_path: str) -> StyledDocument:
        """提取Word文档文本和样式
        
        Args:
            docx_path: Word文件路径
            
        Returns:
            StyledDocument: 带样式的文档对象
        """
    
    async def extract_tables(self, docx_path: str) -> List[Table]:
        """提取Word文档中的表格
        
        Args:
            docx_path: Word文件路径
            
        Returns:
            List[Table]: 表格列表
        """
```

#### `backend/src/core/vector_store.py`
**功能**: 向量存储管理

```python
class VectorStore:
    """向量存储基类"""
    
    async def add_vectors(self, vectors: List[List[float]], metadata: List[Dict]) -> List[str]:
        """添加向量
        
        Args:
            vectors: 向量列表
            metadata: 元数据列表
            
        Returns:
            List[str]: 向量ID列表
        """
    
    async def search_vectors(self, query_vector: List[float], top_k: int = 10) -> List[VectorSearchResult]:
        """搜索向量
        
        Args:
            query_vector: 查询向量
            top_k: 返回结果数量
            
        Returns:
            List[VectorSearchResult]: 搜索结果
        """
    
    async def delete_vectors(self, vector_ids: List[str]) -> bool:
        """删除向量
        
        Args:
            vector_ids: 向量ID列表
            
        Returns:
            bool: 删除是否成功
        """

class ChromaVectorStore(VectorStore):
    """Chroma向量存储实现"""
    
    def __init__(self, collection_name: str, persist_directory: str):
        """初始化Chroma向量存储
        
        Args:
            collection_name: 集合名称
            persist_directory: 持久化目录
        """
    
    async def create_collection(self, name: str, metadata: Dict = None) -> str:
        """创建集合
        
        Args:
            name: 集合名称
            metadata: 集合元数据
            
        Returns:
            str: 集合ID
        """
    
    async def get_collection_stats(self, collection_name: str) -> CollectionStats:
        """获取集合统计信息
        
        Args:
            collection_name: 集合名称
            
        Returns:
            CollectionStats: 统计信息
        """
```

#### `backend/src/core/file_monitor.py`
**功能**: 文件系统监控

```python
class FileMonitor:
    """文件监控器"""
    
    def __init__(self, callback_handler: Callable):
        """初始化文件监控器
        
        Args:
            callback_handler: 回调处理函数
        """
    
    async def start_monitoring(self, paths: List[str], recursive: bool = True):
        """开始监控文件变化
        
        Args:
            paths: 监控路径列表
            recursive: 是否递归监控
        """
    
    async def stop_monitoring(self):
        """停止监控"""
    
    async def add_watch_path(self, path: str):
        """添加监控路径
        
        Args:
            path: 监控路径
        """
    
    async def remove_watch_path(self, path: str):
        """移除监控路径
        
        Args:
            path: 监控路径
        """

class FileChangeHandler:
    """文件变化处理器"""
    
    async def on_file_created(self, file_path: str):
        """文件创建事件处理
        
        Args:
            file_path: 文件路径
        """
    
    async def on_file_modified(self, file_path: str):
        """文件修改事件处理
        
        Args:
            file_path: 文件路径
        """
    
    async def on_file_deleted(self, file_path: str):
        """文件删除事件处理
        
        Args:
            file_path: 文件路径
        """
    
    async def on_file_moved(self, old_path: str, new_path: str):
        """文件移动事件处理
        
        Args:
            old_path: 原路径
            new_path: 新路径
        """
```

#### `backend/src/core/retriever.py`
**功能**: 混合检索器

```python
class HybridRetriever:
    """混合检索器"""
    
    def __init__(self, vector_retriever: VectorRetriever, keyword_retriever: KeywordRetriever):
        """初始化混合检索器
        
        Args:
            vector_retriever: 向量检索器
            keyword_retriever: 关键词检索器
        """
    
    async def retrieve(self, query: str, top_k: int = 10, alpha: float = 0.5) -> List[RetrievalResult]:
        """混合检索
        
        Args:
            query: 查询字符串
            top_k: 返回结果数量
            alpha: 向量搜索权重
            
        Returns:
            List[RetrievalResult]: 检索结果
        """
    
    async def rerank_results(self, query: str, results: List[RetrievalResult]) -> List[RetrievalResult]:
        """重排序结果
        
        Args:
            query: 原始查询
            results: 检索结果
            
        Returns:
            List[RetrievalResult]: 重排序后的结果
        """

class VectorRetriever:
    """向量检索器"""
    
    async def retrieve(self, query_vector: List[float], top_k: int = 10) -> List[VectorResult]:
        """向量检索
        
        Args:
            query_vector: 查询向量
            top_k: 返回结果数量
            
        Returns:
            List[VectorResult]: 检索结果
        """

class KeywordRetriever:
    """关键词检索器"""
    
    async def retrieve(self, query: str, top_k: int = 10) -> List[KeywordResult]:
        """关键词检索
        
        Args:
            query: 查询字符串
            top_k: 返回结果数量
            
        Returns:
            List[KeywordResult]: 检索结果
        """
```

### 数据模型

#### `backend/src/models/file_models.py`
**功能**: 文件相关数据模型

```python
@dataclass
class FileInfo:
    """文件信息模型"""
    id: str
    name: str
    path: str
    size: int
    mime_type: str
    created_at: datetime
    modified_at: datetime
    metadata: Dict[str, Any]

@dataclass
class FileMetadata:
    """文件元数据模型"""
    file_path: str
    file_type: str
    encoding: str
    language: Optional[str]
    author: Optional[str]
    title: Optional[str]
    keywords: List[str]
    
@dataclass
class FileTree:
    """文件树模型"""
    root: FileTreeNode
    total_files: int
    total_size: int

@dataclass
class FileTreeNode:
    """文件树节点模型"""
    name: str
    path: str
    is_directory: bool
    size: Optional[int]
    children: List['FileTreeNode']
    metadata: Dict[str, Any]
```

#### `backend/src/models/chat_models.py`
**功能**: 聊天相关数据模型

```python
@dataclass
class ChatMessage:
    """聊天消息模型"""
    id: str
    session_id: str
    role: Literal["user", "assistant"]
    content: str
    timestamp: datetime
    sources: List[FileReference]
    metadata: Dict[str, Any]

@dataclass
class ChatSession:
    """聊天会话模型"""
    id: str
    created_at: datetime
    updated_at: datetime
    messages: List[ChatMessage]
    context: Dict[str, Any]

@dataclass
class FileReference:
    """文件引用模型"""
    file_path: str
    file_name: str
    content_snippet: str
    page_number: Optional[int]
    line_number: Optional[int]
    relevance_score: float
```

### 工具函数

#### `backend/src/utils/text_processing.py`
**功能**: 文本处理工具函数

```python
def clean_text(text: str) -> str:
    """清理文本
    
    Args:
        text: 输入文本
        
    Returns:
        str: 清理后的文本
    """

def extract_keywords(text: str, max_keywords: int = 10) -> List[str]:
    """提取关键词
    
    Args:
        text: 输入文本
        max_keywords: 最大关键词数量
        
    Returns:
        List[str]: 关键词列表
    """

def calculate_text_similarity(text1: str, text2: str) -> float:
    """计算文本相似度
    
    Args:
        text1: 文本1
        text2: 文本2
        
    Returns:
        float: 相似度分数
    """

def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
    """文本分块
    
    Args:
        text: 输入文本
        chunk_size: 块大小
        overlap: 重叠大小
        
    Returns:
        List[str]: 文本块列表
    """
```

#### `backend/src/utils/file_utils.py`
**功能**: 文件操作工具函数

```python
def get_file_type(file_path: str) -> str:
    """获取文件类型
    
    Args:
        file_path: 文件路径
        
    Returns:
        str: 文件类型
    """

def get_file_size(file_path: str) -> int:
    """获取文件大小
    
    Args:
        file_path: 文件路径
        
    Returns:
        int: 文件大小（字节）
    """

def is_text_file(file_path: str) -> bool:
    """判断是否为文本文件
    
    Args:
        file_path: 文件路径
        
    Returns:
        bool: 是否为文本文件
    """

def calculate_file_hash(file_path: str) -> str:
    """计算文件哈希
    
    Args:
        file_path: 文件路径
        
    Returns:
        str: 文件哈希值
    """

def find_duplicate_files(directory: str) -> Dict[str, List[str]]:
    """查找重复文件
    
    Args:
        directory: 目录路径
        
    Returns:
        Dict[str, List[str]]: 重复文件映射
    """
```

---

## 前端模块

### 页面组件

#### `frontend/src/pages/SearchPage.tsx`
**功能**: 文件搜索页面主组件

```typescript
interface SearchPageProps {}

const SearchPage: React.FC<SearchPageProps> = () => {
    /**
     * 搜索页面主组件
     * 
     * 功能:
     * - 搜索框输入和建议
     * - 搜索结果展示
     * - 高级过滤选项
     * - 结果排序和分页
     */
}

// 相关Hook函数
const useSearch = () => {
    /**
     * 搜索相关状态和操作Hook
     * 
     * Returns:
     * - searchQuery: 搜索查询状态
     * - searchResults: 搜索结果状态
     * - isLoading: 加载状态
     * - performSearch: 执行搜索函数
     * - clearResults: 清除结果函数
     */
}

const useSearchFilters = () => {
    /**
     * 搜索过滤器Hook
     * 
     * Returns:
     * - filters: 当前过滤器状态
     * - updateFilter: 更新过滤器函数
     * - resetFilters: 重置过滤器函数
     * - applyFilters: 应用过滤器函数
     */
}
```

#### `frontend/src/pages/ChatPage.tsx`
**功能**: 智能问答页面主组件

```typescript
interface ChatPageProps {}

const ChatPage: React.FC<ChatPageProps> = () => {
    /**
     * 聊天页面主组件
     * 
     * 功能:
     * - 消息历史展示
     * - 消息输入和发送
     * - 文件引用展示
     * - 流式响应处理
     */
}

// 相关Hook函数
const useChat = (sessionId: string) => {
    /**
     * 聊天相关状态和操作Hook
     * 
     * Args:
     * - sessionId: 会话ID
     * 
     * Returns:
     * - messages: 消息列表
     * - sendMessage: 发送消息函数
     * - isTyping: AI回复状态
     * - clearChat: 清除聊天函数
     */
}

const useWebSocket = (url: string) => {
    /**
     * WebSocket连接Hook
     * 
     * Args:
     * - url: WebSocket URL
     * 
     * Returns:
     * - socket: WebSocket实例
     * - isConnected: 连接状态
     * - sendMessage: 发送消息函数
     * - lastMessage: 最新消息
     */
}
```

#### `frontend/src/pages/FileManagerPage.tsx`
**功能**: 文件管理页面主组件

```typescript
interface FileManagerPageProps {}

const FileManagerPage: React.FC<FileManagerPageProps> = () => {
    /**
     * 文件管理页面主组件
     * 
     * 功能:
     * - 文件树展示
     * - 文件操作面板
     * - 批量操作功能
     * - 文件预览
     */
}

// 相关Hook函数
const useFileTree = () => {
    /**
     * 文件树相关Hook
     * 
     * Returns:
     * - fileTree: 文件树数据
     * - expandNode: 展开节点函数
     * - collapseNode: 折叠节点函数
     * - refreshTree: 刷新树函数
     */
}

const useFileOperations = () => {
    /**
     * 文件操作Hook
     * 
     * Returns:
     * - selectedFiles: 选中文件列表
     * - selectFile: 选择文件函数
     * - batchOperation: 批量操作函数
     * - moveFiles: 移动文件函数
     * - deleteFiles: 删除文件函数
     */
}
```

### 通用组件

#### `frontend/src/components/search/SearchBar.tsx`
**功能**: 智能搜索框组件

```typescript
interface SearchBarProps {
    onSearch: (query: string) => void;
    placeholder?: string;
    showSuggestions?: boolean;
    loading?: boolean;
}

const SearchBar: React.FC<SearchBarProps> = ({
    onSearch,
    placeholder = "搜索文件...",
    showSuggestions = true,
    loading = false
}) => {
    /**
     * 智能搜索框组件
     * 
     * 功能:
     * - 搜索输入
     * - 实时建议
     * - 搜索历史
     * - 快捷键支持
     */
}

// 内部函数
const handleInputChange = (value: string) => {
    /**
     * 处理输入变化
     * 
     * Args:
     * - value: 输入值
     */
}

const fetchSuggestions = async (query: string) => {
    /**
     * 获取搜索建议
     * 
     * Args:
     * - query: 查询字符串
     * 
     * Returns:
     * - Promise<string[]>: 建议列表
     */
}

const handleSearch = (query: string) => {
    /**
     * 处理搜索提交
     * 
     * Args:
     * - query: 搜索查询
     */
}
```

#### `frontend/src/components/chat/MessageList.tsx`
**功能**: 消息列表组件

```typescript
interface MessageListProps {
    messages: ChatMessage[];
    loading?: boolean;
    onRetry?: (messageId: string) => void;
}

const MessageList: React.FC<MessageListProps> = ({
    messages,
    loading = false,
    onRetry
}) => {
    /**
     * 消息列表组件
     * 
     * 功能:
     * - 消息渲染
     * - 自动滚动
     * - 消息操作
     * - 文件引用展示
     */
}

// 内部组件
const MessageItem: React.FC<{message: ChatMessage}> = ({message}) => {
    /**
     * 单条消息组件
     * 
     * 功能:
     * - 消息内容渲染
     * - 时间戳显示
     * - 来源文件展示
     * - 操作按钮
     */
}

const FileReferences: React.FC<{references: FileReference[]}> = ({references}) => {
    /**
     * 文件引用组件
     * 
     * 功能:
     * - 引用文件列表
     * - 文件预览
     * - 跳转到文件
     */
}
```

#### `frontend/src/components/file-manager/FileExplorer.tsx`
**功能**: 文件浏览器组件

```typescript
interface FileExplorerProps {
    fileTree: FileTreeNode;
    onFileSelect: (file: FileInfo) => void;
    onFolderExpand: (path: string) => void;
    selectedFiles: string[];
}

const FileExplorer: React.FC<FileExplorerProps> = ({
    fileTree,
    onFileSelect,
    onFolderExpand,
    selectedFiles
}) => {
    /**
     * 文件浏览器组件
     * 
     * 功能:
     * - 树形结构展示
     * - 文件选择
     * - 右键菜单
     * - 拖拽操作
     */
}

// 内部组件
const TreeNode: React.FC<{node: FileTreeNode, level: number}> = ({node, level}) => {
    /**
     * 树节点组件
     * 
     * 功能:
     * - 节点渲染
     * - 展开/折叠
     * - 选择状态
     * - 图标显示
     */
}

const ContextMenu: React.FC<{file: FileInfo, onClose: () => void}> = ({file, onClose}) => {
    /**
     * 右键菜单组件
     * 
     * 功能:
     * - 文件操作选项
     * - 菜单定位
     * - 权限控制
     */
}
```

### 状态管理

#### `frontend/src/store/searchStore.ts`
**功能**: 搜索状态管理

```typescript
interface SearchState {
    query: string;
    results: SearchResult[];
    filters: SearchFilters;
    loading: boolean;
    suggestions: string[];
    history: string[];
}

interface SearchActions {
    setQuery: (query: string) => void;
    setResults: (results: SearchResult[]) => void;
    updateFilters: (filters: Partial<SearchFilters>) => void;
    addToHistory: (query: string) => void;
    clearResults: () => void;
    performSearch: (query: string, filters?: SearchFilters) => Promise<void>;
}

export const useSearchStore = create<SearchState & SearchActions>((set, get) => ({
    // State
    query: '',
    results: [],
    filters: defaultFilters,
    loading: false,
    suggestions: [],
    history: [],
    
    // Actions
    setQuery: (query: string) => {
        /**
         * 设置搜索查询
         * 
         * Args:
         * - query: 查询字符串
         */
    },
    
    performSearch: async (query: string, filters?: SearchFilters) => {
        /**
         * 执行搜索
         * 
         * Args:
         * - query: 搜索查询
         * - filters: 搜索过滤器
         */
    }
}));
```

#### `frontend/src/store/chatStore.ts`
**功能**: 聊天状态管理

```typescript
interface ChatState {
    sessions: Map<string, ChatSession>;
    currentSessionId: string | null;
    messages: ChatMessage[];
    isTyping: boolean;
    error: string | null;
}

interface ChatActions {
    createSession: () => string;
    switchSession: (sessionId: string) => void;
    sendMessage: (content: string, sessionId?: string) => Promise<void>;
    clearSession: (sessionId: string) => void;
    addMessage: (message: ChatMessage) => void;
    updateMessage: (messageId: string, updates: Partial<ChatMessage>) => void;
}

export const useChatStore = create<ChatState & ChatActions>((set, get) => ({
    // State
    sessions: new Map(),
    currentSessionId: null,
    messages: [],
    isTyping: false,
    error: null,
    
    // Actions
    sendMessage: async (content: string, sessionId?: string) => {
        /**
         * 发送消息
         * 
         * Args:
         * - content: 消息内容
         * - sessionId: 会话ID（可选）
         */
    },
    
    createSession: () => {
        /**
         * 创建新会话
         * 
         * Returns:
         * - string: 新会话ID
         */
    }
}));
```

### API服务

#### `frontend/src/services/searchService.ts`
**功能**: 搜索API服务

```typescript
class SearchService {
    private baseURL: string;
    
    constructor(baseURL: string) {
        /**
         * 初始化搜索服务
         * 
         * Args:
         * - baseURL: API基础URL
         */
    }
    
    async semanticSearch(query: string, filters?: SearchFilters): Promise<SearchResult[]> {
        /**
         * 语义搜索
         * 
         * Args:
         * - query: 搜索查询
         * - filters: 搜索过滤器
         * 
         * Returns:
         * - Promise<SearchResult[]>: 搜索结果
         */
    }
    
    async keywordSearch(query: string, filters?: SearchFilters): Promise<SearchResult[]> {
        /**
         * 关键词搜索
         * 
         * Args:
         * - query: 搜索查询
         * - filters: 搜索过滤器
         * 
         * Returns:
         * - Promise<SearchResult[]>: 搜索结果
         */
    }
    
    async getSuggestions(partialQuery: string): Promise<string[]> {
        /**
         * 获取搜索建议
         * 
         * Args:
         * - partialQuery: 部分查询字符串
         * 
         * Returns:
         * - Promise<string[]>: 建议列表
         */
    }
}

export const searchService = new SearchService(API_BASE_URL);
```

#### `frontend/src/services/chatService.ts`
**功能**: 聊天API服务

```typescript
class ChatService {
    private baseURL: string;
    
    constructor(baseURL: string) {
        /**
         * 初始化聊天服务
         * 
         * Args:
         * - baseURL: API基础URL
         */
    }
    
    async sendMessage(message: string, sessionId: string): Promise<ChatMessage> {
        /**
         * 发送消息
         * 
         * Args:
         * - message: 消息内容
         * - sessionId: 会话ID
         * 
         * Returns:
         * - Promise<ChatMessage>: 响应消息
         */
    }
    
    async *streamMessage(message: string, sessionId: string): AsyncGenerator<string, void, unknown> {
        /**
         * 流式发送消息
         * 
         * Args:
         * - message: 消息内容
         * - sessionId: 会话ID
         * 
         * Yields:
         * - string: 响应片段
         */
    }
    
    async getChatHistory(sessionId: string): Promise<ChatMessage[]> {
        /**
         * 获取聊天历史
         * 
         * Args:
         * - sessionId: 会话ID
         * 
         * Returns:
         * - Promise<ChatMessage[]>: 消息历史
         */
    }
    
    async clearSession(sessionId: string): Promise<void> {
        /**
         * 清除会话
         * 
         * Args:
         * - sessionId: 会话ID
         */
    }
}

export const chatService = new ChatService(API_BASE_URL);
```

### 类型定义

#### `frontend/src/types/search.ts`
**功能**: 搜索相关类型定义

```typescript
export interface SearchResult {
    id: string;
    title: string;
    content: string;
    filePath: string;
    fileType: string;
    size: number;
    modifiedTime: string;
    relevanceScore: number;
    highlights: string[];
    metadata: Record<string, any>;
}

export interface SearchFilters {
    fileTypes: string[];
    dateRange: {
        start: Date | null;
        end: Date | null;
    };
    sizeRange: {
        min: number | null;
        max: number | null;
    };
    directories: string[];
    sortBy: 'relevance' | 'date' | 'size' | 'name';
    sortOrder: 'asc' | 'desc';
}

export interface SearchRequest {
    query: string;
    filters?: SearchFilters;
    page?: number;
    pageSize?: number;
}

export interface SearchResponse {
    results: SearchResult[];
    total: number;
    page: number;
    pageSize: number;
    took: number;
}
```

#### `frontend/src/types/chat.ts`
**功能**: 聊天相关类型定义

```typescript
export interface ChatMessage {
    id: string;
    sessionId: string;
    role: 'user' | 'assistant';
    content: string;
    timestamp: Date;
    sources?: FileReference[];
    metadata?: Record<string, any>;
}

export interface ChatSession {
    id: string;
    createdAt: Date;
    updatedAt: Date;
    title?: string;
    messageCount: number;
}

export interface FileReference {
    filePath: string;
    fileName: string;
    contentSnippet: string;
    pageNumber?: number;
    lineNumber?: number;
    relevanceScore: number;
}

export interface ChatRequest {
    message: string;
    sessionId: string;
    context?: Record<string, any>;
}

export interface ChatResponse {
    message: ChatMessage;
    sources: FileReference[];
    took: number;
}
```

---

**文档版本**: v1.0  
**创建时间**: 2025年9月13日  
**最后更新**: 2025年9月13日

此文档包含了RAG Agent项目中所有主要模块的函数定义、参数说明和功能描述，可作为开发过程中的重要参考。建议在实际开发时根据具体需求对函数签名和实现进行调整。
