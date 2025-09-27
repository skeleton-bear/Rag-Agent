# RAG Agent 文件管理系统 - 项目设计文档

## 项目概述

本项目旨在开发一个基于AI的智能文件管理系统，能够使用自然语言查找文件位置，并基于本地文件内容回答用户问题。该项目展现了现代RAG (Retrieval-Augmented Generation) 技术和Agent系统开发的核心能力。

### 核心功能
- **智能文件搜索**: 使用自然语言查找文件，支持语义搜索和内容搜索
- **文档问答**: 基于本地文档内容回答用户问题，提供准确的引用来源
- **自动化文件操作**: 智能分类、批量重命名、重复文件检测等
- **实时文件监控**: 自动监控文件变更并更新索引

## 技术架构

### 技术栈选择 (全部免费)

#### 后端技术栈
```python
# 核心框架
FastAPI: 高性能异步Web框架
LangChain: RAG和Agent开发框架
LangGraph: Agent状态管理和工作流

# 大语言模型
Qwen (通义千问): 阿里云模型，有免费额度
Ollama: 本地部署Qwen，完全免费

# 数据存储
SQLite: 轻量级关系数据库，存储元数据
Chroma: 免费向量数据库，支持本地部署
FAISS: Facebook开源向量检索引擎

# 文件监控
Watchdog: Python文件系统事件监控
APScheduler: 定时任务调度器

# 文档处理
LangChain Document Loaders: 多格式文档解析
PyPDF2/pdfplumber: PDF处理
python-docx: Word文档处理
```

#### 前端技术栈
```javascript
// 核心框架
React 18: 现代化前端框架
TypeScript: 类型安全开发
Vite: 快速构建工具

// UI组件库
Ant Design: 企业级UI组件库

// 状态管理
Zustand: 轻量级状态管理
React Query: 服务端状态管理

// 实时通信
Socket.IO Client: WebSocket通信

// 其他工具
React Router v6: 前端路由
Axios: HTTP客户端
Recharts: 数据可视化
```

## 系统架构设计

### 整体架构图
```
┌─────────────────────────────────────────────────────────────────┐
│                    React 前端应用                               │
│  ┌─────────────────┬─────────────────┬─────────────────────────┐ │
│  │   搜索页面      │   智能问答页面   │   文件管理页面           │ │
│  │   (FileSearch)  │   (ChatBot)     │   (FileManager)         │ │
│  └─────────────────┴─────────────────┴─────────────────────────┘ │
│  ┌─────────────────┬─────────────────┬─────────────────────────┐ │
│  │  Zustand Store  │  React Query    │  Socket.IO Client       │ │
│  │  全局状态管理    │  API数据缓存    │  实时通信               │ │
│  └─────────────────┴─────────────────┴─────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                                │ HTTP/WebSocket
┌─────────────────────────────────────────────────────────────────┐
│                      FastAPI 后端服务                          │
│  ┌─────────────────┬─────────────────┬─────────────────────────┐ │
│  │   REST API      │   WebSocket     │   静态文件服务           │ │
│  │   /api/v1/*     │   /ws/*         │   /static/*             │ │
│  └─────────────────┴─────────────────┴─────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                                │
┌─────────────────────────────────────────────────────────────────┐
│                    LangGraph Agent 核心                        │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │  文件搜索Agent → 语义理解 → 检索策略 → 结果排序              │ │
│  │       ↓                                                     │ │
│  │  文档问答Agent → 上下文检索 → Qwen推理 → 答案生成            │ │
│  │       ↓                                                     │ │
│  │  文件管理Agent → 操作解析 → 权限检查 → 批量执行              │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                                │
┌─────────────────────────────────────────────────────────────────┐
│                        服务层                                   │
│  ┌─────────────────┬─────────────────┬─────────────────────────┐ │
│  │  文件索引服务    │   RAG检索服务   │   Qwen集成服务          │ │
│  │  ├─ 实时监控     │   ├─ 向量检索   │   ├─ Ollama本地部署     │ │
│  │  ├─ 增量索引     │   ├─ 混合搜索   │   ├─ API调用管理        │ │
│  │  └─ 元数据提取   │   └─ 重排序     │   └─ 上下文管理          │ │
│  └─────────────────┴─────────────────┴─────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                                │
┌─────────────────────────────────────────────────────────────────┐
│                        存储层                                   │
│  ┌─────────────────┬─────────────────┬─────────────────────────┐ │
│  │   SQLite        │   Chroma        │   本地文件系统           │ │
│  │   ├─ 文件元数据 │   ├─ 向量索引   │   ├─ 文档存储           │ │
│  │   ├─ 用户配置   │   ├─ 嵌入向量   │   ├─ 索引缓存           │ │
│  │   └─ 操作日志   │   └─ 相似度检索 │   └─ 临时文件           │ │
│  └─────────────────┴─────────────────┴─────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

## 核心模块设计

### 1. LangGraph Agent设计

#### 文件搜索Agent
```python
# 复杂的Agent工作流设计
from langgraph.graph import StateGraph

