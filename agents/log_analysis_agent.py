"""
日志分析 Agent - 使用 LangGraph 1.x 新特性
采用 create_react_agent 和结构化输出
"""
from typing import Dict, List
from pydantic import BaseModel, Field

from langgraph.prebuilt import create_react_agent
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

import config
from tools.log_tools import fetch_recent_logs, search_logs_by_keyword, get_log_statistics


# ==================== 结构化输出定义 ====================

class LogAnalysisResult(BaseModel):
    """日志分析结果的结构化输出"""
    log_summary: str = Field(description="日志摘要，简要描述日志的整体情况")
    error_patterns: List[str] = Field(description="识别出的错误模式列表")
    anomalies: List[Dict] = Field(description="异常列表，每个异常包含 type, description, count")
    key_findings: List[str] = Field(description="关键发现列表")
    confidence: float = Field(description="分析置信度，0-1之间", ge=0.0, le=1.0)


# ==================== 创建 ReAct Agent ====================

def create_log_analysis_agent():
def create_log_analysis_agent():
    """
    创建日志分析 ReAct Agent
    使用 LangGraph 1.x 的 create_react_agent
    """
    # 创建 LLM
    llm = ChatOpenAI(
        model=config.OPENAI_MODEL,
        temperature=0
    )
    
    # 定义工具列表
    tools = [
        fetch_recent_logs,
        search_logs_by_keyword,
        get_log_statistics
    ]
    
    # 系统提示
    system_message = """你是一个专业的日志分析专家。

你的任务是深度分析日志，找出异常和错误模式。

分析步骤：
1. 首先获取最近的日志（使用 fetch_recent_logs）
2. 如果发现特定错误，使用关键词搜索（使用 search_logs_by_keyword）
3. 获取日志统计信息（使用 get_log_statistics）
4. 综合分析，给出结论

注意事项：
- 关注错误率、超时、连接失败等关键问题
- 识别错误模式和异常趋势
- 提供具体的关键发现
- 评估分析的置信度

完成分析后，总结你的发现。"""
    
    # 创建 ReAct agent（自动处理 Thought-Action-Observation 循环）
    agent = create_react_agent(
        model=llm,
        tools=tools,
        state_modifier=system_message
    )
    
    return agent


# ==================== 结果提取函数 ====================

def extract_analysis_result(agent_output: Dict) -> LogAnalysisResult:
    """
    从 agent 输出中提取结构化结果
    使用 LLM 的结构化输出功能
    """
    # 获取 agent 的最终消息
    messages = agent_output.get("messages", [])
    
    if not messages:
        return LogAnalysisResult(
            log_summary="分析失败：无输出",
            error_patterns=[],
            anomalies=[],
            key_findings=[],
            confidence=0.0
        )
    
    # 获取最后一条消息（agent 的最终回复）
    final_message = messages[-1]
    
    # 使用 LLM 提取结构化信息
    llm = ChatOpenAI(model=config.OPENAI_MODEL, temperature=0)
    llm_with_structure = llm.with_structured_output(LogAnalysisResult)
    
    extraction_prompt = f"""
基于以下日志分析过程和结果，提取结构化信息：

{final_message.content}

请提取：
1. log_summary: 日志摘要
2. error_patterns: 错误模式列表
3. anomalies: 异常列表（包含 type, description, count）
4. key_findings: 关键发现列表
5. confidence: 分析置信度（0-1）
"""
    
    try:
        result = llm_with_structure.invoke([HumanMessage(content=extraction_prompt)])
        return result
    except Exception as e:
        print(f"结构化提取失败: {e}")
        # 降级处理
        return LogAnalysisResult(
            log_summary=final_message.content[:200],
            error_patterns=["提取失败"],
            anomalies=[],
            key_findings=["请查看原始输出"],
            confidence=0.5
        )


# ==================== 主函数 ====================

def analyze_logs(
    model_name: str,
    time_window: str,
    alert_context: Dict
) -> Dict:
    """
    分析日志的主函数
    
    Args:
        model_name: 模型名称
        time_window: 时间窗口
        alert_context: 告警上下文
    
    Returns:
        日志分析结果
    """
    print("=" * 60)
    print("日志分析 Agent (LangGraph 1.x - create_react_agent)")
    print("=" * 60)
    
    # 创建 agent
    agent = create_log_analysis_agent()
    
    # 构造输入消息
    input_message = f"""
请分析模型 {model_name} 的日志。

告警上下文：
- 错误率: {alert_context.get('error_rate', 'N/A')}
- 延迟: {alert_context.get('latency', 'N/A')}ms
- 时间窗口: {time_window}

请使用可用的工具进行深度分析，找出异常和错误模式。
"""
    
    # 执行 agent（自动进行 ReAct 循环）
    result = agent.invoke({
        "messages": [HumanMessage(content=input_message)]
    })
    
    # 提取结构化结果
    structured_result = extract_analysis_result(result)
    
    print(f"\n✅ 日志分析完成 (置信度: {structured_result.confidence:.2f})")
    
    # 转换为字典返回
    return {
        "log_summary": structured_result.log_summary,
        "error_patterns": structured_result.error_patterns,
        "anomalies": structured_result.anomalies,
        "key_findings": structured_result.key_findings,
        "confidence": structured_result.confidence
    }
