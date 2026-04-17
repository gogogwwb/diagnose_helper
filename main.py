"""
主入口文件 - 多 Agent 架构
"""
import sys
from datetime import datetime
from agents.coordinator_agent import diagnose_with_multi_agent
from persistence import get_checkpoint_manager


def main():
    """主函数 - 使用多 Agent 系统"""
    
    # 示例告警数据
    alert_data = {
        "model": "adult_detection",
        "error_rate": 0.75,
        "latency": 5000,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    print("\n📢 模拟告警:")
    print(f"  模型: {alert_data['model']}")
    print(f"  错误率: {alert_data['error_rate']}")
    print(f"  延迟: {alert_data['latency']}ms")
    print(f"  时间: {alert_data['timestamp']}")
    
    # 执行多 Agent 诊断
    report = diagnose_with_multi_agent(alert_data)
    
    # 打印报告
    print("\n" + "=" * 60)
    print("📋 诊断报告")
    print("=" * 60)
    print(report)
    
    # 保存报告
    report_file = f"diagnosis_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    print(f"\n✓ 报告已保存到: {report_file}")


def show_stats():
    """显示持久化统计信息"""
    print("\n📊 持久化统计信息")
    print("=" * 60)
    
    checkpoint_manager = get_checkpoint_manager()
    stats = checkpoint_manager.export_statistics()
    
    print(f"\n向量库:")
    print(f"  - 历史案例数: {stats['vector_store']['total_cases']}")
    print(f"  - 索引路径: {stats['vector_store']['index_path']}")
    
    print(f"\n检查点存储:")
    print(f"  - 连接: {stats['checkpoint_store']['connection']}")


def test_persistence():
    """测试持久化功能"""
    print("\n🧪 测试持久化功能")
    print("=" * 60)
    
    checkpoint_manager = get_checkpoint_manager()
    
    # 测试保存案例
    test_alert = {
        "model": "test_model",
        "error_rate": 0.5,
        "latency": 2000
    }
    
    test_diagnosis = {
        "root_cause": "测试根因",
        "explanation": "这是一个测试案例",
        "quick_fix": ["步骤1", "步骤2"],
        "confidence": 0.9
    }
    
    case_id = checkpoint_manager.save_diagnosis_case(test_alert, test_diagnosis)
    print(f"\n✓ 测试案例已保存: {case_id}")
    
    # 测试搜索
    similar = checkpoint_manager.search_similar_cases(test_alert, k=2)
    print(f"\n✓ 找到 {len(similar)} 个相似案例")
    
    for i, case in enumerate(similar, 1):
        print(f"\n案例 {i}:")
        print(f"  相似度: {case['similarity_score']:.4f}")
        print(f"  内容: {case['content'][:100]}...")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "--stats":
            show_stats()
        elif sys.argv[1] == "--test":
            test_persistence()
        else:
            print("用法:")
            print("  python main.py           # 运行诊断")
            print("  python main.py --stats   # 显示统计")
            print("  python main.py --test    # 测试持久化")
    else:
        main()
