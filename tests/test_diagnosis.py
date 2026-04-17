"""
测试文件
"""
import pytest
from agents.diagnosis_agent import diagnose_alert, create_diagnosis_graph


def test_diagnose_alert():
    """测试诊断功能"""
    alert_data = {
        "model": "test_model",
        "error_rate": 0.5,
        "latency": 2000,
        "timestamp": "2024-04-16 10:00:00"
    }
    
    report = diagnose_alert(alert_data)
    
    # 验证报告包含关键信息
    assert "故障诊断报告" in report
    assert "test_model" in report
    assert "根因分析" in report
    assert "快速修复步骤" in report


def test_graph_creation():
    """测试图创建"""
    graph = create_diagnosis_graph()
    
    # 验证图可以成功创建
    assert graph is not None


def test_low_confidence_scenario():
    """测试低置信度场景"""
    # 这个测试需要 mock LLM 响应
    # 实际项目中可以使用 pytest-mock
    pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
