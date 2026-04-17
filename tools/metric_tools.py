"""
指标查询工具
"""
from langchain.tools import tool
from typing import Dict, List
import requests
import config

@tool
def query_error_rate(model_name: str, time_window: str = "10m") -> Dict:
    """
    查询模型错误率
    
    Args:
        model_name: 模型名称
        time_window: 时间窗口
    
    Returns:
        错误率数据
    """
    try:
        # 实际场景：调用 Prometheus API
        # query = f'rate(model_errors_total{{model="{model_name}"}}[{time_window}])'
        # response = requests.get(
        #     f"{config.PROMETHEUS_URL}/api/v1/query",
        #     params={"query": query}
        # )
        # data = response.json()['data']['result']
        
        # 模拟数据
        return {
            "model": model_name,
            "error_rate": 0.75,
            "normal_error_rate": 0.02,
            "increase": "37.5x",
            "time_window": time_window
        }
    
    except Exception as e:
        return {"error": str(e)}


@tool
def query_latency(model_name: str, time_window: str = "10m") -> Dict:
    """
    查询模型延迟
    
    Args:
        model_name: 模型名称
        time_window: 时间窗口
    
    Returns:
        延迟数据
    """
    try:
        # 模拟数据
        return {
            "model": model_name,
            "latency_p50": 2000,
            "latency_p95": 4500,
            "latency_p99": 5000,
            "normal_latency_p99": 300,
            "increase": "16.7x",
            "time_window": time_window
        }
    
    except Exception as e:
        return {"error": str(e)}


@tool
def query_qps(model_name: str, time_window: str = "10m") -> Dict:
    """
    查询模型 QPS
    
    Args:
        model_name: 模型名称
        time_window: 时间窗口
    
    Returns:
        QPS 数据
    """
    try:
        # 模拟数据
        return {
            "model": model_name,
            "current_qps": 450,
            "normal_qps": 500,
            "change": "-10%",
            "time_window": time_window
        }
    
    except Exception as e:
        return {"error": str(e)}


@tool
def get_all_metrics(model_name: str, time_window: str = "10m") -> Dict:
    """
    获取模型所有关键指标
    
    Args:
        model_name: 模型名称
        time_window: 时间窗口
    
    Returns:
        所有指标数据
    """
    try:
        error_rate = query_error_rate.invoke({"model_name": model_name, "time_window": time_window})
        latency = query_latency.invoke({"model_name": model_name, "time_window": time_window})
        qps = query_qps.invoke({"model_name": model_name, "time_window": time_window})
        
        return {
            "error_rate": error_rate,
            "latency": latency,
            "qps": qps
        }
    
    except Exception as e:
        return {"error": str(e)}
