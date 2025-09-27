#!/usr/bin/env python3
"""
简单的测试服务器 - 验证基础功能
"""

import sys
import asyncio
from pathlib import Path

# 添加后端路径
sys.path.insert(0, str(Path(__file__).parent / "backend" / "src"))

from fastapi import FastAPI
import uvicorn
import httpx

# 创建简单的FastAPI应用
app = FastAPI(title="RAG Agent Test API")

@app.get("/")
async def root():
    return {"message": "RAG Agent Test API", "status": "ok"}

@app.get("/health")
async def health():
    return {"status": "healthy", "timestamp": "2024-01-01"}

@app.post("/test/qwen")
async def test_qwen_direct():
    """直接测试Qwen API"""
    try:
        client = httpx.AsyncClient(timeout=30.0)
        
        url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
        
        headers = {
            "Authorization": "Bearer sk-68705ba2134148fd9641f06e6accfd36",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "qwen-plus",
            "messages": [
                {"role": "user", "content": "简单说一下什么是RAG技术"}
            ],
            "temperature": 0.7,
            "max_tokens": 100
        }
        
        response = await client.post(url, json=data, headers=headers)
        
        if response.status_code == 200:
            result = response.json()
            answer = result["choices"][0]["message"]["content"]
            
            return {
                "success": True,
                "answer": answer,
                "api_status": "working"
            }
        else:
            return {
                "success": False,
                "error": f"API返回状态码: {response.status_code}",
                "details": response.text
            }
            
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }
    finally:
        await client.aclose()

@app.post("/test/llm_service")
async def test_llm_service():
    """测试LLM服务"""
    try:
        from services.llm_service import LLMService
        
        llm_service = LLMService()
        
        # 测试连接
        is_connected = await llm_service.test_connection()
        
        if is_connected:
            # 测试对话
            response = await llm_service.chat_completion([
                {"role": "user", "content": "你好，请介绍一下RAG技术"}
            ])
            
            return {
                "success": True,
                "connected": True,
                "response": response[:200] + "..." if len(response) > 200 else response
            }
        else:
            return {
                "success": False,
                "connected": False,
                "error": "LLM服务连接测试失败"
            }
            
    except Exception as e:
        return {
            "success": False,
            "error": f"LLM服务测试异常: {str(e)}"
        }

@app.get("/test/imports")
async def test_imports():
    """测试关键模块导入"""
    results = {}
    
    # 测试配置导入
    try:
        from utils.config import get_config
        config = get_config()
        results["config"] = {"success": True, "app_name": config.name}
    except Exception as e:
        results["config"] = {"success": False, "error": str(e)}
    
    # 测试LLM服务导入
    try:
        from services.llm_service import LLMService
        results["llm_service"] = {"success": True}
    except Exception as e:
        results["llm_service"] = {"success": False, "error": str(e)}
    
    # 测试文件服务导入
    try:
        from services.file_service import FileService
        results["file_service"] = {"success": True}
    except Exception as e:
        results["file_service"] = {"success": False, "error": str(e)}
    
    # 测试模型导入
    try:
        from models.file_models import FileOperation, OperationResult
        results["models"] = {"success": True}
    except Exception as e:
        results["models"] = {"success": False, "error": str(e)}
    
    return results

if __name__ == "__main__":
    print("🚀 启动简单测试服务器...")
    print("📍 服务地址: http://localhost:8000")
    print("📖 测试端点:")
    print("   GET  /health - 健康检查")
    print("   POST /test/qwen - 测试Qwen API")
    print("   POST /test/llm_service - 测试LLM服务")
    print("   GET  /test/imports - 测试模块导入")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)

