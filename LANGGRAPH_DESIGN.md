# LangGraph 架构设计文档

## 概述

本项目使用LangGraph作为Agent编排框架，实现智能文件管理和问答系统。LangGraph提供了强大的状态管理、条件路由和工作流控制能力。

## 核心工作流设计

### 1. 主工作流图 (Main Agent Graph)

```python
def create_main_agent_graph() -> StateGraph:
    """创建主Agent工作流图"""
    
    # 定义状态图
    graph = StateGraph(AgentState)
    
    # 添加节点
    graph.add_node("understand_intent", understand_user_intent)
    graph.add_node("route_to_specialist", route_to_specialist_agent)
    graph.add_node("file_search", execute_file_search)
    graph.add_node("document_qa", execute_document_qa)
    graph.add_node("file_management", execute_file_management)
    graph.add_node("synthesize_response", synthesize_final_response)
    graph.add_node("error_handler", handle_errors)
    
    # 设置入口点
    graph.set_entry_point("understand_intent")
    
    # 添加条件边
    graph.add_conditional_edges(
        "understand_intent",
        determine_next_action,
        {
            "search": "file_search",
            "question": "document_qa", 
            "file_operation": "file_management",
            "error": "error_handler"
        }
    )
    
    # 添加普通边
    graph.add_edge("file_search", "synthesize_response")
    graph.add_edge("document_qa", "synthesize_response")
    graph.add_edge("file_management", "synthesize_response")
    graph.add_edge("error_handler", "synthesize_response")
    
    # 设置结束条件
    graph.add_conditional_edges(
        "synthesize_response",
        should_continue,
        {
            "continue": "understand_intent",  # 支持多轮对话
            "end": END
        }
    )
    
    return graph.compile()
```

### 2. 子工作流设计

#### A. 文件搜索Agent工作流

```python
def create_file_search_graph() -> StateGraph:
    """文件搜索专门工作流"""
    
    graph = StateGraph(FileSearchState)
    
    # 搜索意图理解
    graph.add_node("parse_search_query", parse_search_query)
    graph.add_node("extract_filters", extract_search_filters)
    
    # 多种搜索策略
    graph.add_node("semantic_search", perform_semantic_search)
    graph.add_node("keyword_search", perform_keyword_search)
    graph.add_node("file_type_search", perform_file_type_search)
    
    # 结果处理
    graph.add_node("merge_results", merge_search_results)
    graph.add_node("rank_results", rank_search_results)
    graph.add_node("filter_duplicates", filter_duplicate_results)
    
    # 路由逻辑
    graph.set_entry_point("parse_search_query")
    
    graph.add_conditional_edges(
        "parse_search_query",
        determine_search_strategy,
        {
            "semantic_only": "semantic_search",
            "keyword_only": "keyword_search",
            "hybrid": "semantic_search",  # 并行执行
            "file_type": "file_type_search"
        }
    )
    
    # 并行搜索后合并
    graph.add_edge("semantic_search", "merge_results")
    graph.add_edge("keyword_search", "merge_results")
    graph.add_edge("file_type_search", "merge_results")
    
    # 结果处理流水线
    graph.add_edge("merge_results", "rank_results")
    graph.add_edge("rank_results", "filter_duplicates")
    
    return graph.compile()
```

#### B. 文档问答Agent工作流

```python
def create_qa_graph() -> StateGraph:
    """文档问答专门工作流"""
    
    graph = StateGraph(QAState)
    
    # 问题理解和分析
    graph.add_node("analyze_question", analyze_user_question)
    graph.add_node("identify_question_type", identify_question_type)
    graph.add_node("extract_entities", extract_question_entities)
    
    # 上下文检索
    graph.add_node("retrieve_context", retrieve_relevant_context)
    graph.add_node("rerank_context", rerank_context_relevance)
    graph.add_node("filter_context", filter_context_by_relevance)
    
    # 答案生成
    graph.add_node("generate_answer", generate_contextual_answer)
    graph.add_node("extract_sources", extract_answer_sources)
    graph.add_node("validate_answer", validate_answer_quality)
    
    # 设置工作流
    graph.set_entry_point("analyze_question")
    
    # 问题分析流水线
    graph.add_edge("analyze_question", "identify_question_type")
    graph.add_edge("identify_question_type", "extract_entities")
    
    # 上下文检索流水线
    graph.add_edge("extract_entities", "retrieve_context")
    graph.add_edge("retrieve_context", "rerank_context")
    graph.add_edge("rerank_context", "filter_context")
    
    # 答案生成流水线
    graph.add_edge("filter_context", "generate_answer")
    graph.add_edge("generate_answer", "extract_sources")
    
    # 答案验证
    graph.add_conditional_edges(
        "extract_sources",
        should_validate_answer,
        {
            "validate": "validate_answer",
            "skip": END
        }
    )
    
    graph.add_conditional_edges(
        "validate_answer",
        check_answer_quality,
        {
            "regenerate": "generate_answer",  # 重新生成
            "accept": END
        }
    )
    
    return graph.compile()
```

