# MCP (Model Context Protocol) 集成说明

## 概述

本项目集成了MCP (Model Context Protocol) 支持，为大语言模型提供标准化的工具接口。MCP是一个开放的应用层协议，旨在标准化大模型与外部工具的交互。

## 当前实现状态

### ✅ 已完成
- **官方MCP SDK集成**: 使用正式的`mcp`和`mcp-server`包
- 工具注册和管理系统
- 配置管理支持
- 基础的工具接口定义
- 标准化的MCP协议支持

### 🔧 实现的工具类型
1. **文件操作工具**
   - `search_files`: 搜索文件系统中的文件
   - `read_file`: 读取文件内容
   - `get_file_info`: 获取文件详细信息
   - `list_directory`: 列出目录内容
   - `move_file`: 移动或重命名文件

2. **搜索工具**
   - `semantic_search`: 语义搜索
   - `hybrid_search`: 混合搜索（语义+关键词）

3. **RAG工具**
   - `answer_question`: 基于文档内容回答问题
   - `summarize_documents`: 生成文档摘要

## 架构设计

```
┌─────────────────────────────────────────┐
│           大语言模型 (LLM)               │
└─────────────────┬───────────────────────┘
                  │ MCP Protocol
┌─────────────────▼───────────────────────┐
│         MCP Tool Manager                │
│  ┌─────────────────────────────────────┐ │
│  │       Tool Registry               │ │
│  │  - File Tools                     │ │
│  │  - Search Tools                   │ │
│  │  - RAG Tools                      │ │
│  └─────────────────────────────────────┘ │
└─────────────────┬───────────────────────┘
                  │
┌─────────────────▼───────────────────────┐
│        RAG Agent Services               │
│  ┌─────────────┬─────────────┬─────────┐ │
│  │File Service │Search Service│RAG Service│ │
│  └─────────────┴─────────────┴─────────┘ │
└─────────────────────────────────────────┘
```

## 配置

在 `config/settings.yaml` 中配置MCP：

```yaml
mcp:
  enabled: true
  server_name: "rag-agent-tools"
  tools:
    file_operations: true
    search_operations: true
    rag_operations: true
  stdio_mode: true
```

## 使用方式

### 1. 启动MCP服务器

```bash
python scripts/start_mcp_server.py
```

### 2. 在代码中使用

```python
from core.mcp_tools import mcp_manager, start_mcp_server

# 注册工具
mcp_manager.register_file_tools(file_service)
mcp_manager.register_search_tools(search_service)
mcp_manager.register_rag_tools(rag_service)

# 启动服务器
await start_mcp_server(file_service, search_service, rag_service)
```

### 3. 工具调用示例

模型可以通过MCP协议调用工具：

```json
{
  "tool": "search_files",
  "parameters": {
    "query": "机器学习相关的PDF文件",
    "file_types": ["pdf"],
    "max_results": 10
  }
}
```

## 工具接口规范

### 文件搜索工具

```json
{
  "name": "search_files",
  "description": "搜索文件系统中的文件",
  "inputSchema": {
    "type": "object",
    "properties": {
      "query": {
        "type": "string",
        "description": "搜索查询字符串"
      },
      "file_types": {
        "type": "array",
        "items": {"type": "string"},
        "description": "文件类型过滤器（可选）"
      },
      "max_results": {
        "type": "integer",
        "description": "最大结果数量",
        "default": 10
      }
    },
    "required": ["query"]
  }
}
```

### 问答工具

```json
{
  "name": "answer_question",
  "description": "基于文档内容回答问题",
  "inputSchema": {
    "type": "object",
    "properties": {
      "question": {
        "type": "string",
        "description": "用户问题"
      },
      "context_files": {
        "type": "array",
        "items": {"type": "string"},
        "description": "指定上下文文件（可选）"
      },
      "max_context_length": {
        "type": "integer",
        "description": "最大上下文长度",
        "default": 4000
      }
    },
    "required": ["question"]
  }
}
```

## 技术特点

### 1. 标准化接口
- 遵循MCP协议规范
- 统一的工具注册和调用机制
- 标准化的输入输出格式

### 2. 可扩展性
- 模块化的工具设计
- 简单的工具注册流程
- 支持动态添加新工具

### 3. 类型安全
- 使用Pydantic进行数据验证
- 完整的类型注解
- 运行时参数检查

### 4. 错误处理
- 完善的异常捕获
- 详细的错误信息
- 优雅的降级处理

## 未来规划

### 📋 待办事项
- [ ] 迁移到官方MCP Python SDK（当可用时）
- [ ] 实现WebSocket通信支持
- [ ] 添加工具权限管理
- [ ] 实现工具执行监控和日志
- [ ] 支持工具链组合执行

### 🔮 计划增强
- 工具执行缓存
- 批量工具调用
- 异步工具执行
- 工具性能优化

## 注意事项

1. **官方SDK**：项目现在使用官方的`mcp`和`mcp-server`包，确保与MCP协议标准完全兼容。
2. **性能**：工具调用是异步的，支持并发执行。
3. **安全性**：建议在生产环境中添加工具权限验证。
4. **调试**：启用debug模式可以查看详细的MCP通信日志。

## 参考资料

- [MCP官方文档](https://modelcontextprotocol.io/)
- [Anthropic MCP介绍](https://www.anthropic.com/news/model-context-protocol)
- [项目技术设计文档](./PROJECT_DESIGN.md)
