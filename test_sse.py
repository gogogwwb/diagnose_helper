"""
测试 SSE 流式输出
"""
import requests
import json
import time

API_BASE_URL = "http://localhost:8000"

def test_sse():
    """测试 SSE 流式诊断"""
    print("=" * 60)
    print("🧪 测试 SSE 流式输出")
    print("=" * 60)
    
    # 1. 创建会话
    print("\n1️⃣ 创建会话...")
    response = requests.post(f"{API_BASE_URL}/sessions")
    session_data = response.json()
    session_id = session_data["session_id"]
    print(f"   ✓ 会话 ID: {session_id}")
    
    # 2. 开始流式诊断
    print("\n2️⃣ 开始流式诊断...")
    url = f"{API_BASE_URL}/sessions/{session_id}/diagnose/stream"
    params = {
        "model": "adult_detection",
        "error_rate": 0.75,
        "latency": 5000
    }
    
    print(f"   URL: {url}")
    print(f"   参数: {params}")
    
    # 使用 stream=True 接收 SSE
    response = requests.get(url, params=params, stream=True, timeout=120)
    
    print("\n3️⃣ 接收 SSE 事件:")
    print("-" * 60)
    
    event_count = 0
    for line in response.iter_lines():
        if line:
            line = line.decode('utf-8')
            
            # 解析 SSE 格式
            if line.startswith('event:'):
                event_type = line.split(':', 1)[1].strip()
                print(f"\n📨 事件类型: {event_type}")
            elif line.startswith('data:'):
                data = line.split(':', 1)[1].strip()
                try:
                    data_json = json.loads(data)
                    print(f"   数据: {json.dumps(data_json, ensure_ascii=False, indent=2)}")
                except json.JSONDecodeError:
                    print(f"   数据: {data}")
                
                event_count += 1
    
    print("-" * 60)
    print(f"\n✅ 测试完成，共接收 {event_count} 个事件")
    
    # 4. 查看消息历史
    print("\n4️⃣ 查看消息历史...")
    response = requests.get(f"{API_BASE_URL}/sessions/{session_id}/messages")
    messages = response.json()["messages"]
    print(f"   ✓ 共 {len(messages)} 条消息")
    
    for i, msg in enumerate(messages, 1):
        print(f"\n   消息 {i} ({msg['role']}):")
        print(f"   {msg['content'][:100]}...")
    
    # 5. 删除会话
    print("\n5️⃣ 删除会话...")
    response = requests.delete(f"{API_BASE_URL}/sessions/{session_id}")
    print(f"   ✓ {response.json()['message']}")
    
    print("\n" + "=" * 60)
    print("✅ 所有测试通过！")
    print("=" * 60)


if __name__ == "__main__":
    try:
        test_sse()
    except requests.exceptions.ConnectionError:
        print("❌ 错误: 无法连接到后端 API")
        print("请先启动后端: uv run python web_api.py")
    except KeyboardInterrupt:
        print("\n\n⚠️ 测试被中断")
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
