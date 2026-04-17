"""
工具模块
"""
from .log_tools import fetch_recent_logs, search_logs_by_keyword, get_log_statistics
from .metric_tools import query_error_rate, query_latency, query_qps, get_all_metrics
from .dependency_tools import check_dependency_status, check_all_dependencies, get_recent_changes

# 导出所有工具
ALL_TOOLS = [
    fetch_recent_logs,
    search_logs_by_keyword,
    get_log_statistics,
    query_error_rate,
    query_latency,
    query_qps,
    get_all_metrics,
    check_dependency_status,
    check_all_dependencies,
    get_recent_changes
]

__all__ = [
    'fetch_recent_logs',
    'search_logs_by_keyword',
    'get_log_statistics',
    'query_error_rate',
    'query_latency',
    'query_qps',
    'get_all_metrics',
    'check_dependency_status',
    'check_all_dependencies',
    'get_recent_changes',
    'ALL_TOOLS'
]
