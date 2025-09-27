#!/usr/bin/env python3
"""
RAG Agent 系统测试脚本 - ✅ 已完成
测试各项功能是否正常工作
"""

import asyncio
import httpx
import json
import time
import os
from pathlib import Path


class RAGAgentTester:
    """RAG Agent 测试器"""
    
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=30.0)
        self.test_results = []
    
    def log_test(self, test_name: str, success: bool, message: str = "", data: any = None):
        """记录测试结果"""
        status = "✅" if success else "❌"
        result = {
            "test": test_name,
            "success": success,
            "message": message,
            "data": data,
            "timestamp": time.time()
        }
        self.test_results.append(result)
        print(f"{status} {test_name}: {message}")
        if data and success:
            print(f"   📊 数据: {json.dumps(data, ensure_ascii=False, indent=2)[:200]}...")
    
    async def test_health_check(self):
        """测试健康检查"""
        try:
            response = await self.client.get(f"{self.base_url}/health")
            if response.status_code == 200:
                data = response.json()
                self.log_test("健康检查", True, "系统运行正常", data)
                return True
            else:
                self.log_test("健康检查", False, f"状态码: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("健康检查", False, f"连接失败: {str(e)}")
            return False
    
    async def test_llm_service(self):
        """测试LLM服务"""
        try:
            response = await self.client.post(
                f"{self.base_url}/chat/message",
                json={
                    "message": "你好，请简单介绍一下自己",
                    "stream": False
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                self.log_test("LLM服务", True, "Qwen API正常工作", {"response_length": len(data.get("message", ""))})
                return True
            else:
                self.log_test("LLM服务", False, f"状态码: {response.status_code}, 响应: {response.text}")
                return False
        except Exception as e:
            self.log_test("LLM服务", False, f"请求失败: {str(e)}")
            return False
    
    async def test_file_indexing(self):
        """测试文件索引功能"""
        try:
            # 创建测试文档
            test_dir = Path("./test_documents")
            test_dir.mkdir(exist_ok=True)
            
            # 创建测试文档
            test_files = [
                ("机器学习基础.txt", "机器学习是人工智能的一个重要分支，它使计算机能够从数据中学习并做出预测。深度学习是机器学习的一个子领域。"),
                ("Python编程.txt", "Python是一种高级编程语言，广泛用于数据科学、机器学习和Web开发。它具有简洁的语法和强大的库生态系统。"),
                ("项目文档.txt", "这是一个RAG Agent项目，结合了检索增强生成技术，能够智能地回答基于文档的问题。")
            ]
            
            for filename, content in test_files:
                (test_dir / filename).write_text(content, encoding='utf-8')
            
            # 测试文件索引
            response = await self.client.post(
                f"{self.base_url}/files/index",
                json={
                    "directory_path": str(test_dir),
                    "recursive": True
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                success = data.get("success", False) and data.get("indexed_files", 0) > 0
                self.log_test("文件索引", success, f"索引了 {data.get('indexed_files', 0)} 个文件", data)
                return success
            else:
                self.log_test("文件索引", False, f"状态码: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("文件索引", False, f"索引失败: {str(e)}")
            return False
    
    async def test_file_search(self):
        """测试文件搜索"""
        try:
            response = await self.client.post(
                f"{self.base_url}/files/search",
                json={
                    "query": "机器学习",
                    "filters": {}
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                found_files = len(data.get("results", []))
                success = found_files > 0
                self.log_test("文件搜索", success, f"找到 {found_files} 个相关文件", {"total_count": data.get("total_count", 0)})
                return success
            else:
                self.log_test("文件搜索", False, f"状态码: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("文件搜索", False, f"搜索失败: {str(e)}")
            return False
    
    async def test_semantic_search(self):
        """测试语义搜索"""
        try:
            response = await self.client.post(
                f"{self.base_url}/search/semantic",
                json={
                    "query": "人工智能和深度学习",
                    "top_k": 5,
                    "similarity_threshold": 0.1
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                found_results = len(data.get("results", []))
                self.log_test("语义搜索", True, f"找到 {found_results} 个语义相关结果", {"search_time": data.get("search_time", 0)})
                return True
            else:
                self.log_test("语义搜索", False, f"状态码: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("语义搜索", False, f"语义搜索失败: {str(e)}")
            return False
    
    async def test_qa_system(self):
        """测试问答系统"""
        try:
            response = await self.client.post(
                f"{self.base_url}/chat/qa",
                json={
                    "question": "什么是机器学习？它有什么应用？",
                    "max_context_chunks": 5,
                    "include_sources": True
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                has_answer = len(data.get("answer", "")) > 10
                has_sources = len(data.get("sources", [])) > 0
                confidence = data.get("confidence", 0)
                
                success = has_answer and confidence > 0
                self.log_test("问答系统", success, f"生成答案 (置信度: {confidence:.2f})", {
                    "answer_length": len(data.get("answer", "")),
                    "sources_count": len(data.get("sources", [])),
                    "confidence": confidence
                })
                return success
            else:
                self.log_test("问答系统", False, f"状态码: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("问答系统", False, f"问答失败: {str(e)}")
            return False
    
    async def test_hybrid_search(self):
        """测试混合搜索"""
        try:
            response = await self.client.post(
                f"{self.base_url}/search/advanced",
                json={
                    "query": "Python编程语言",
                    "strategy": "hybrid",
                    "semantic_weight": 0.7,
                    "keyword_weight": 0.3,
                    "rerank_enabled": True,
                    "top_k": 10
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                found_results = len(data.get("results", []))
                search_time = data.get("search_time", 0)
                reranked = data.get("metadata", {}).get("reranked", False)
                
                self.log_test("混合搜索", True, f"找到 {found_results} 个结果，重排序: {reranked}", {
                    "search_time": search_time,
                    "reranked": reranked
                })
                return True
            else:
                self.log_test("混合搜索", False, f"状态码: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("混合搜索", False, f"混合搜索失败: {str(e)}")
            return False
    
    async def test_system_status(self):
        """测试系统状态"""
        try:
            response = await self.client.get(f"{self.base_url}/admin/status")
            
            if response.status_code == 200:
                data = response.json()
                status = data.get("status", "unknown")
                services = data.get("services", {})
                
                healthy_services = sum(1 for s in services.values() if "healthy" in s or "running" in s)
                total_services = len(services)
                
                self.log_test("系统状态", True, f"系统状态: {status}, 健康服务: {healthy_services}/{total_services}", {
                    "status": status,
                    "services": services
                })
                return True
            else:
                self.log_test("系统状态", False, f"状态码: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("系统状态", False, f"获取状态失败: {str(e)}")
            return False
    
    async def test_stream_chat(self):
        """测试流式聊天"""
        try:
            response = await self.client.post(
                f"{self.base_url}/chat/message/stream",
                json={
                    "message": "请用一句话介绍什么是RAG技术",
                    "stream": True
                }
            )
            
            if response.status_code == 200:
                # 读取流式响应
                chunks = []
                async for chunk in response.aiter_text():
                    if chunk.strip():
                        chunks.append(chunk)
                
                received_data = len(chunks) > 0
                self.log_test("流式聊天", received_data, f"接收到 {len(chunks)} 个数据块", {"chunks_count": len(chunks)})
                return received_data
            else:
                self.log_test("流式聊天", False, f"状态码: {response.status_code}")
                return False
        except Exception as e:
            self.log_test("流式聊天", False, f"流式聊天失败: {str(e)}")
            return False
    
    async def run_all_tests(self):
        """运行所有测试"""
        print("🚀 开始RAG Agent系统测试...\n")
        
        tests = [
            ("基础连接测试", self.test_health_check),
            ("LLM服务测试", self.test_llm_service),
            ("文件索引测试", self.test_file_indexing),
            ("文件搜索测试", self.test_file_search),
            ("语义搜索测试", self.test_semantic_search),
            ("问答系统测试", self.test_qa_system),
            ("混合搜索测试", self.test_hybrid_search),
            ("流式聊天测试", self.test_stream_chat),
            ("系统状态测试", self.test_system_status),
        ]
        
        passed = 0
        total = len(tests)
        
        for test_name, test_func in tests:
            print(f"\n📋 正在执行: {test_name}")
            try:
                success = await test_func()
                if success:
                    passed += 1
            except Exception as e:
                self.log_test(test_name, False, f"测试异常: {str(e)}")
            
            # 测试间隔
            await asyncio.sleep(1)
        
        # 生成测试报告
        print(f"\n📊 测试完成！")
        print(f"✅ 通过: {passed}/{total} ({passed/total*100:.1f}%)")
        print(f"❌ 失败: {total-passed}/{total}")
        
        if passed == total:
            print("\n🎉 所有测试通过！RAG Agent系统工作正常！")
        else:
            print(f"\n⚠️  有 {total-passed} 个测试失败，请检查相关功能")
        
        return passed, total
    
    async def cleanup(self):
        """清理资源"""
        await self.client.aclose()
        
        # 清理测试文档
        import shutil
        test_dir = Path("./test_documents")
        if test_dir.exists():
            shutil.rmtree(test_dir)
            print("🧹 清理测试文档完成")


async def main():
    """主函数"""
    tester = RAGAgentTester()
    
    try:
        passed, total = await tester.run_all_tests()
        
        # 生成详细报告
        print(f"\n📋 详细测试报告:")
        for result in tester.test_results:
            status = "✅" if result["success"] else "❌"
            print(f"{status} {result['test']}: {result['message']}")
        
        return passed == total
        
    except KeyboardInterrupt:
        print("\n⏹️  测试被用户中断")
        return False
    except Exception as e:
        print(f"\n💥 测试过程出现异常: {str(e)}")
        return False
    finally:
        await tester.cleanup()


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)

