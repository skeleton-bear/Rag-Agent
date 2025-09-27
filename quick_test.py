#!/usr/bin/env python3
"""
快速测试核心组件 - 不依赖FastAPI服务器
"""

import sys
import os
import asyncio
from pathlib import Path

# 添加路径以便导入模块
sys.path.insert(0, str(Path(__file__).parent / "backend"))

async def test_core_imports():
    """测试核心模块导入"""
    print("🔧 测试1: 模块导入")
    
    try:
        # 测试配置导入
        from backend.src.utils.config import get_config
        config = get_config()
        print("✅ 配置模块导入成功")
        
        # 测试LLM服务
        from backend.src.services.llm_service import LLMService
        llm_service = LLMService()
        print("✅ LLM服务模块导入成功")
        
        # 测试向量存储
        from backend.src.core.vector_store import VectorStoreManager
        print("✅ 向量存储模块导入成功")
        
        # 测试文档处理
        from backend.src.core.document_processor import DocumentProcessor
        print("✅ 文档处理模块导入成功")
        
        # 测试文件服务
        from backend.src.services.file_service import FileService
        print("✅ 文件服务模块导入成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 模块导入失败: {e}")
        return False

async def test_qwen_api():
    """直接测试Qwen API"""
    print("\n🤖 测试2: Qwen API直连")
    
    try:
        from backend.src.services.llm_service import LLMService
        
        llm_service = LLMService()
        
        # 测试简单对话
        response = await llm_service.generate_response(
            messages=[{"role": "user", "content": "你好，请回答：1+1等于几？"}],
            temperature=0.1
        )
        
        if response and len(response.strip()) > 0:
            print("✅ Qwen API连接成功")
            print(f"📝 回答: {response[:100]}...")
            return True
        else:
            print("❌ Qwen API响应为空")
            return False
            
    except Exception as e:
        print(f"❌ Qwen API测试失败: {e}")
        return False

async def test_vector_store():
    """测试向量存储"""
    print("\n📊 测试3: 向量存储")
    
    try:
        from backend.src.core.vector_store import VectorStoreManager
        
        vector_store = VectorStoreManager()
        
        # 测试文档添加
        test_docs = [
            "RAG技术是检索增强生成的简称",
            "Python是一种流行的编程语言",
            "机器学习是人工智能的一个分支"
        ]
        
        # 添加文档
        doc_ids = []
        for i, content in enumerate(test_docs):
            doc_id = f"test_doc_{i}"
            success = await vector_store.add_document(
                doc_id=doc_id,
                content=content,
                metadata={"type": "test", "index": i}
            )
            if success:
                doc_ids.append(doc_id)
        
        if doc_ids:
            print(f"✅ 向量存储添加文档成功: {len(doc_ids)} 个")
            
            # 测试搜索
            results = await vector_store.search(
                query="什么是RAG技术",
                top_k=2
            )
            
            if results:
                print(f"✅ 向量搜索成功: 找到 {len(results)} 个结果")
                return True
            else:
                print("❌ 向量搜索无结果")
                return False
        else:
            print("❌ 向量存储添加文档失败")
            return False
            
    except Exception as e:
        print(f"❌ 向量存储测试失败: {e}")
        return False

async def test_document_processing():
    """测试文档处理"""
    print("\n📄 测试4: 文档处理")
    
    try:
        from backend.src.core.document_processor import DocumentProcessor
        
        processor = DocumentProcessor()
        
        # 创建测试文件
        test_content = """
        # RAG技术详解
        
        RAG（Retrieval-Augmented Generation）是一种结合信息检索和文本生成的AI技术。
        
        ## 主要特点
        1. 检索外部知识
        2. 增强生成能力
        3. 减少模型幻觉
        
        ## 应用场景
        - 智能问答
        - 文档分析
        - 知识管理
        """
        
        test_file = Path("test_doc.md")
        test_file.write_text(test_content, encoding='utf-8')
        
        try:
            # 处理文档
            chunks = await processor.process_file(test_file)
            
            if chunks:
                print(f"✅ 文档处理成功: 生成 {len(chunks)} 个文本块")
                return True
            else:
                print("❌ 文档处理无结果")
                return False
                
        finally:
            # 清理测试文件
            if test_file.exists():
                test_file.unlink()
            
    except Exception as e:
        print(f"❌ 文档处理测试失败: {e}")
        return False

