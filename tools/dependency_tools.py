"""
依赖服务检查工具
"""
from langchain.tools import tool
from typing import Dict, List
import requests
import config

@tool
def check_dependency_status(service_name: str) -> Dict:
    """
    检查依赖服务的健康状态
    
    Args:
        service_name: 服务名称，如 "redis", "mysql", "kafka"
    
    Returns:
        服务状态信息
    """
    try:
        # 实际场景：调用监控系统 API
        # response = requests.get(
        #     f"{config.PROMETHEUS_URL}/api/v1/query",
        #     params={"query": f'up{{service="{service_name}"}}'}
        # )
        
        # 模拟数据
        if service_name == "feature_db":
            return {
                "service": service_name,
                "status": "degraded",  # healthy, degraded, down
                "latency_p99": 3000,
                "normal_latency": 50,
                "error_rate": 0.15,
                "details": "Slow query detected, index rebuild in progress"
            }
        elif service_name == "redis":
            return {
                "service": service_name,
                "status": "healthy",
                "latency_p99": 2,
                "normal_latency": 2,
                "error_rate": 0.001,
                "details": "All good"
            }
        else:
            return {
                "service": service_name,
                "status": "healthy",
                "latency_p99": 10,
                "normal_latency": 10,
                "error_rate": 0.001,
                "details": "All good"
            }
    
    except Exception as e:
        return {"service": service_name, "error": str(e)}


@tool
def check_all_dependencies() -> Dict:
    """
    检查所有依赖服务的状态
    
    Returns:
        所有依赖服务的状态
    """
    try:
        results = {}
        for service in config.DEPENDENCY_SERVICES:
            results[service] = check_dependency_status.invoke({"service_name": service})
        
        return results
    
    except Exception as e:
        return {"error": str(e)}


@tool
def get_recent_changes(time_window: str = "1h") -> List[Dict]:
    """
    获取最近的系统变更记录
    
    Args:
        time_window: 时间窗口
    
    Returns:
        变更记录列表
    """
    try:
        # 实际场景：调用发布系统 API
        # response = requests.get(
        #     f"{config.DEPLOYMENT_SERVICE_URL}/api/deployments",
        #     params={"since": time_window}
        # )
        
        # 模拟数据
        changes = [
            {
                "time": "10 minutes ago",
                "service": "feature_db",
                "change": "Index rebuild started",
                "author": "DBA Team",
                "impact": "Expected slow queries for 30 minutes"
            },
            {
                "time": "2 hours ago",
                "service": "adult_detection",
                "change": "Model version upgraded to v2.1",
                "author": "ML Team",
                "impact": "None"
            }
        ]
        
        return changes
    
    except Exception as e:
        return [{"error": str(e)}]
