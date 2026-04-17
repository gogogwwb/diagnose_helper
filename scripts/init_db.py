"""
数据库初始化脚本
初始化 PostgreSQL 和 Faiss 向量数据库
"""
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import psycopg
from persistence import get_checkpoint_manager
import config


def init_postgresql():
    """初始化 PostgreSQL 数据库"""
    print("=" * 60)
    print("初始化 PostgreSQL 数据库")
    print("=" * 60)
    
    try:
        # 连接到 postgres 数据库（默认数据库）
        conn_string = f"postgresql://{config.POSTGRES_USER}:{config.POSTGRES_PASSWORD}@{config.POSTGRES_HOST}:{config.POSTGRES_PORT}/postgres"
        
        with psycopg.connect(conn_string, autocommit=True) as conn:
            with conn.cursor() as cur:
                # 检查数据库是否存在
                cur.execute(
                    "SELECT 1 FROM pg_database WHERE datname = %s",
                    (config.POSTGRES_DB,)
                )
                
                if cur.fetchone():
                    print(f"✓ 数据库 '{config.POSTGRES_DB}' 已存在")
                else:
                    # 创建数据库
                    cur.execute(f"CREATE DATABASE {config.POSTGRES_DB}")
                    print(f"✓ 数据库 '{config.POSTGRES_DB}' 创建成功")
        
        # 连接到目标数据库并初始化表
        print("\n初始化检查点表...")
        checkpoint_manager = get_checkpoint_manager()
        print("✓ 检查点表初始化完成")
        
        print("\n✅ PostgreSQL 初始化成功")
        
    except Exception as e:
        print(f"\n❌ PostgreSQL 初始化失败: {e}")
        print("\n请确保:")
        print("  1. PostgreSQL 服务已启动")
        print("  2. 配置文件中的连接信息正确")
        print("  3. 用户有创建数据库的权限")
        sys.exit(1)


def init_faiss():
    """初始化 Faiss 向量数据库"""
    print("\n" + "=" * 60)
    print("初始化 Faiss 向量数据库")
    print("=" * 60)
    
    try:
        checkpoint_manager = get_checkpoint_manager()
        
        # 向量库已在 CheckpointManager 初始化时创建
        stats = checkpoint_manager.export_statistics()
        
        print(f"✓ Faiss 索引路径: {stats['vector_store']['index_path']}")
        print(f"✓ 当前案例数: {stats['vector_store']['total_cases']}")
        
        print("\n✅ Faiss 初始化成功")
        
    except Exception as e:
        print(f"\n❌ Faiss 初始化失败: {e}")
        sys.exit(1)


def add_sample_cases():
    """添加示例案例到向量库"""
    print("\n" + "=" * 60)
    print("添加示例案例")
    print("=" * 60)
    
    checkpoint_manager = get_checkpoint_manager()
    
    sample_cases = [
        {
            "alert": {
                "model": "adult_detection",
                "error_rate": 0.8,
                "latency": 5000
            },
            "diagnosis": {
                "root_cause": "特征库索引重建导致超时",
                "explanation": "特征库正在进行索引重建，导致查询延迟增加，进而引发大量超时错误",
                "quick_fix": [
                    "暂停索引重建任务",
                    "切换到备用特征库",
                    "增加超时时间配置"
                ],
                "confidence": 0.9
            }
        },
        {
            "alert": {
                "model": "violence_detection",
                "error_rate": 0.6,
                "latency": 3000
            },
            "diagnosis": {
                "root_cause": "Redis 连接池耗尽",
                "explanation": "Redis 连接池配置过小，高并发场景下连接池耗尽，导致请求失败",
                "quick_fix": [
                    "增加 Redis 连接池大小",
                    "重启应用释放僵死连接",
                    "检查是否有连接泄漏"
                ],
                "confidence": 0.85
            }
        },
        {
            "alert": {
                "model": "spam_detection",
                "error_rate": 0.5,
                "latency": 2000
            },
            "diagnosis": {
                "root_cause": "Kafka 消费延迟",
                "explanation": "Kafka 消费者处理速度慢，消息积压导致延迟增加",
                "quick_fix": [
                    "增加消费者实例数",
                    "优化消息处理逻辑",
                    "临时增加消费者线程数"
                ],
                "confidence": 0.8
            }
        }
    ]
    
    for i, case in enumerate(sample_cases, 1):
        case_id = checkpoint_manager.save_diagnosis_case(
            alert=case["alert"],
            diagnosis=case["diagnosis"],
            metadata={"sample": True, "case_number": i}
        )
        print(f"✓ 示例案例 {i} 已添加: {case_id}")
    
    print(f"\n✅ 已添加 {len(sample_cases)} 个示例案例")


def main():
    """主函数"""
    print("\n🚀 开始初始化数据库...")
    
    # 初始化 PostgreSQL
    init_postgresql()
    
    # 初始化 Faiss
    init_faiss()
    
    # 询问是否添加示例案例
    response = input("\n是否添加示例案例到向量库？(y/n): ")
    if response.lower() == 'y':
        add_sample_cases()
    
    print("\n" + "=" * 60)
    print("✅ 所有初始化完成")
    print("=" * 60)
    print("\n现在可以运行: uv run python main.py")


if __name__ == "__main__":
    main()
