"""
日志查询工具
"""
from langchain.tools import tool
from typing import List, Dict
import requests
import config

@tool
def fetch_recent_logs(model_name: str, time_window: str = "10m", level: str = "ERROR") -> List[str]:
    """
    获取指定模型最近的日志
    
    Args:
        model_name: 模型名称，如 "adult_detection"
        time_window: 时间窗口，如 "10m", "1h"
        level: 日志级别，如 "ERROR", "WARN", "INFO"
    
    Returns:
        日志列表
    """
    try:
        # 实际场景：调用日志系统 API（如 Elasticsearch, Loki）
        # 这里提供模拟实现
        
        # 示例：调用 Elasticsearch
        # response = requests.post(
        #     f"{config.LOG_SERVICE_URL}/_search",
        #     json={
        #         "query": {
        #             "bool": {
        #                 "must": [
        #                     {"match": {"model": model_name}},
        #                     {"match": {"level": level}},
        #                     {"range": {"@timestamp": {"gte": f"now-{time_window}"}}}
        #                 ]
        #             }
        #         },
        #         "size": config.MAX_LOG_LINES,
        #         "sort": [{"@timestamp": "desc"}]
        #     }
        # )
        # logs = [hit['_source']['message'] for hit in response.json()['hits']['hits']]
        
        # 模拟数据（实际使用时替换为真实 API 调用）
        logs = [
            f"[ERROR] {model_name}: Connection timeout to feature_db after 5000ms",
            f"[ERROR] {model_name}: Failed to fetch features, retry 3/3",
            f"[ERROR] {model_name}: Model inference failed: timeout",
            f"[WARN] {model_name}: High latency detected: 3500ms",
            f"[ERROR] {model_name}: Redis connection pool exhausted",
        ]
        
        return logs[:config.MAX_LOG_LINES]
    
    except Exception as e:
        return [f"Error fetching logs: {str(e)}"]


@tool
def search_logs_by_keyword(keyword: str, time_window: str = "10m") -> List[str]:
    """
    根据关键词搜索日志
    
    Args:
        keyword: 搜索关键词
        time_window: 时间窗口
    
    Returns:
        匹配的日志列表
    """
    try:
        # 模拟实现
        logs = [
            f"[ERROR] Found {keyword} in model execution",
            f"[WARN] {keyword} threshold exceeded",
        ]
        return logs
    
    except Exception as e:
        return [f"Error searching logs: {str(e)}"]


@tool
def get_log_statistics(model_name: str, time_window: str = "10m") -> Dict:
    """
    获取日志统计信息
    
    Args:
        model_name: 模型名称
        time_window: 时间窗口
    
    Returns:
        统计信息字典
    """
    try:
        # 模拟实现
        stats = {
            "total_logs": 1500,
            "error_count": 450,
            "warn_count": 200,
            "info_count": 850,
            "error_rate": 0.30,
            "top_errors": [
                {"message": "Connection timeout", "count": 200},
                {"message": "Model inference failed", "count": 150},
                {"message": "Redis error", "count": 100}
            ]
        }
        return stats
    
    except Exception as e:
        return {"error": str(e)}
