# 🤖 RAG Agent - 智能文件管理与检索增强生成系统

一个基于LangGraph + LangChain的企业级RAG Agent系统，具备智能文件管理、语义搜索、多Agent协作等先进功能。

## 🌟 项目特色

### 🧠 核心功能
- **🤖 多Agent协作**: 基于LangGraph的智能工作流编排
- **🔍 智能搜索**: 语义搜索 + 关键词搜索 + 重排序
- **📁 文件管理**: 自动索引、分类、监控和整理
- **💬 智能问答**: 基于文档的上下文感知对话
- **🛠️ MCP集成**: 支持Model Context Protocol标准

### 🏗️ 技术架构
- **后端框架**: FastAPI + asyncio高性能异步架构
- **Agent引擎**: LangGraph + LangChain
- **大模型**: Qwen(通义千问) / Ollama本地部署
- **向量数据库**: Chroma / FAISS
- **文档处理**: 支持PDF、Word、文本等多种格式
- **工具协议**: MCP (Model Context Protocol)

## 🚀 快速开始

### 环境要求
- Python 3.11+
- uv 包管理器 (推荐)
- Ollama (可选，用于本地LLM)

### 安装步骤

1. **克隆项目**
```bash
git clone <your-repo-url>
cd rag_agent
```

2. **安装依赖**
```bash
cd backend
uv sync
```

3. **配置设置**
```bash
# 复制配置模板
cp config/settings.yaml.example config/settings.yaml

# 编辑配置文件
nano config/settings.yaml
```

4. **启动Ollama** (可选)
```bash
# 安装Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# 下载模型
ollama pull qwen:7b

# 启动服务
ollama serve
```

5. **运行API服务器**
```bash
# 开发模式
python run.py

# 或使用uv
uv run python run.py
```

6. **访问API文档**
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 📖 使用指南

### API端点概览

#### 💬 聊天功能
```bash
# 发送消息
POST /chat/message
{
  "message": "帮我找找关于机器学习的文档",
  "session_id": "optional"
}

# 流式响应
POST /chat/message/stream

# 智能问答
POST /chat/qa
{
  "question": "什么是神经网络？",
  "max_context_chunks": 10
}
```

#### 📁 文件管理
```bash
# 索引目录
POST /files/index
{
  "directory_path": "/path/to/documents",
  "recursive": true
}

# 搜索文件
POST /files/search
{
  "query": "人工智能",
  "filters": {"file_types": ["pdf", "docx"]}
}

# 文件操作
POST /files/operations
{
  "operation_type": "move",
  "source_path": "/old/path",
  "target_path": "/new/path"
}
```

#### 🔍 搜索功能
```bash
# 混合搜索
POST /search/basic
{
  "query": "深度学习算法",
  "search_type": "hybrid",
  "max_results": 10
}

# 语义搜索
POST /search/semantic
{
  "query": "机器学习模型训练",
  "similarity_threshold": 0.3
}

# 高级检索
POST /search/advanced
{
  "query": "神经网络优化",
  "strategy": "hybrid",
  "semantic_weight": 0.7,
  "rerank_enabled": true
}
```

#### ⚙️ 系统管理
```bash
# 系统状态
GET /admin/status

# 健康检查
GET /admin/health

# 系统指标
GET /admin/metrics
```

### Python SDK示例

```python
import httpx
import asyncio

class RAGAgentClient:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.client = httpx.AsyncClient()
    
    async def chat(self, message: str, session_id: str = None):
        """发送聊天消息"""
        response = await self.client.post(
            f"{self.base_url}/chat/message",
            json={"message": message, "session_id": session_id}
        )
        return response.json()
    
    async def search_files(self, query: str, filters: dict = None):
        """搜索文件"""
        response = await self.client.post(
            f"{self.base_url}/files/search",
            json={"query": query, "filters": filters or {}}
        )
        return response.json()
    
    async def ask_question(self, question: str):
        """智能问答"""
        response = await self.client.post(
            f"{self.base_url}/chat/qa",
            json={"question": question}
        )
        return response.json()

# 使用示例
async def main():
    client = RAGAgentClient()
    
    # 聊天对话
    response = await client.chat("帮我找找机器学习相关的文档")
    print(response["message"])
    
    # 文件搜索
    files = await client.search_files("人工智能", {"file_types": ["pdf"]})
    print(f"找到 {files['total_count']} 个文件")
    
    # 智能问答
    answer = await client.ask_question("什么是深度学习？")
    print(answer["answer"])

# 运行
asyncio.run(main())
```

## 🛠️ 高级配置

### 配置文件说明

`config/settings.yaml` 主要配置项：

```yaml
# 应用配置
app:
  name: "RAG Agent"
  version: "0.1.0"
  debug: false
  host: "0.0.0.0"
  port: 8000

# LLM配置
llm:
  provider: "ollama"  # ollama | qwen
  model_name: "qwen:7b"
  base_url: "http://localhost:11434"
  api_key: ""  # Qwen API密钥
  temperature: 0.7
  max_tokens: 2048

# 向量数据库配置
vector_db:
  type: "chroma"  # chroma | faiss
  host: "localhost"
  port: 8001
  collection_name: "rag_documents"
  embedding_model: "sentence-transformers/all-MiniLM-L6-v2"

# 文件监控配置
file_monitor:
  enabled: true
  recursive: true
  scan_interval: 300  # 5分钟

# 搜索配置
search:
  semantic_weight: 0.7
  keyword_weight: 0.3
  max_results: 50
  rerank_top_k: 20

# MCP配置
mcp:
  enabled: true
  server_name: "rag-agent-tools"
  tools:
    file_operations: true
    search_operations: true
    rag_operations: true
```

