#!/usr/bin/env python3
"""
仅测试Qwen API连接
"""

import asyncio
import httpx
import json

async def test_qwen_api():
    """测试Qwen API"""
    print("🤖 测试Qwen API连接...")
    
    # Qwen API配置
    api_key = "sk-68705ba2134148fd9641f06e6accfd36"
    base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    model_name = "qwen-plus"
    
    try:
        client = httpx.AsyncClient(timeout=30.0)
        
        # 构建请求
        url = f"{base_url}/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": model_name,
            "messages": [
                {"role": "user", "content": "你好，请简单介绍一下你自己"}
            ],
            "temperature": 0.7,
            "max_tokens": 100
        }
        
        print(f"📡 向 {url} 发送请求...")
        print(f"🔑 使用API密钥: {api_key[:20]}...")
        
        # 发送请求
        response = await client.post(url, json=data, headers=headers)
        
        print(f"📊 响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            answer = result["choices"][0]["message"]["content"]
            
            print("✅ Qwen API连接成功！")
            print(f"🤖 AI回复: {answer}")
            
            # 测试基础对话
            print("\n🔄 测试基础对话...")
            
            data2 = {
                "model": model_name,
                "messages": [
                    {"role": "user", "content": "什么是RAG技术？请用一句话解释"}
                ],
                "temperature": 0.7,
                "max_tokens": 50
            }
            
            response2 = await client.post(url, json=data2, headers=headers)
            
            if response2.status_code == 200:
                result2 = response2.json()
                answer2 = result2["choices"][0]["message"]["content"]
                print(f"🤖 RAG解释: {answer2}")
                print("✅ 对话功能正常！")
                return True
            else:
                print(f"❌ 第二次请求失败: {response2.status_code}")
                print(f"错误信息: {response2.text}")
                return False
        else:
            print(f"❌ API请求失败: {response.status_code}")
            print(f"错误信息: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ 请求过程异常: {str(e)}")
        return False
    finally:
        await client.aclose()

async def test_stream_response():
    """测试流式响应"""
    print("\n🌊 测试流式响应...")
    
    api_key = "sk-68705ba2134148fd9641f06e6accfd36"
    base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    model_name = "qwen-plus"
    
    try:
        client = httpx.AsyncClient(timeout=30.0)
        
        url = f"{base_url}/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": model_name,
            "messages": [
                {"role": "user", "content": "请简单说说机器学习的三个主要类型"}
            ],
            "temperature": 0.7,
            "max_tokens": 150,
            "stream": True
        }
        
        print("📡 测试流式响应...")
        
        async with client.stream("POST", url, json=data, headers=headers) as response:
            if response.status_code == 200:
                print("✅ 流式连接建立成功")
                
                full_response = ""
                chunk_count = 0
                
                async for line in response.aiter_lines():
                    if line.strip():
                        if line.startswith("data: "):
                            line_data = line[6:]
                            
                            if line_data.strip() == "[DONE]":
                                break
                            
                            try:
                                chunk_data = json.loads(line_data)
                                if "choices" in chunk_data and chunk_data["choices"]:
                                    delta = chunk_data["choices"][0].get("delta", {})
                                    content = delta.get("content", "")
                                    if content:
                                        full_response += content
                                        chunk_count += 1
                                        print(f"📦 收到块 {chunk_count}: {content}", end="", flush=True)
                            except json.JSONDecodeError:
                                continue
                
                print(f"\n✅ 流式响应完成！")
                print(f"📊 总共收到 {chunk_count} 个数据块")
                print(f"📝 完整回复: {full_response}")
                return True
            else:
                print(f"❌ 流式请求失败: {response.status_code}")
                return False
                
    except Exception as e:
        print(f"❌ 流式测试异常: {str(e)}")
        return False
    finally:
        await client.aclose()

async def main():
    """主函数"""
    print("🚀 Qwen API 专项测试开始...\n")
    
    # 测试普通对话
    api_success = await test_qwen_api()
    
    # 测试流式响应
    stream_success = await test_stream_response()
    
    print(f"\n📊 测试总结:")
    print(f"✅ 普通对话: {'成功' if api_success else '失败'}")
    print(f"✅ 流式响应: {'成功' if stream_success else '失败'}")
    
    if api_success and stream_success:
        print("\n🎉 Qwen API 完全正常！可以继续集成到RAG系统中")
        return True
    else:
        print("\n⚠️ 部分功能异常，请检查API配置")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)

