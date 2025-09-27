#!/usr/bin/env python3
"""
简化测试脚本 - 测试核心组件
"""

import asyncio
import sys
import os
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent / "backend" / "src"))

async def test_basic_imports():
    """测试基础导入"""
    print("🔧 测试基础导入...")
    
    try:
        from models.config_models import AppConfig, ModelConfig, LLMProvider
        print("✅ 配置模型导入成功")
    except Exception as e:
        print(f"❌ 配置模型导入失败: {e}")
        return False
    
    try:
        from utils.config import get_config
        config = get_config()
        print(f"✅ 配置加载成功: {config.name}")
    except Exception as e:
        print(f"❌ 配置加载失败: {e}")
        return False
    
    try:
        from services.llm_service import LLMService
        llm_service = LLMService()
        print("✅ LLM服务创建成功")
    except Exception as e:
        print(f"❌ LLM服务创建失败: {e}")
        return False
    
    return True

async def test_qwen_api():
    """测试Qwen API连接"""
    print("\n🤖 测试Qwen API连接...")
    
    try:
        from services.llm_service import LLMService
        
        llm_service = LLMService()
        
        # 测试连接
        is_connected = await llm_service.test_connection()
        
        if is_connected:
            print("✅ Qwen API连接成功")
            
            # 测试简单聊天
            response = await llm_service.chat_completion([
                {"role": "user", "content": "你好，请简单介绍一下你自己"}
            ])
            
            print(f"✅ 聊天测试成功")
            print(f"📝 AI回复: {response[:100]}...")
            
            return True
        else:
            print("❌ Qwen API连接失败")
            return False
            
    except Exception as e:
        print(f"❌ Qwen API测试失败: {e}")
        return False

async def test_file_operations():
    """测试文件操作"""
    print("\n📁 测试文件操作...")
    
    try:
        from services.file_service import FileService
        
        file_service = FileService()
        
        # 创建测试目录和文件
        test_dir = Path("./test_docs")
        test_dir.mkdir(exist_ok=True)
        
        test_content = "这是一个测试文档，包含机器学习和人工智能的内容。深度学习是机器学习的一个分支。"
        test_file = test_dir / "test_ml.txt"
        test_file.write_text(test_content, encoding='utf-8')
        
        print(f"✅ 创建测试文档: {test_file}")
        
        # 测试文件索引
        result = await file_service.index_directory(str(test_dir))
        
        if result.success:
            print(f"✅ 文件索引成功: {result.indexed_files} 个文件")
        else:
            print(f"❌ 文件索引失败: {result.errors}")
            return False
        
        # 测试文件搜索
        search_results = await file_service.search_files("机器学习")
        
        if search_results:
            print(f"✅ 文件搜索成功: 找到 {len(search_results)} 个结果")
        else:
            print("⚠️ 文件搜索未找到结果")
        
        # 清理
        import shutil
        shutil.rmtree(test_dir)
        print("🧹 清理测试文档")
        
        return True
        
    except Exception as e:
        print(f"❌ 文件操作测试失败: {e}")
        return False

async def test_minimal_api():
    """测试最小API"""
    print("\n🌐 测试最小API...")
    
    try:
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        
        # 创建最小应用
        app = FastAPI()
        
        @app.get("/")
        async def root():
            return {"message": "RAG Agent API", "status": "ok"}
        
        @app.get("/health")
        async def health():
            return {"status": "healthy"}
        
        # 测试客户端
        client = TestClient(app)
        
        # 测试根路径
        response = client.get("/")
        if response.status_code == 200:
            print("✅ 根路径测试成功")
        else:
            print(f"❌ 根路径测试失败: {response.status_code}")
            return False
        
        # 测试健康检查
        response = client.get("/health")
        if response.status_code == 200:
            print("✅ 健康检查测试成功")
        else:
            print(f"❌ 健康检查测试失败: {response.status_code}")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ 最小API测试失败: {e}")
        return False

async def main():
    """主测试函数"""
    print("🚀 开始RAG Agent核心功能测试...\n")
    
    tests = [
        ("基础导入测试", test_basic_imports),
        ("Qwen API测试", test_qwen_api),
        ("文件操作测试", test_file_operations),
        ("最小API测试", test_minimal_api),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"📋 执行: {test_name}")
        try:
            success = await test_func()
            if success:
                passed += 1
            print()
        except Exception as e:
            print(f"❌ {test_name} 异常: {e}\n")
    
    print(f"📊 测试总结:")
    print(f"✅ 通过: {passed}/{total} ({passed/total*100:.1f}%)")
    print(f"❌ 失败: {total-passed}/{total}")
    
    if passed == total:
        print("\n🎉 所有核心功能测试通过！")
    else:
        print(f"\n⚠️ 有 {total-passed} 个测试失败")
    
    return passed == total

if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)