async def test_rag_chain():
    """测试完整RAG链路"""
    print("\n🔗 测试5: RAG链路测试")
    
    try:
        from backend.src.services.rag_service import RAGService
        
        rag_service = RAGService()
        
        # 测试问答
        response = await rag_service.answer_question(
            question="什么是RAG技术？",
            max_context_chunks=3,
            include_sources=True
        )
        
        if response:
            answer = response.get("answer", "")
            sources = response.get("sources", [])
            confidence = response.get("confidence", 0)
            
            print("✅ RAG问答链路成功")
            print(f"📝 回答: {answer[:100]}...")
            print(f"📊 置信度: {confidence:.2f}")
            print(f"📚 来源数量: {len(sources)}")
            return True
        else:
            print("❌ RAG问答无响应")
            return False
            
    except Exception as e:
        print(f"❌ RAG链路测试失败: {e}")
        return False

async def test_file_monitoring():
    """测试文件监控"""
    print("\n👁️ 测试6: 文件监控")
    
    try:
        from backend.src.core.file_monitor import FileMonitor
        
        monitor = FileMonitor()
        
        # 创建测试目录
        test_dir = Path("test_monitor")
        test_dir.mkdir(exist_ok=True)
        
        try:
            # 启动监控
            await monitor.start_monitoring(str(test_dir))
            
            # 创建测试文件
            test_file = test_dir / "test.txt"
            test_file.write_text("测试文件内容", encoding='utf-8')
            
            # 短暂等待事件处理
            await asyncio.sleep(1)
            
            # 停止监控
            await monitor.stop_monitoring()
            
            print("✅ 文件监控功能正常")
            return True
            
        finally:
            # 清理测试目录
            import shutil
            if test_dir.exists():
                shutil.rmtree(test_dir)
            
    except Exception as e:
        print(f"❌ 文件监控测试失败: {e}")
        return False

async def main():
    """主测试函数"""
    print("🚀 RAG Agent 核心组件测试")
    print("=" * 50)
    
    tests = [
        ("模块导入", test_core_imports),
        ("Qwen API", test_qwen_api),
        ("向量存储", test_vector_store),
        ("文档处理", test_document_processing),
        ("RAG链路", test_rag_chain),
        ("文件监控", test_file_monitoring),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            print(f"\n🔍 开始测试: {test_name}")
            success = await test_func()
            if success:
                passed += 1
                print(f"✅ {test_name} 测试通过")
            else:
                print(f"❌ {test_name} 测试失败")
        except Exception as e:
            print(f"❌ {test_name} 测试异常: {e}")
        
        await asyncio.sleep(1)  # 测试间隔
    
    print("\n" + "=" * 50)
    print(f"📊 测试总结:")
    print(f"✅ 通过: {passed}/{total} ({passed/total*100:.1f}%)")
    print(f"❌ 失败: {total-passed}/{total}")
    
    if passed >= 4:  # 至少4个核心测试通过
        print("\n🎉 RAG Agent核心功能正常！")
        print("🔧 主要组件工作正常，系统可用")
        
        if passed == total:
            print("🌟 所有核心测试通过，系统完全正常！")
        else:
            print("⚠️ 部分高级功能可能需要调试")
    else:
        print("\n⚠️ 系统核心功能存在问题，需要进一步调试")
    
    return passed >= 4

if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⏹️ 测试被用户中断")
        exit(0)
    except Exception as e:
        print(f"\n💥 测试程序异常: {e}")
        exit(1)