def create_file_agent_graph():
    graph = StateGraph()
    
    # 状态节点设计
    graph.add_node("understand_query", understand_user_intent)
    graph.add_node("search_files", semantic_file_search)
    graph.add_node("analyze_content", content_analysis)
    graph.add_node("generate_response", response_generation)
    
    # 条件路由
    graph.add_conditional_edges(
        "understand_query",
        determine_action_type,
        {
            "search": "search_files",
            "question": "analyze_content",
            "manage": "file_operations"
        }
    )
```

#### 混合检索系统
```python
# 多策略检索融合
class HybridRetriever:
    def __init__(self):
        self.vector_retriever = ChromaRetriever()
        self.keyword_retriever = BM25Retriever()
        self.semantic_reranker = CrossEncoder()
    
    def retrieve(self, query, top_k=10):
        # 向量检索
        vector_results = self.vector_retriever.search(query, k=20)
        # 关键词检索  
        keyword_results = self.keyword_retriever.search(query, k=20)
        # 结果融合和重排序
        combined = self.merge_results(vector_results, keyword_results)
        return self.semantic_reranker.rerank(query, combined, top_k)
```

### 2. 文件监控系统

#### 实时监控策略 (推荐)
```python
# 使用 watchdog 库实现实时文件监控
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class FileChangeHandler(FileSystemEventHandler):
    def on_modified(self, event):
        # 实时更新文件索引
        self.update_file_index(event.src_path)
    
    def on_created(self, event):
        # 新文件自动索引
        self.index_new_file(event.src_path)

# 混合监控策略
监控策略:
- 桌面、文档、下载: 实时监控
- 深层目录: 定时扫描（30分钟）
- 大文件（>100MB): 延迟索引
- 临时文件: 忽略
```

### 3. 智能文档处理
```python
# 多格式文档统一处理
class DocumentProcessor:
    def __init__(self):
        self.parsers = {
            '.pdf': PyPDFParser(),
            '.docx': DocxParser(),
            '.txt': TextParser(),
            '.md': MarkdownParser(),
            '.py': CodeParser(),
            '.json': JsonParser()
        }
    
    def process_with_metadata(self, file_path):
        # 智能提取文档结构和语义
        content = self.extract_content(file_path)
        metadata = self.extract_metadata(file_path)
        chunks = self.intelligent_chunking(content)
        return self.create_document_nodes(chunks, metadata)