### 环境变量

```bash
# 可选的环境变量
export RAG_AGENT_CONFIG=/path/to/config.yaml
export RAG_AGENT_LOG_LEVEL=INFO
export RAG_AGENT_DATA_DIR=/data/rag_agent
export OLLAMA_HOST=http://localhost:11434
export QWEN_API_KEY=your_api_key_here
```

## 🔧 开发指南

### 项目结构
```
rag_agent/
├── backend/                 # 后端代码
│   ├── src/
│   │   ├── api/            # API接口层
│   │   ├── agents/         # Agent模块
│   │   ├── services/       # 服务层
│   │   ├── core/          # 核心组件
│   │   ├── models/        # 数据模型
│   │   └── utils/         # 工具函数
│   ├── config/            # 配置文件
│   ├── logs/              # 日志文件
│   ├── pyproject.toml     # 项目配置
│   └── run.py            # 启动脚本
├── frontend/              # 前端代码 (待开发)
├── docs/                  # 项目文档
└── README.md
```

### 添加新的Agent

1. **创建Agent类**
```python
# backend/src/agents/my_agent.py
from ..services.llm_service import LLMService

class MyAgent:
    def __init__(self, llm_service: LLMService):
        self.llm_service = llm_service
    
    async def process_task(self, task: str) -> str:
        # 实现您的Agent逻辑
        return await self.llm_service.chat_completion([
            {"role": "user", "content": task}
        ])
```

2. **注册到依赖容器**
```python
# backend/src/api/dependencies.py
from ..agents.my_agent import MyAgent

class ServiceContainer:
    async def initialize(self):
        # ...
        self._agents["my_agent"] = MyAgent(llm_service)
```

3. **创建API端点**
```python
# backend/src/api/endpoints/my_endpoints.py
from fastapi import APIRouter, Depends
from ..dependencies import get_services

router = APIRouter(prefix="/my", tags=["我的功能"])

@router.post("/process")
async def process_task(
    task: str,
    services = Depends(get_services)
):
    agent = services.get_agent("my_agent")
    result = await agent.process_task(task)
    return {"result": result}
```

### 添加新的工具

```python
# backend/src/core/mcp_tools.py
from mcp import types

def register_my_tool(self, my_service):
    """注册自定义工具"""
    
    async def my_tool_function(param1: str, param2: int):
        """我的工具功能"""
        result = await my_service.do_something(param1, param2)
        return {"result": result}
    
    tool = MCPTool(
        name="my_tool",
        description="我的工具描述",
        input_schema={
            "type": "object",
            "properties": {
                "param1": {"type": "string"},
                "param2": {"type": "integer"}
            },
            "required": ["param1", "param2"]
        },
        func=my_tool_function
    )
    
    self.register_tool(tool)
```

## 📊 性能优化

### 推荐配置

**小规模部署** (< 10GB文档):
- CPU: 4核心
- 内存: 8GB
- 存储: SSD 100GB

**中等规模部署** (10GB - 100GB文档):
- CPU: 8核心
- 内存: 16GB
- 存储: SSD 500GB
- GPU: 可选 (加速LLM推理)

**大规模部署** (> 100GB文档):
- CPU: 16核心+
- 内存: 32GB+
- 存储: SSD 1TB+
- GPU: 推荐 (NVIDIA RTX 3080+)

### 性能调优

1. **向量搜索优化**
```yaml
vector_db:
  type: "faiss"  # FAISS比Chroma更快
  index_type: "IVF"  # 适合大规模数据
  nprobe: 10  # 搜索精度vs速度平衡
```

2. **并发设置**
```yaml
app:
  workers: 4  # 根据CPU核心数调整
  max_connections: 1000
```

3. **缓存配置**
```python
# 启用Redis缓存 (可选)
REDIS_URL = "redis://localhost:6379"
CACHE_TTL = 3600  # 1小时
```

## 🔒 安全考虑

### API安全
- 实现API密钥验证
- 限制文件访问路径
- 输入验证和清理
- CORS配置

### 数据安全
- 敏感信息不记录日志
- 文件权限控制
- 数据加密存储

## 🐛 故障排除

### 常见问题

**Q: 启动时出现模块导入错误**
```bash
# 检查依赖安装
uv sync --reinstall

# 验证Python版本
python --version  # 需要3.11+
```

**Q: Ollama连接失败**
```bash
# 检查Ollama状态
ollama list
ollama ps

# 重启Ollama
ollama serve
```

**Q: 文件索引失败**
```bash
# 检查文件权限
ls -la /path/to/documents

# 查看详细日志
tail -f backend/logs/rag_agent.log
```

**Q: 搜索结果为空**
```bash
# 检查向量数据库状态
curl http://localhost:8001/api/v1/heartbeat

# 重建索引
POST /files/index {"directory_path": "/your/docs"}
```

## 🤝 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

### 开发规范
- 使用类型注解
- 添加文档字符串
- 编写单元测试
- 遵循PEP 8代码风格

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🙏 致谢

- [LangChain](https://python.langchain.com/) - LLM应用开发框架
- [FastAPI](https://fastapi.tiangolo.com/) - 现代Web框架
- [Chroma](https://www.trychroma.com/) - 向量数据库
- [Ollama](https://ollama.ai/) - 本地LLM部署
- [MCP](https://github.com/modelcontextprotocol) - 模型上下文协议

## 📞 支持

- 📖 [项目文档](docs/)
- 🐛 [问题反馈](https://github.com/your-repo/issues)
- 💬 [讨论区](https://github.com/your-repo/discussions)
- 📧 Email: your-email@example.com

---

**⭐ 如果这个项目对您有帮助，请给我们一个星标！**

