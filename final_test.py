#!/usr/bin/env python3
"""
最终测试脚本 - 验证RAG Agent核心功能
"""

import asyncio
import httpx
import json

async def test_qwen_api_direct():
    """直接测试Qwen API - 不依赖任何框架"""
    print("🤖 测试1: Qwen API直连")
    
    try:
        client = httpx.AsyncClient(timeout=30.0)
        
        url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
        headers = {
            "Authorization": "Bearer sk-68705ba2134148fd9641f06e6accfd36",
            "Content-Type": "application/json"
        }
        data = {
            "model": "qwen-plus",
            "messages": [{"role": "user", "content": "什么是RAG技术？请简单解释"}],
            "temperature": 0.7,
            "max_tokens": 100
        }
        
        response = await client.post(url, json=data, headers=headers)
        
        if response.status_code == 200:
            result = response.json()
            answer = result["choices"][0]["message"]["content"]
            print(f"✅ Qwen API工作正常")
            print(f"📝 回答: {answer[:100]}...")
            return True
        else:
            print(f"❌ API错误: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ API异常: {e}")
        return False
    finally:
        await client.aclose()

async def test_api_server():
    """测试API服务器"""
    print("\n🌐 测试2: API服务器连接")
    
    try:
        client = httpx.AsyncClient(timeout=10.0)
        
        # 测试健康检查
        response = await client.get("http://localhost:8000/health")
        
        if response.status_code == 200:
            print("✅ API服务器正常运行")
            return True
        else:
            print(f"❌ 服务器响应异常: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 无法连接到API服务器: {e}")
        return False
    finally:
        await client.aclose()

async def test_chat_endpoint():
    """测试聊天端点"""
    print("\n💬 测试3: 聊天功能")
    
    try:
        client = httpx.AsyncClient(timeout=60.0)
        
        # 测试聊天消息
        response = await client.post(
            "http://localhost:8000/chat/message",
            json={
                "message": "你好，请简单介绍一下RAG技术",
                "stream": False
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ 聊天功能正常")
            print(f"📝 AI回复: {data.get('message', '')[:100]}...")
            return True
        else:
            print(f"❌ 聊天请求失败: {response.status_code}")
            print(f"错误详情: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ 聊天测试异常: {e}")
        return False
    finally:
        await client.aclose()

async def test_file_operations():
    """测试文件操作"""
    print("\n📁 测试4: 文件索引")
    
    try:
        # 创建测试文档
        from pathlib import Path
        
        test_dir = Path("./test_documents")
        test_dir.mkdir(exist_ok=True)
        
        test_content = """
        # RAG技术介绍
        
        RAG（Retrieval-Augmented Generation）是一种结合信息检索和文本生成的AI技术。
        它通过从外部知识库检索相关信息来增强大语言模型的生成能力。
        
        ## 主要优势
        1. 提供准确的事实信息
        2. 减少模型幻觉
        3. 支持实时知识更新
        
        ## 应用场景
        - 智能问答系统
        - 文档分析
        - 知识管理
        """
        
        (test_dir / "rag_intro.md").write_text(test_content, encoding='utf-8')
        (test_dir / "python_guide.txt").write_text("Python是一种高级编程语言，广泛用于数据科学和AI开发。", encoding='utf-8')
        
        print("✅ 创建测试文档")
        
        # 测试文件索引
        client = httpx.AsyncClient(timeout=30.0)
        
        response = await client.post(
            "http://localhost:8000/files/index",
            json={
                "directory_path": str(test_dir),
                "recursive": True
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get("success"):
                print(f"✅ 文件索引成功: {data.get('indexed_files', 0)} 个文件")
                
                # 测试文件搜索
                search_response = await client.post(
                    "http://localhost:8000/files/search",
                    json={"query": "RAG技术", "filters": {}}
                )
                
                if search_response.status_code == 200:
                    search_data = search_response.json()
                    found_count = len(search_data.get("results", []))
                    print(f"✅ 文件搜索成功: 找到 {found_count} 个结果")
                    return True
                else:
                    print(f"❌ 文件搜索失败: {search_response.status_code}")
                    return False
            else:
                print(f"❌ 文件索引失败: {data}")
                return False
        else:
            print(f"❌ 索引请求失败: {response.status_code}")
            print(f"错误详情: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ 文件操作测试异常: {e}")
        return False
    finally:
        await client.aclose()
        # 清理测试文档
        import shutil
        if test_dir.exists():
            shutil.rmtree(test_dir)
            print("🧹 清理测试文档")

async def test_qa_system():
    """测试问答系统"""
    print("\n🧠 测试5: 智能问答")
    
    try:
        client = httpx.AsyncClient(timeout=60.0)
        
        response = await client.post(
            "http://localhost:8000/chat/qa",
            json={
                "question": "什么是RAG技术？它有什么优势？",
                "max_context_chunks": 5,
                "include_sources": True
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            answer = data.get("answer", "")
            confidence = data.get("confidence", 0)
            sources_count = len(data.get("sources", []))
            
            print(f"✅ 问答系统正常")
            print(f"📝 回答: {answer[:150]}...")
            print(f"📊 置信度: {confidence:.2f}")
            print(f"📚 引用来源: {sources_count} 个")
            return True
        else:
            print(f"❌ 问答请求失败: {response.status_code}")
            print(f"错误详情: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ 问答测试异常: {e}")
        return False
    finally:
        await client.aclose()

async def test_system_status():
    """测试系统状态"""
    print("\n⚙️ 测试6: 系统状态")
    
    try:
        client = httpx.AsyncClient(timeout=30.0)
        
        response = await client.get("http://localhost:8000/admin/status")
        
        if response.status_code == 200:
            data = response.json()
            status = data.get("status", "unknown")
            services = data.get("services", {})
            
            print(f"✅ 系统状态: {status}")
            print(f"📊 服务状态:")
            for service, service_status in services.items():
                status_icon = "✅" if "healthy" in service_status or "running" in service_status else "⚠️"
                print(f"   {status_icon} {service}: {service_status}")
            
            return True
        else:
            print(f"❌ 状态请求失败: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 系统状态测试异常: {e}")
        return False
    finally:
        await client.aclose()

async def main():
    """主测试函数"""
    print("🚀 RAG Agent 最终系统测试")
    print("=" * 50)
    
    tests = [
        ("Qwen API直连", test_qwen_api_direct),
        ("API服务器", test_api_server),
        ("聊天功能", test_chat_endpoint),
        ("文件操作", test_file_operations),
        ("智能问答", test_qa_system),
        ("系统状态", test_system_status),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            success = await test_func()
            if success:
                passed += 1
            await asyncio.sleep(2)  # 测试间隔
        except Exception as e:
            print(f"❌ {test_name} 测试异常: {e}")
    
    print("\n" + "=" * 50)
    print(f"📊 测试总结:")
    print(f"✅ 通过: {passed}/{total} ({passed/total*100:.1f}%)")
    print(f"❌ 失败: {total-passed}/{total}")
    
    if passed >= total * 0.8:  # 80%以上通过认为成功
        print("\n🎉 RAG Agent系统基本功能正常！")
        print("🔧 Qwen密钥配置成功，核心功能可用")
        
        if passed == total:
            print("🌟 所有测试通过，系统完全正常！")
        else:
            print("⚠️ 部分高级功能可能需要调试")
    else:
        print("\n⚠️ 系统存在重要问题，需要进一步调试")
    
    return passed >= total * 0.8

if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)