#### C. 文件管理Agent工作流

```python
def create_file_management_graph() -> StateGraph:
    """文件管理专门工作流"""
    
    graph = StateGraph(FileManagementState)
    
    # 操作解析
    graph.add_node("parse_operation", parse_file_operation)
    graph.add_node("validate_safety", validate_operation_safety)
    graph.add_node("check_permissions", check_file_permissions)
    
    # 操作执行
    graph.add_node("execute_move", execute_file_move)
    graph.add_node("execute_copy", execute_file_copy)
    graph.add_node("execute_delete", execute_file_delete)
    graph.add_node("execute_organize", execute_file_organize)
    
    # 结果处理
    graph.add_node("log_operation", log_file_operation)
    graph.add_node("update_index", update_file_index)
    
    # 设置工作流
    graph.set_entry_point("parse_operation")
    
    # 安全检查流水线
    graph.add_edge("parse_operation", "validate_safety")
    graph.add_edge("validate_safety", "check_permissions")
    
    # 操作路由
    graph.add_conditional_edges(
        "check_permissions",
        determine_operation_type,
        {
            "move": "execute_move",
            "copy": "execute_copy", 
            "delete": "execute_delete",
            "organize": "execute_organize",
            "denied": "log_operation"  # 权限拒绝
        }
    )
    
    # 操作后处理
    graph.add_edge("execute_move", "log_operation")
    graph.add_edge("execute_copy", "log_operation")
    graph.add_edge("execute_delete", "log_operation")
    graph.add_edge("execute_organize", "log_operation")
    
    graph.add_edge("log_operation", "update_index")
    
    return graph.compile()
```

## 3. 状态管理策略

### 全局状态结构

```python
@dataclass
class AgentState:
    """Agent全局状态"""
    
    # 输入状态
    user_query: str = ""
    session_id: str = ""
    conversation_history: List[ChatMessage] = field(default_factory=list)
    
    # 意图理解状态
    detected_intent: str = ""
    confidence_score: float = 0.0
    extracted_entities: Dict[str, Any] = field(default_factory=dict)
    
    # 搜索状态
    search_query: str = ""
    search_filters: Dict[str, Any] = field(default_factory=dict)
    search_results: List[SearchResult] = field(default_factory=list)
    
    # 问答状态
    question_type: str = ""
    retrieved_chunks: List[DocumentChunk] = field(default_factory=list)
    generated_answer: str = ""
    answer_sources: List[FileReference] = field(default_factory=list)
    
    # 文件操作状态
    file_operations: List[FileOperation] = field(default_factory=list)
    operation_results: List[OperationResult] = field(default_factory=list)
    
    # 输出状态
    final_response: str = ""
    response_type: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # 控制状态
    current_node: str = ""
    execution_path: List[str] = field(default_factory=list)
    error_message: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
```

### 状态更新函数

```python
def update_state(state: AgentState, **updates) -> AgentState:
    """安全更新状态"""
    new_state = replace(state, **updates)
    new_state.execution_path.append(new_state.current_node)
    return new_state

def merge_search_results(state: AgentState) -> AgentState:
    """合并多个搜索结果"""
    # 去重、排序、过滤逻辑
    merged_results = []
    # ... 实现合并逻辑
    
    return update_state(
        state,
        search_results=merged_results,
        current_node="merge_search_results"
    )
```

## 4. 条件路由逻辑

### 意图识别路由

```python
def determine_next_action(state: AgentState) -> str:
    """根据用户意图决定下一步操作"""
    
    query = state.user_query.lower()
    
    # 搜索意图关键词
    search_keywords = ["搜索", "查找", "找到", "寻找", "search", "find"]
    
    # 问答意图关键词  
    qa_keywords = ["什么", "为什么", "如何", "怎么", "解释", "what", "why", "how"]
    
    # 文件操作意图关键词
    operation_keywords = ["移动", "删除", "复制", "整理", "重命名", "move", "delete", "copy"]
    
    # 使用LLM进行更精确的意图识别
    intent_prompt = f"""
    分析用户查询的意图类型：
    查询: {state.user_query}
    
    可能的意图类型：
    1. search - 搜索文件
    2. question - 基于文档回答问题
    3. file_operation - 文件操作
    
    返回最匹配的意图类型：
    """
    
    # 这里会调用LLM服务
    detected_intent = call_llm_for_intent(intent_prompt)
    
    # 更新状态
    state.detected_intent = detected_intent
    
    return detected_intent

def should_continue(state: AgentState) -> str:
    """决定是否继续对话"""
    
    # 检查是否有后续问题
    if "还有" in state.user_query or "另外" in state.user_query:
        return "continue"
    
    # 检查答案质量
    if state.error_message:
        return "continue" if state.retry_count < state.max_retries else "end"
    
    return "end"
```

