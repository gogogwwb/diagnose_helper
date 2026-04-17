"""
多 Agent 系统测试
"""
import pytest
from datetime import datetime
from unittest.mock import Mock, patch

# 测试数据
SAMPLE_ALERT = {
    "model": "test_model",
    "error_rate": 0.75,
    "latency": 5000,
    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
}


class TestLogAnalysisAgent:
    """测试日志分析 Agent"""
    
    def test_analyze_logs_basic(self):
        """测试基本日志分析功能"""
        from agents.log_analysis_agent import analyze_logs
        
        # Mock LLM 响应
        with patch('agents.log_analysis_agent.ChatOpenAI') as mock_llm:
            mock_instance = Mock()
            mock_instance.invoke.return_value.content = '''
            {
                "thought": "测试思考",
                "action": "Finish",
                "action_input": {
                    "log_summary": "测试日志摘要",
                    "error_patterns": ["错误模式1"],
                    "anomalies": [{"type": "超时", "count": 10}],
                    "key_findings": ["关键发现1"],
                    "confidence": 0.85
                },
                "is_final": true
            }
            '''
            mock_llm.return_value = mock_instance
            
            result = analyze_logs(
                model_name="test_model",
                time_window="10m",
                alert_context=SAMPLE_ALERT
            )
            
            assert result is not None
            assert "log_summary" in result
            assert "confidence" in result
            assert result["confidence"] > 0


class TestDependencyCheckAgent:
    """测试依赖检查 Agent"""
    
    def test_check_dependencies_basic(self):
        """测试基本依赖检查功能"""
        from agents.dependency_check_agent import check_dependencies
        
        # Mock LLM 响应
        with patch('agents.dependency_check_agent.ChatOpenAI') as mock_llm:
            mock_instance = Mock()
            mock_instance.invoke.return_value.content = '''
            {
                "thought": "测试思考",
                "action": "Finish",
                "action_input": {
                    "dependency_summary": "测试依赖摘要",
                    "unhealthy_services": [],
                    "recent_changes": [],
                    "impact_analysis": "无影响",
                    "key_findings": ["所有服务正常"],
                    "confidence": 0.90
                },
                "is_final": true
            }
            '''
            mock_llm.return_value = mock_instance
            
            result = check_dependencies(alert_context=SAMPLE_ALERT)
            
            assert result is not None
            assert "dependency_summary" in result
            assert "confidence" in result


class TestCoordinatorAgent:
    """测试协调器 Agent"""
    
    @pytest.mark.skip(reason="需要完整的环境配置")
    def test_diagnose_with_multi_agent(self):
        """测试多 Agent 诊断（需要完整环境）"""
        from agents.coordinator_agent import diagnose_with_multi_agent
        
        result = diagnose_with_multi_agent(SAMPLE_ALERT)
        
        assert result is not None
        assert isinstance(result, str)
        assert "故障诊断报告" in result


class TestPersistence:
    """测试持久化功能"""
    
    @pytest.mark.skip(reason="需要 PostgreSQL 和 Faiss 环境")
    def test_checkpoint_manager_init(self):
        """测试检查点管理器初始化"""
        from persistence import get_checkpoint_manager
        
        manager = get_checkpoint_manager()
        
        assert manager is not None
        assert manager.postgres_saver is not None
        assert manager.vectorstore is not None
    
    @pytest.mark.skip(reason="需要 Faiss 环境")
    def test_save_and_search_case(self):
        """测试保存和搜索案例"""
        from persistence import get_checkpoint_manager
        
        manager = get_checkpoint_manager()
        
        # 保存案例
        case_id = manager.save_diagnosis_case(
            alert=SAMPLE_ALERT,
            diagnosis={
                "root_cause": "测试根因",
                "explanation": "测试说明",
                "quick_fix": ["步骤1"],
                "confidence": 0.9
            }
        )
        
        assert case_id is not None
        
        # 搜索案例
        similar = manager.search_similar_cases(SAMPLE_ALERT, k=1)
        
        assert len(similar) > 0


class TestIntegration:
    """集成测试"""
    
    def test_config_loading(self):
        """测试配置加载"""
        import config
        
        assert config.OPENAI_MODEL is not None
        assert config.CONFIDENCE_THRESHOLD > 0
        assert config.MAX_REACT_STEPS > 0
    
    def test_tools_import(self):
        """测试工具导入"""
        from tools import (
            fetch_recent_logs,
            get_all_metrics,
            check_all_dependencies
        )
        
        assert fetch_recent_logs is not None
        assert get_all_metrics is not None
        assert check_all_dependencies is not None
    
    def test_agents_import(self):
        """测试 Agent 导入"""
        from agents import (
            analyze_logs,
            check_dependencies,
            diagnose_with_multi_agent
        )
        
        assert analyze_logs is not None
        assert check_dependencies is not None
        assert diagnose_with_multi_agent is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