```

## 项目结构

```
rag_agent/
├── backend/                    # 后端服务
│   ├── src/
│   │   ├── agents/             # LangGraph Agent核心
│   │   │   ├── file_search_agent.py
│   │   │   ├── qa_agent.py
│   │   │   ├── file_manager_agent.py
│   │   │   └── agent_graph.py
│   │   │
│   │   ├── services/           # 核心服务层
│   │   │   ├── file_service.py     # 文件索引和监控
│   │   │   ├── rag_service.py      # RAG检索服务
│   │   │   ├── llm_service.py      # Qwen集成服务
│   │   │   └── search_service.py   # 混合搜索服务
│   │   │
│   │   ├── api/                # FastAPI接口
│   │   │   ├── endpoints/
│   │   │   │   ├── search.py
│   │   │   │   ├── chat.py
│   │   │   │   ├── files.py
│   │   │   │   └── websocket.py
│   │   │   ├── middleware/
│   │   │   │   ├── cors.py
│   │   │   │   └── auth.py
│   │   │   └── main.py
│   │   │
│   │   ├── models/             # 数据模型
│   │   │   ├── file_models.py
│   │   │   ├── chat_models.py
│   │   │   └── config_models.py
│   │   │
│   │   ├── core/               # 核心组件
│   │   │   ├── document_processor.py
│   │   │   ├── vector_store.py
│   │   │   ├── file_monitor.py
│   │   │   └── retriever.py
│   │   │
│   │   └── utils/              # 工具函数
│   │       ├── text_processing.py
│   │       ├── file_utils.py
│   │       └── config.py
│   │
│   ├── requirements.txt
│   └── pyproject.toml
│
├── frontend/                   # React前端应用
│   ├── public/
│   │   ├── index.html
│   │   └── manifest.json
│   │
│   ├── src/
│   │   ├── components/         # 可复用组件
│   │   │   ├── common/
│   │   │   │   ├── Layout.tsx
│   │   │   │   ├── Header.tsx
│   │   │   │   ├── Sidebar.tsx
│   │   │   │   └── Loading.tsx
│   │   │   │
│   │   │   ├── search/
│   │   │   │   ├── SearchBar.tsx
│   │   │   │   ├── FileList.tsx
│   │   │   │   ├── FilterPanel.tsx
│   │   │   │   └── ResultCard.tsx
│   │   │   │
│   │   │   ├── chat/
│   │   │   │   ├── ChatInterface.tsx
│   │   │   │   ├── MessageList.tsx
│   │   │   │   ├── MessageInput.tsx
│   │   │   │   └── FileReference.tsx
│   │   │   │
│   │   │   └── file-manager/
│   │   │       ├── FileExplorer.tsx
│   │   │       ├── FilePreview.tsx
│   │   │       └── BatchOperations.tsx
│   │   │
│   │   ├── pages/              # 页面组件
│   │   │   ├── SearchPage.tsx
│   │   │   ├── ChatPage.tsx
│   │   │   ├── FileManagerPage.tsx
│   │   │   └── DashboardPage.tsx
│   │   │
│   │   ├── hooks/              # 自定义Hooks
│   │   │   ├── useSearch.ts
│   │   │   ├── useChat.ts
│   │   │   ├── useFileMonitor.ts
│   │   │   └── useWebSocket.ts
│   │   │
│   │   ├── store/              # 状态管理
│   │   │   ├── searchStore.ts
│   │   │   ├── chatStore.ts
│   │   │   ├── fileStore.ts
│   │   │   └── index.ts
│   │   │
│   │   ├── services/           # API服务
│   │   │   ├── api.ts
│   │   │   ├── searchService.ts
│   │   │   ├── chatService.ts
│   │   │   └── fileService.ts
│   │   │
│   │   ├── types/              # TypeScript类型定义
│   │   │   ├── search.ts
│   │   │   ├── chat.ts
│   │   │   ├── file.ts
│   │   │   └── common.ts
│   │   │
│   │   ├── utils/              # 工具函数
│   │   ├── styles/             # 样式文件
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   └── vite-env.d.ts
│   │
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   └── tailwind.config.js
│
├── shared/                     # 共享类型和工具
│   ├── types/
│   └── utils/
│
├── data/                       # 数据存储
│   ├── vector_db/              # Chroma向量数据库
│   ├── sqlite/                 # SQLite数据库
│   └── cache/                  # 缓存文件
│
├── config/                     # 配置文件
├── tests/                      # 测试代码
├── scripts/                    # 脚本工具
├── docker-compose.yml
└── README.md
```

## API接口设计

### RESTful API规范

#### 搜索相关API
```typescript
POST /api/v1/search/semantic          // 语义搜索
POST /api/v1/search/keyword           // 关键词搜索
POST /api/v1/search/hybrid            // 混合搜索
GET  /api/v1/search/suggestions       // 搜索建议
```

#### 聊天相关API
```typescript
POST /api/v1/chat/message             // 发送消息
GET  /api/v1/chat/history            // 获取聊天历史
POST /api/v1/chat/upload             // 上传临时文档
DELETE /api/v1/chat/session          // 清除会话
```

#### 文件管理API
```typescript
GET  /api/v1/files/tree              // 获取文件树
GET  /api/v1/files/{id}/content      // 获取文件内容
POST /api/v1/files/batch-operation   // 批量文件操作
GET  /api/v1/files/recent            // 最近访问的文件
```

#### 系统监控API
```typescript
GET  /api/v1/system/status           // 系统状态
GET  /api/v1/system/metrics          // 性能指标
POST /api/v1/system/reindex          // 重建索引
```

#### WebSocket连接
```typescript
WS   /ws/chat                        // 聊天WebSocket
WS   /ws/file-monitor               // 文件变更监控
WS   /ws/system                     // 系统状态推送
```

### 数据模型

#### 搜索结果模型
```typescript
interface SearchResult {
  id: string;
  title: string;
  content: string;
  file_path: string;
  file_type: string;
  size: number;
  modified_time: string;
  relevance_score: number;
  highlights: string[];
  metadata: Record<string, any>;
}
```

#### 聊天消息模型
```typescript
interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  sources?: FileReference[];
  metadata?: Record<string, any>;
}
```

#### 文件引用模型
```typescript
interface FileReference {
  file_path: string;
  file_name: string;
  content_snippet: string;
  page_number?: number;
  line_number?: number;
}
```

## 主要功能特性

### 1. 智能文件搜索
- **语义搜索**: "找到所有关于机器学习的PDF文件"
- **内容搜索**: "查找包含'销售报告'的Excel文件"  
- **时间范围**: "找到上周修改的所有文档"
- **文件类型**: "显示所有的Python代码文件"
- **相似度搜索**: "找到与这个文件相似的文档"

### 2. 文档内容理解与问答
- **跨文档问答**: "根据这些财务报表，公司Q3的盈利情况如何？"
- **文档摘要**: "总结这个项目文件夹中的所有技术文档"
- **比较分析**: "比较这两个版本的产品需求文档有什么区别"
- **引用追踪**: 提供答案来源的具体文件和位置

### 3. 自动化文件操作
- **智能分类**: "将桌面的文件按类型自动整理到对应文件夹"
- **批量重命名**: "将所有会议记录文件重命名为统一格式"
- **重复文件检测**: "找到并处理重复的文档"
- **文件清理**: "删除30天内未访问的临时文件"

### 4. 前端页面设计

#### 搜索页面 (SearchPage)
- 智能搜索框：支持自然语言查询
- 实时搜索建议：输入时显示相关建议
- 高级过滤：文件类型、时间范围、大小等
- 搜索结果：卡片式展示，支持预览
- 语义相似度：显示匹配相关性评分

#### 智能问答页面 (ChatPage)
- 对话界面：类似ChatGPT的交互体验
- 文件引用：显示答案来源的具体文件
- 实时流式输出：逐字显示AI回答
- 上下文管理：维护多轮对话历史
- 文件上传：临时添加文档到对话上下文

#### 文件管理页面 (FileManagerPage)
- 文件树形结构：可展开的目录树
- 批量操作：选择多个文件进行操作
- 文件预览：支持多种格式的在线预览
- 操作历史：显示最近的文件操作记录
- 系统监控：实时显示索引状态和性能指标

## 开发计划

### 第一阶段: MVP核心功能 (2-3周)
```
Week 1-2:
✓ 项目架构搭建 (LangGraph + FastAPI + React)
✓ 基础文件索引和搜索功能
✓ 简单的自然语言文件查找
✓ 基础RAG问答能力