### 搜索策略路由

```python
def determine_search_strategy(state: FileSearchState) -> str:
    """确定搜索策略"""
    
    query = state.search_query
    
    # 分析查询特征
    has_semantic_intent = any(word in query for word in ["关于", "相关", "类似", "about", "related"])
    has_file_type = any(ext in query for ext in [".pdf", ".docx", ".txt", ".py"])
    has_keywords = len(query.split()) <= 3  # 短查询更适合关键词搜索
    
    if has_file_type:
        return "file_type"
    elif has_semantic_intent:
        return "semantic_only"
    elif has_keywords:
        return "keyword_only"
    else:
        return "hybrid"  # 混合搜索
```

## 5. 错误处理和重试机制

```python
def handle_errors(state: AgentState) -> AgentState:
    """统一错误处理"""
    
    error_type = classify_error(state.error_message)
    
    if error_type == "retrieval_error":
        # 降级到基础搜索
        return update_state(
            state,
            current_node="fallback_search",
            retry_count=state.retry_count + 1
        )
    
    elif error_type == "generation_error":
        # 重新生成答案
        return update_state(
            state,
            current_node="regenerate_answer",
            retry_count=state.retry_count + 1
        )
    
    else:
        # 返回错误信息
        return update_state(
            state,
            final_response=f"抱歉，处理请求时出现错误: {state.error_message}",
            current_node="error_response"
        )
```

## 6. 实际使用示例

### 用户查询处理流程

```python
# 示例1: 文件搜索
用户输入: "找到所有关于机器学习的PDF文件"

工作流执行路径:
understand_intent → file_search → semantic_search → rank_results → synthesize_response

状态变化:
- detected_intent: "search"
- search_query: "机器学习 PDF"
- search_results: [list of ML PDF files]
- final_response: "找到15个关于机器学习的PDF文件..."

# 示例2: 文档问答
用户输入: "根据这些财务报表，公司Q3的盈利情况如何？"

工作流执行路径:
understand_intent → document_qa → retrieve_context → generate_answer → extract_sources → synthesize_response

状态变化:
- detected_intent: "question"
- question_type: "factual"
- retrieved_chunks: [relevant financial data chunks]
- generated_answer: "根据财务报表显示..."
- answer_sources: [specific file references]

# 示例3: 文件操作
用户输入: "将桌面上的PDF文件整理到Documents文件夹"

工作流执行路径:
understand_intent → file_management → parse_operation → validate_safety → execute_organize → log_operation

状态变化:
- detected_intent: "file_operation"
- file_operations: [move operations for PDF files]
- operation_results: [success/failure for each operation]
```

## 7. 性能优化策略

### 并行执行

```python
# 在LangGraph中实现并行搜索
graph.add_node("parallel_search", execute_parallel_searches)

async def execute_parallel_searches(state: AgentState) -> AgentState:
    """并行执行多种搜索策略"""
    
    tasks = [
        semantic_search(state.search_query),
        keyword_search(state.search_query),
        file_type_search(state.search_filters)
    ]
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # 合并结果
    all_results = []
    for result in results:
        if not isinstance(result, Exception):
            all_results.extend(result)
    
    return update_state(state, search_results=all_results)
```

### 缓存机制

```python
from functools import lru_cache

@lru_cache(maxsize=128)
def cached_intent_detection(query: str) -> str:
    """缓存意图识别结果"""
    return detect_intent(query)

# 在状态图中使用缓存
def understand_user_intent(state: AgentState) -> AgentState:
    intent = cached_intent_detection(state.user_query)
    return update_state(state, detected_intent=intent)
```

## 总结

LangGraph为我们的RAG Agent项目提供了：

1. **清晰的状态管理**: 所有Agent状态都被明确定义和跟踪
2. **灵活的工作流控制**: 支持条件路由、并行执行、错误处理
3. **模块化设计**: 每个Agent都有独立的工作流图
4. **可观测性**: 完整的执行路径追踪和状态记录
5. **扩展性**: 容易添加新的节点和工作流

这种设计使得我们的Agent系统既强大又易于维护，能够处理复杂的多步骤任务，同时保持良好的用户体验。
