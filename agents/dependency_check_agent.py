"""
依赖检查 Agent - 使用 LangGraph 1.x 新特性
采用 create_react_agent 和结构化输出
"""
from typing import Dict, List
from pydantic import BaseModel, Field

from langgraph.prebuilt import create_react_agent
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

import config
from tools.dependency_tools import check_dependency_status, check_all_dependencies, get_recent_changes


# ==================== 结构化输出定义 ====================

class DependencyCheckResult(BaseModel):
    """依赖检查结果的结构化输出"""
    dependency_summary: str = Field(description="依赖服务摘要")
    unhealthy_services: List[Dict] = Field(description="异常服务列表")
    recent_changes: List[Dict] = Field(description="最近的系统变更")
    impact_analysis: str = Field(description="影响分析")
    key_findings: List[str] = Field(description="关键发现列表")
    confidence: float = Field(description="分析置信度，0-1之间", ge=0.0, le=1.0)


# ==================== 创建 ReAct Agent ====================

def create_dependency_check_agent():
    """
    创建依赖检查 ReAct Agent
    使用 LangGraph 1.x 的 create_react_agent
    """
    # 创建 LLM
    llm = ChatOpenAI(
        model=config.OPENAI_MODEL,
        temperature=0
    )
    
    # 定义工具列表
    tools = [
        check_dependency_status,
        check_all_dependencies,
        get_recent_changes
    ]
    
    # 系统提示
    system_message = """你是一个专业的依赖服务诊断专家。

你的任务是检查依赖服务的健康状态，找出可能影响系统的问题。

分析步骤：
1. 首先检查所有依赖服务的状态（使用 check_all_dependencies）
2. 如果发现异常服务，深入检查该服务（使用 check_dependency_status）
3. 获取最近的系统变更记录（使用 get_recent_changes）
4. 分析变更与故障的关联性
5. 综合评估影响

注意事项：
- 关注服务延迟、错误率、可用性
- 识别最近的变更（部署、配置修改等）
- 分析变更与故障的时间关联
- 评估对系统的影响程度
- 提供具体的关键发现

完成检查后，总结你的发现。"""
    
    # 创建 ReAct agent
    agent = create_react_agent(
        model=llm,
        tools=tools,
        state_modifier=system_message
    )
    
    return agent


# ==================== 结果提取函数 ====================

def extract_check_result(agent_output: Dict) -> DependencyCheckResult:
    """
    从 agent 输出中提取结构化结果
    """
    messages = agent_output.get("messages", [])
    
    if not messages:
        return DependencyCheckResult(
            dependency_summary="检查失败：无输出",
            unhealthy_services=[],
            recent_changes=[],
            impact_analysis="",
            key_findings=[],
            confidence=0.0
        )
    
    final_message = messages[-1]
    
    # 使用 LLM 提取结构化信息
    llm = ChatOpenAI(model=config.OPENAI_MODEL, temperature=0)
    llm_with_structure = llm.with_structured_output(DependencyCheckResult)
    
    extraction_prompt = f"""
基于以下依赖检查过程和结果，提取结构化信息：

{final_message.content}

请提取：
1. dependency_summary: 依赖服务摘要
2. unhealthy_services: 异常服务列表（包含 service, status, issue）
3. recent_changes: 最近的系统变更（包含 time, service, change）
4. impact_analysis: 影响分析
5. key_findings: 关键发现列表
6. confidence: 分析置信度（0-1）
"""
    
    try:
        result = llm_with_structure.invoke([HumanMessage(content=extraction_prompt)])
        return result
    except Exception as e:
        print(f"结构化提取失败: {e}")
        return DependencyCheckResult(
            dependency_summary=final_message.content[:200],
            unhealthy_services=[],
            recent_changes=[],
            impact_analysis="提取失败",
            key_findings=["请查看原始输出"],
            confidence=0.5
        )


# ==================== 主函数 ====================

def check_dependencies(alert_context: Dict) -> Dict:
    """
    检查依赖服务的主函数
    
    Args:
        alert_context: 告警上下文
    
    Returns:
        依赖检查结果
    """
    print("=" * 60)
    print("依赖检查 Agent (LangGraph 1.x - create_react_agent)")
    print("=" * 60)
    
    # 创建 agent
    agent = create_dependency_check_agent()
    
    # 构造输入消息
    input_message = f"""
请检查依赖服务的健康状态。

告警上下文：
- 模型: {alert_context.get('model', 'N/A')}
- 错误率: {alert_context.get('error_rate', 'N/A')}
- 延迟: {alert_context.get('latency', 'N/A')}ms

请使用可用的工具进行全面检查，找出可能影响系统的问题。
特别关注最近的系统变更。
"""
    
    # 执行 agent
    result = agent.invoke({
        "messages": [HumanMessage(content=input_message)]
    })
    
    # 提取结构化结果
    structured_result = extract_check_result(result)
    
    print(f"\n✅ 依赖检查完成 (置信度: {structured_result.confidence:.2f})")
    
    # 转换为字典返回
    return {
        "dependency_summary": structured_result.dependency_summary,
        "unhealthy_services": structured_result.unhealthy_services,
        "recent_changes": structured_result.recent_changes,
        "impact_analysis": structured_result.impact_analysis,
        "key_findings": structured_result.key_findings,
        "confidence": structured_result.confidence
    }
