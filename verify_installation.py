"""
验证安装脚本
检查所有依赖是否正确安装
"""
import sys


def check_python_version():
    """检查 Python 版本"""
    print("=" * 60)
    print("检查 Python 版本")
    print("=" * 60)
    
    version = sys.version_info
    print(f"Python 版本: {version.major}.{version.minor}.{version.micro}")
    
    if version.major >= 3 and version.minor >= 11:
        print("✅ Python 版本符合要求 (>= 3.11)")
        return True
    else:
        print("❌ Python 版本过低，需要 >= 3.11")
        return False


def check_core_packages():
    """检查核心包"""
    print("\n" + "=" * 60)
    print("检查核心包")
    print("=" * 60)
    
    packages = {
        "langchain": "LangChain",
        "langgraph": "LangGraph",
        "langchain_openai": "LangChain OpenAI",
        "langchain_community": "LangChain Community",
        "faiss": "Faiss",
        "psycopg": "psycopg",
        "pydantic": "Pydantic",
        "dotenv": "python-dotenv",
        "requests": "Requests"
    }
    
    all_ok = True
    
    for module, name in packages.items():
        try:
            mod = __import__(module)
            version = getattr(mod, "__version__", "unknown")
            print(f"✅ {name:25} {version}")
        except ImportError as e:
            print(f"❌ {name:25} 未安装")
            all_ok = False
    
    return all_ok


def check_langgraph_version():
    """检查 LangGraph 版本"""
    print("\n" + "=" * 60)
    print("检查 LangGraph 版本")
    print("=" * 60)
    
    try:
        import langgraph
        version = langgraph.__version__
        print(f"LangGraph 版本: {version}")
        
        major = int(version.split('.')[0])
        if major == 1:
            print("✅ LangGraph 版本正确 (1.x)")
            return True
        else:
            print(f"⚠️ LangGraph 版本为 {major}.x，期望 1.x")
            return False
    except Exception as e:
        print(f"❌ 检查失败: {e}")
        return False


def check_checkpoint_packages():
    """检查检查点包"""
    print("\n" + "=" * 60)
    print("检查检查点包")
    print("=" * 60)
    
    try:
        from langgraph.checkpoint.postgres import PostgresSaver
        print("✅ langgraph-checkpoint-postgres 可用")
        
        # 检查是否可以创建 PostgresSaver
        print("✅ PostgresSaver 类可导入")
        return True
    except ImportError as e:
        print(f"❌ 检查点包导入失败: {e}")
        return False


def check_project_modules():
    """检查项目模块"""
    print("\n" + "=" * 60)
    print("检查项目模块")
    print("=" * 60)
    
    modules = [
        ("agents.coordinator_agent", "协调器 Agent"),
        ("agents.log_analysis_agent", "日志分析 Agent"),
        ("agents.dependency_check_agent", "依赖检查 Agent"),
        ("persistence.checkpoint_manager", "持久化管理器"),
        ("tools.log_tools", "日志工具"),
        ("tools.metric_tools", "指标工具"),
        ("tools.dependency_tools", "依赖工具"),
        ("config", "配置模块")
    ]
    
    all_ok = True
    
    for module, name in modules:
        try:
            __import__(module)
            print(f"✅ {name:20} 可导入")
        except ImportError as e:
            print(f"❌ {name:20} 导入失败: {e}")
            all_ok = False
    
    return all_ok


def check_config():
    """检查配置"""
    print("\n" + "=" * 60)
    print("检查配置")
    print("=" * 60)
    
    try:
        import config
        
        # 检查关键配置
        configs = [
            ("OPENAI_API_KEY", config.OPENAI_API_KEY),
            ("OPENAI_MODEL", config.OPENAI_MODEL),
            ("POSTGRES_CONNECTION_STRING", config.POSTGRES_CONNECTION_STRING),
            ("FAISS_INDEX_PATH", config.FAISS_INDEX_PATH),
            ("CONFIDENCE_THRESHOLD", config.CONFIDENCE_THRESHOLD),
            ("MAX_REACT_STEPS", config.MAX_REACT_STEPS),
            ("MAX_REPLAN_ITERATIONS", config.MAX_REPLAN_ITERATIONS)
        ]
        
        all_ok = True
        
        for key, value in configs:
            if value is None or (isinstance(value, str) and not value):
                print(f"⚠️ {key:30} 未设置")
                if key == "OPENAI_API_KEY":
                    all_ok = False
            else:
                # 隐藏敏感信息
                if "KEY" in key or "PASSWORD" in key:
                    display_value = "***" + str(value)[-4:] if len(str(value)) > 4 else "***"
                else:
                    display_value = str(value)
                print(f"✅ {key:30} {display_value}")
        
        return all_ok
    except Exception as e:
        print(f"❌ 配置检查失败: {e}")
        return False


def main():
    """主函数"""
    print("\n🔍 开始验证安装...\n")
    
    results = []
    
    # 检查 Python 版本
    results.append(("Python 版本", check_python_version()))
    
    # 检查核心包
    results.append(("核心包", check_core_packages()))
    
    # 检查 LangGraph 版本
    results.append(("LangGraph 版本", check_langgraph_version()))
    
    # 检查检查点包
    results.append(("检查点包", check_checkpoint_packages()))
    
    # 检查项目模块
    results.append(("项目模块", check_project_modules()))
    
    # 检查配置
    results.append(("配置", check_config()))
    
    # 总结
    print("\n" + "=" * 60)
    print("验证总结")
    print("=" * 60)
    
    all_passed = True
    for name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"{name:20} {status}")
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 60)
    
    if all_passed:
        print("✅ 所有检查通过！系统已就绪。")
        print("\n下一步:")
        print("1. 启动 PostgreSQL: docker-compose up -d postgres")
        print("2. 初始化数据库: uv run python scripts/init_db.py")
        print("3. 运行诊断: uv run python main.py")
    else:
        print("❌ 部分检查失败，请查看上面的错误信息。")
        print("\n常见问题:")
        print("- 如果 OPENAI_API_KEY 未设置，请编辑 .env 文件")
        print("- 如果包导入失败，请运行: uv sync")
        print("- 如果 PostgreSQL 连接失败，请运行: docker-compose up -d postgres")
    
    print("=" * 60)
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