Week 3:
✓ React前端界面开发
✓ 基础API接口设计
✓ 核心功能集成测试
```

### 第二阶段: 高级功能 (3-4周)
```
Week 4-5:
✓ 智能文件操作 (分类、重命名、清理)
✓ 多文档问答和跨文档推理
✓ 实时文件监控和自动索引

Week 6-7:
✓ 向量数据库优化
✓ 搜索结果排序和相关性优化
✓ WebSocket实时通信
```

### 第三阶段: 性能优化和部署 (2-3周)
```
Week 8-9:
✓ 性能监控和日志系统
✓ API文档和测试覆盖
✓ Docker容器化部署

Week 10:
✓ 负载测试和性能优化
✓ 前端构建优化
✓ 生产环境部署指南
```

## 技术亮点与创新点

### 1. 技术深度体现
- **LangGraph状态管理**: 复杂Agent工作流设计
- **混合检索系统**: 向量+关键词+重排序
- **实时文件监控**: 增量索引和性能优化
- **智能文档解析**: 多格式统一处理

### 2. 工程能力展示
- **现代化全栈开发**: React + TypeScript + FastAPI
- **微服务架构**: 模块化设计和职责分离
- **API设计**: RESTful + WebSocket双重通信
- **容器化部署**: Docker + docker-compose

### 3. AI技术应用
- **RAG技术**: 检索增强生成的完整实现
- **Agent系统**: 多Agent协作和任务分解
- **自然语言处理**: 意图理解和语义搜索
- **知识图谱**: 文件关系的智能分析

## 部署说明

### 开发环境
```bash
# 后端开发服务器
cd backend && uvicorn src.api.main:app --reload --port 8000

# 前端开发服务器  
cd frontend && npm run dev  # 默认端口3000

# 前端自动代理到后端API
vite.config.ts 中配置 proxy: { '/api': 'http://localhost:8000' }
```

### 生产环境
```bash
# 前端构建
cd frontend && npm run build

# 后端服务静态文件
FastAPI 配置 StaticFiles 服务前端构建产物

# Docker部署
docker-compose up -d
```

## 项目价值

### 简历亮点
1. **技术深度**: LangGraph状态管理 + RAG架构 + 企业级部署
2. **业务价值**: 提升企业文档管理效率，支持知识发现
3. **工程能力**: 完整的前后端设计、测试、部署流程
4. **创新性**: AI驱动的自然语言文件管理界面

### 关键技术标签
- LangGraph Agent开发
- RAG (检索增强生成)
- 向量数据库 (Chroma)
- React + TypeScript 全栈开发
- FastAPI微服务架构
- Docker容器化部署
- WebSocket实时通信

---

**文档版本**: v1.0  
**创建时间**: 2025年9月13日  
**最后更新**: 2025年9月13日
