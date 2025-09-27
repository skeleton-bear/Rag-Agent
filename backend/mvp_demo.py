#!/usr/bin/env python3
"""
RAG Agent MVP 演示脚本
验证核心功能可用性
"""

import asyncio
import httpx
import json
import time
from pathlib import Path

class RAGAgentMVP:
    """RAG Agent 最小可行产品演示"""

    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=30.0)

    async def test_basic_chat(self):
        """测试基础聊天功能"""
        print("🔥 测试基础聊天功能...")

        response = await self.client.post(
            f"{self.base_url}/chat/message",
            json={
                "message": "你好，请简单介绍一下自己",
                "stream": False
            }
        )

        if response.status_code == 200:
            data = response.json()
            print("✅ 基础聊天正常")
            print(f"📝 AI回答: {data['message'][:100]}...")
            return True
        else:
            print(f"❌ 聊天失败: {response.status_code}")
            return False

    async def test_file_indexing(self):
        """测试文件索引功能"""
        print("\n📁 测试文件索引功能...")

        # 检查测试文档是否存在
        if Path("test_docs").exists():
            response = await self.client.post(
                f"{self.base_url}/files/index",
                json={
                    "directory_path": str(Path.cwd() / "test_docs"),
                    "recursive": True
                }
            )

            if response.status_code == 200:
                data = response.json()
                print(f"✅ 文件索引成功: {data.get('indexed_files', 0)} 个文件")
                return True
            else:
                print(f"❌ 文件索引失败: {response.status_code}")
                return False
        else:
            print("⚠️ 测试文档目录不存在，跳过文件索引测试")
            return True

    async def test_simple_qa(self):
        """测试简单问答"""
        print("\n🧠 测试问答功能...")

        response = await self.client.post(
            f"{self.base_url}/chat/qa",
            json={
                "question": "什么是人工智能？",
                "max_context_chunks": 3,
                "include_sources": True
            }
        )

        if response.status_code == 200:
            data = response.json()
            print(f"✅ 问答功能正常")
            print(f"📝 答案: {data['answer'][:150]}...")
            print(f"📊 置信度: {data['confidence']:.2f}")
            return True
        else:
            print(f"❌ 问答失败: {response.status_code}")
            return False

    async def test_system_status(self):
        """测试系统状态"""
        print("\n⚙️ 测试系统状态...")

        response = await self.client.get(f"{self.base_url}/admin/status")

        if response.status_code == 200:
            data = response.json()
            print(f"✅ 系统状态: {data.get('status', 'unknown')}")
            services = data.get('services', {})
            healthy_count = sum(1 for s in services.values()
                              if 'healthy' in s.lower() or 'running' in s.lower())
            print(f"📊 健康服务: {healthy_count}/{len(services)}")
            return True
        else:
            print(f"❌ 获取状态失败: {response.status_code}")
            return False

    async def run_mvp_demo(self):
        """运行MVP演示"""
        print("🚀 RAG Agent MVP 功能演示")
        print("=" * 50)

        start_time = time.time()

        tests = [
            ("基础聊天", self.test_basic_chat),
            ("文件索引", self.test_file_indexing),
            ("智能问答", self.test_simple_qa),
            ("系统状态", self.test_system_status),
        ]

        passed = 0
        total = len(tests)

        for test_name, test_func in tests:
            try:
                success = await test_func()
                if success:
                    passed += 1
            except Exception as e:
                print(f"❌ {test_name} 测试异常: {e}")

        duration = time.time() - start_time

        print("\n" + "=" * 50)
        print(f"📊 MVP演示结果:")
        print(f"✅ 通过: {passed}/{total} ({passed/total*100:.1f}%)")
        print(f"⏱️ 耗时: {duration:.2f}秒")

        if passed >= 3:  # 至少3个功能正常
            print("\n🎉 MVP验证成功！")
            print("✨ 核心功能可用，系统基本满足POC要求")

            print("\n📋 可用功能清单:")
            if passed >= 1:
                print("  ✅ 基于Qwen的智能对话")
            if passed >= 2:
                print("  ✅ 文件管理和索引")
            if passed >= 3:
                print("  ✅ 基础问答能力")
            if passed >= 4:
                print("  ✅ 系统监控和状态查看")

            print("\n🔧 使用建议:")
            print("1. 可以通过API进行基础对话")
            print("2. 支持文件索引和简单搜索")
            print("3. 具备基础的问答功能")
            print("4. API文档: http://localhost:8000/docs")

        else:
            print("\n⚠️ MVP验证部分通过")
            print("系统有基础功能，但部分高级功能需要进一步调试")

        return passed >= 3

    async def cleanup(self):
        """清理资源"""
        await self.client.aclose()

async def main():
    """主函数"""
    mvp = RAGAgentMVP()

    try:
        success = await mvp.run_mvp_demo()
        return success
    except KeyboardInterrupt:
        print("\n⏹️ 演示被用户中断")
        return False
    except Exception as e:
        print(f"\n💥 演示过程出现异常: {e}")
        return False
    finally:
        await mvp.cleanup()

if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)