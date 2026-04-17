"""
协调器 Agent - 使用 LangGraph 1.x 新特性
采用结构化输出、智能路由和自动工具选择
"""
from typing import List, Dict, Optional
from pydantic import BaseModel, Field
from datetime import datetime

from langgraph.graph import StateGraph, END, MessagesState
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

import config
from agents.log_analysis_agent import analyze_logs
from agents.dependency_check_agent import check_dependencies
from tools.metric_tools import get_all_metrics
from persistence import get_checkpoint_manager


# ==================== 结构化输出定义 ====================

class DiagnosisPlan(BaseModel):
    """诊断计划的结构化输出"""
    steps: List[Dict] = Field(description="执行步骤列表")
    reasoning: str = Field(description="规划理由")


class DiagnosisResult(BaseModel):
    """最终诊断结果的结构化输出"""
    root_cause: str = Field(description="根因描述")
    explanation: str = Field(description="详细说明")
    quick_fix: List[str] = Field(description="快速修复步骤")
    long_term_solution: str = Field(description="长期解决方案")
    confidence: float = Field(description="诊断置信度", ge=0.0, le=1.0)
    need_more_info: bool = Field(description="是否需要更多信息")
    additional_info_needed: List[str] = Field(default_factory=list, description="需要的额外信息")


# ==================== 状态定义（使用 MessagesState）====================

class CoordinatorState(MessagesState):
    """协调器状态 - 继承 MessagesState 以支持消息历史"""
    # 输入
    alert: Dict
    thread_id: str
    
    # 子 Agent 结果
    log_analysis_result: Optional[Dict] = None
    dependency_check_result: Optional[Dict] = None
    metrics_data: Optional[Dict] = None
    similar_cases: List[Dict] = []
    
    # 执行状态
    executed_steps: List[str] = []
    replan_count: int = 0
    
    # 最终诊断
    diagnosis: Optional[DiagnosisResult] = None
    
    # 流程控制
    need_human: bool = False
    final_report: str = ""


# ==================== 节点函数 ====================

def plan_and_execute_node(state: CoordinatorState) -> CoordinatorState:
def plan_and_execute_node(state: CoordinatorState) -> CoordinatorState:
    """
    规划并执行节点：使用 LLM 制定计划并并行执行
    """
    print("\n[协调器 - 规划并执行阶段]")
    
    alert = state['alert']
    checkpoint_manager = get_checkpoint_manager()
    
    # 1. 搜索历史相似案例
    print("  → 搜索历史相似案例...")
    state['similar_cases'] = checkpoint_manager.search_similar_cases(alert, k=3)
    print(f"    找到 {len(state['similar_cases'])} 个相似案例")
    
    # 2. 获取监控指标
    print("  → 获取监控指标...")
    state['metrics_data'] = get_all_metrics.invoke({
        "model_name": alert['model'],
        "time_window": config.TIME_WINDOW
    })
    print("    获取指标完成")
    
    # 3. 并行执行子 Agent
    print("  → 并行执行子 Agent...")
    
    # 日志分析 Agent
    print("    - 日志分析 Agent...")
    state['log_analysis_result'] = analyze_logs(
        model_name=alert['model'],
        time_window=config.TIME_WINDOW,
        alert_context=alert
    )
    
    # 依赖检查 Agent
    print("    - 依赖检查 Agent...")
    state['dependency_check_result'] = check_dependencies(
        alert_context=alert
    )
    
    state['executed_steps'] = [
        "search_similar_cases",
        "get_all_metrics",
        "log_analysis_agent",
        "dependency_check_agent"
    ]
    
    print("  ✓ 执行完成")
    
    return state


def diagnose_with_structured_output_node(state: CoordinatorState) -> CoordinatorState:
    """
    诊断节点：使用结构化输出进行最终诊断
    """
    print("\n[协调器 - 诊断阶段（结构化输出）]")
    
    llm = ChatOpenAI(model=config.OPENAI_MODEL, temperature=0)
    llm_with_structure = llm.with_structured_output(DiagnosisResult)
    
    alert = state['alert']
    log_result = state.get('log_analysis_result', {})
    dep_result = state.get('dependency_check_result', {})
    metrics = state.get('metrics_data', {})
    similar_cases = state.get('similar_cases', [])
    
    # 构造相似案例文本
    similar_cases_text = ""
    if similar_cases:
        similar_cases_text = "\n## 历史相似案例\n"
        for i, case in enumerate(similar_cases, 1):
            similar_cases_text += f"\n### 案例 {i} (相似度: {case.get('similarity_score', 0):.2f})\n"
            similar_cases_text += f"{case.get('content', '')}\n"
    
    prompt = f"""
你是故障诊断专家。请综合以下所有信息进行最终诊断。

## 告警信息
- 模型: {alert.get('model')}
- 错误率: {alert.get('error_rate')}
- 延迟: {alert.get('latency')}ms
- 时间: {alert.get('timestamp')}

## 监控指标
错误率: {metrics.get('error_rate', {})}
延迟: {metrics.get('latency', {})}
QPS: {metrics.get('qps', {})}

## 日志分析结果
摘要: {log_result.get('log_summary', 'N/A')}
错误模式: {log_result.get('error_patterns', [])}
关键发现: {log_result.get('key_findings', [])}
置信度: {log_result.get('confidence', 0)}

## 依赖检查结果
摘要: {dep_result.get('dependency_summary', 'N/A')}
异常服务: {dep_result.get('unhealthy_services', [])}
最近变更: {dep_result.get('recent_changes', [])}
关键发现: {dep_result.get('key_findings', [])}
置信度: {dep_result.get('confidence', 0)}

{similar_cases_text}

请综合分析并给出诊断结果。
"""
    
    # 使用结构化输出（自动返回 DiagnosisResult 对象）
    try:
        diagnosis = llm_with_structure.invoke([
            SystemMessage(content="你是一个专业的系统故障诊断专家。"),
            HumanMessage(content=prompt)
        ])
        
        state['diagnosis'] = diagnosis
        
        print(f"  ✓ 诊断完成 (置信度: {diagnosis.confidence:.2f})")
        
        if diagnosis.need_more_info:
            print(f"  ⚠️ 需要更多信息: {diagnosis.additional_info_needed}")
            state['replan_count'] = state.get('replan_count', 0) + 1
        
    except Exception as e:
        print(f"  ✗ 诊断失败: {e}")
        # 降级处理
        state['diagnosis'] = DiagnosisResult(
            root_cause="诊断失败",
            explanation=str(e),
            quick_fix=["请人工分析"],
            long_term_solution="N/A",
            confidence=0.0,
            need_more_info=False
        )
    
    return state


def route_by_confidence(state: CoordinatorState) -> str:
    """
    智能路由：根据置信度和重规划次数决定下一步
    使用 LangGraph 1.x 的条件边
    """
    diagnosis = state.get('diagnosis')
    
    if not diagnosis:
        return "generate_report"
    
    # 检查是否需要重新规划
    if diagnosis.need_more_info:
        replan_count = state.get('replan_count', 0)
        
        if replan_count >= config.MAX_REPLAN_ITERATIONS:
            print(f"\n  ⚠️ 达到最大重规划次数 {config.MAX_REPLAN_ITERATIONS}")
            return "check_confidence"
        
        print(f"\n  🔄 需要重新规划 (第 {replan_count} 次)")
        return "plan_and_execute"
    
    return "check_confidence"


def route_by_human_need(state: CoordinatorState) -> str:
    """
    路由：根据置信度决定是否需要人工介入
    """
    diagnosis = state.get('diagnosis')
    
    if not diagnosis:
        return "generate_report"
    
    if diagnosis.confidence < config.CONFIDENCE_THRESHOLD:
        print(f"\n  ⚠️ 置信度 {diagnosis.confidence:.2f} < {config.CONFIDENCE_THRESHOLD}，需要人工介入")
        state['need_human'] = True
        return "ask_human"
    
    return "generate_report"


def ask_human_node(state: CoordinatorState) -> CoordinatorState:
    """人工介入节点"""
    print("\n[协调器 - 人工介入]")
    
    diagnosis = state.get('diagnosis')
    if diagnosis:
        print(f"  初步诊断: {diagnosis.root_cause}")
        print(f"  置信度: {diagnosis.confidence:.2f}")
    
    state['need_human'] = True
    
    return state


def generate_report_node(state: CoordinatorState) -> CoordinatorState:
    """生成报告节点"""
    print("\n[协调器 - 生成报告]")
    
    alert = state['alert']
    diagnosis = state.get('diagnosis')
    log_result = state.get('log_analysis_result', {})
    dep_result = state.get('dependency_check_result', {})
    
    if not diagnosis:
        state['final_report'] = "诊断失败：无诊断结果"
        return state
    
    # 格式化快速修复步骤
    quick_fix_text = "\n".join([
        f"{i+1}. {step}" for i, step in enumerate(diagnosis.quick_fix)
    ])
    
    # 格式化日志分析
    log_findings = "\n".join([
        f"- {finding}" for finding in log_result.get('key_findings', [])
    ])
    
    # 格式化依赖检查
    dep_findings = "\n".join([
        f"- {finding}" for finding in dep_result.get('key_findings', [])
    ])
    
    report = f"""
# 故障诊断报告 (多 Agent 协作 - LangGraph 1.x)

## 告警信息
- **模型**: {alert['model']}
- **错误率**: {alert.get('error_rate', 'N/A')}
- **延迟**: {alert.get('latency', 'N/A')}ms
- **时间**: {alert.get('timestamp', 'N/A')}

## 根因分析
**{diagnosis.root_cause}**

## 详细说明
{diagnosis.explanation}

## 快速修复步骤
{quick_fix_text}

## 长期解决方案
{diagnosis.long_term_solution}

## 子 Agent 分析结果

### 日志分析 Agent (置信度: {log_result.get('confidence', 0):.2f})
{log_findings if log_findings else '无关键发现'}

### 依赖检查 Agent (置信度: {dep_result.get('confidence', 0):.2f})
{dep_findings if dep_findings else '无关键发现'}

## 诊断置信度
{diagnosis.confidence * 100:.1f}%

{'## ⚠️ 建议人工复核' if state.get('need_human', False) else ''}

---
*本报告由多 Agent 系统自动生成*
*生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
*推理策略: LangGraph 1.x (create_react_agent + 结构化输出)*
"""
    
    state['final_report'] = report
    
    # 保存诊断案例到向量库
    checkpoint_manager = get_checkpoint_manager()
    checkpoint_manager.save_diagnosis_case(
        alert=alert,
        diagnosis={
            "root_cause": diagnosis.root_cause,
            "explanation": diagnosis.explanation,
            "quick_fix": diagnosis.quick_fix,
            "confidence": diagnosis.confidence
        }
    )
    
    print("  ✓ 报告生成完成")
    
    return state


# ==================== 构建 Graph ====================

def create_coordinator_graph():
    """创建协调器 Agent 图（使用 LangGraph 1.x 新特性）"""
    workflow = StateGraph(CoordinatorState)
    
    # 添加节点
    workflow.add_node("plan_and_execute", plan_and_execute_node)
    workflow.add_node("diagnose", diagnose_with_structured_output_node)
    workflow.add_node("ask_human", ask_human_node)
    workflow.add_node("generate_report", generate_report_node)
    
    # 定义流程
    workflow.set_entry_point("plan_and_execute")
    workflow.add_edge("plan_and_execute", "diagnose")
    
    # 智能路由：根据诊断结果决定是否重新规划
    workflow.add_conditional_edges(
        "diagnose",
        route_by_confidence,
        {
            "plan_and_execute": "plan_and_execute",
            "check_confidence": "check_confidence"
        }
    )
    
    # 虚拟节点用于置信度检查
    workflow.add_node("check_confidence", lambda s: s)
    workflow.add_conditional_edges(
        "check_confidence",
        route_by_human_need,
        {
            "ask_human": "ask_human",
            "generate_report": "generate_report"
        }
    )
    
    workflow.add_edge("ask_human", "generate_report")
    workflow.add_edge("generate_report", END)
    
    return workflow.compile()


# ==================== 主函数 ====================

def diagnose_with_multi_agent(
    alert_data: Dict,
    thread_id: Optional[str] = None
) -> str:
    """
    使用多 Agent 系统诊断故障（LangGraph 1.x 版本）
    
    Args:
        alert_data: 告警数据
        thread_id: 对话线程 ID（用于持久化）
    
    Returns:
        诊断报告
    """
    print("=" * 60)
    print("多 Agent 故障诊断系统 (LangGraph 1.x)")
    print("=" * 60)
    
    # 生成线程 ID
    if thread_id is None:
        thread_id = f"diagnosis_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    # 创建图
    graph = create_coordinator_graph()
    
    # 初始状态
    initial_state = {
        "alert": alert_data,
        "thread_id": thread_id,
        "messages": [],  # MessagesState 需要
        "log_analysis_result": None,
        "dependency_check_result": None,
        "metrics_data": None,
        "similar_cases": [],
        "executed_steps": [],
        "replan_count": 0,
        "diagnosis": None,
        "need_human": False,
        "final_report": ""
    }
    
    # 执行图
    result = graph.invoke(initial_state)
    
    print("\n" + "=" * 60)
    print("诊断完成")
    print("=" * 60)
    print(f"线程 ID: {thread_id}")
    
    return result['final_report']
            "step": 2,
            "description": "获取监控指标",
            "action": "get_all_metrics",
            "parallel_group": 1
        }},
        {{
            "step": 3,
            "description": "日志深度分析",
            "action": "log_analysis_agent",
            "parallel_group": 2
        }},
        {{
            "step": 4,
            "description": "依赖服务检查",
            "action": "dependency_check_agent",
            "parallel_group": 2
        }},
        {{
            "step": 5,
            "description": "综合诊断",
            "action": "final_diagnosis",
            "parallel_group": 3
        }}
    ]
}}

parallel_group 相同的步骤可以并行执行。
"""
    
    response = llm.invoke([HumanMessage(content=prompt)])
    
    try:
        result = json.loads(response.content)
        state['plan'] = result['plan']
        
        print(f"  ✓ 计划制定完成，共 {len(state['plan'])} 个步骤")
        for step in state['plan']:
            print(f"    Step {step['step']}: {step['description']}")
    
    except json.JSONDecodeError as e:
        print(f"  ✗ JSON 解析失败: {e}")
        # 使用默认计划
        state['plan'] = get_default_plan()
    
    return state


def execute_node(state: CoordinatorState) -> CoordinatorState:
    """
    执行节点：并行执行计划（Plan-and-Execute 的 Execute 阶段）
    """
    print("\n[协调器 - 执行阶段]")
    
    plan = state['plan']
    alert = state['alert']
    checkpoint_manager = get_checkpoint_manager()
    
    # 按 parallel_group 分组执行
    groups = {}
    for step in plan:
        group = step.get('parallel_group', step['step'])
        if group not in groups:
            groups[group] = []
        groups[group].append(step)
    
    executed_steps = state.get('executed_steps', [])
    
    # 按组执行
    for group_id in sorted(groups.keys()):
        group_steps = groups[group_id]
        print(f"\n  执行组 {group_id} ({len(group_steps)} 个步骤)...")
        
        for step in group_steps:
            action = step['action']
            
            # 跳过已执行的步骤
            if action in executed_steps:
                print(f"    ⊙ Step {step['step']}: {step['description']} (已执行)")
                continue
            
            print(f"    → Step {step['step']}: {step['description']}")
            
            try:
                # 执行不同的动作
                if action == "search_similar_cases":
                    state['similar_cases'] = checkpoint_manager.search_similar_cases(
                        alert, k=3
                    )
                    print(f"      找到 {len(state['similar_cases'])} 个相似案例")
                
                elif action == "get_all_metrics":
                    from tools.metric_tools import get_all_metrics
                    state['metrics_data'] = get_all_metrics.invoke({
                        "model_name": alert['model'],
                        "time_window": config.TIME_WINDOW
                    })
                    print(f"      获取指标完成")
                
                elif action == "log_analysis_agent":
                    state['log_analysis_result'] = analyze_logs(
                        model_name=alert['model'],
                        time_window=config.TIME_WINDOW,
                        alert_context=alert
                    )
                    print(f"      日志分析完成 (置信度: {state['log_analysis_result']['confidence']:.2f})")
                
                elif action == "dependency_check_agent":
                    state['dependency_check_result'] = check_dependencies(
                        alert_context=alert
                    )
                    print(f"      依赖检查完成 (置信度: {state['dependency_check_result']['confidence']:.2f})")
                
                elif action == "final_diagnosis":
                    # 在 diagnose_node 中处理
                    pass
                
                executed_steps.append(action)
                print(f"      ✓ 完成")
            
            except Exception as e:
                print(f"      ✗ 失败: {e}")
    
    state['executed_steps'] = executed_steps
    
    return state


def diagnose_node(state: CoordinatorState) -> CoordinatorState:
    """
    诊断节点：综合所有信息进行最终诊断（ReAct 的推理阶段）
    """
    print("\n[协调器 - 诊断阶段]")
    
    llm = ChatOpenAI(model=config.OPENAI_MODEL, temperature=0)
    
    alert = state['alert']
    log_result = state.get('log_analysis_result', {})
    dep_result = state.get('dependency_check_result', {})
    metrics = state.get('metrics_data', {})
    similar_cases = state.get('similar_cases', [])
    
    # 构造相似案例文本
    similar_cases_text = ""
    if similar_cases:
        similar_cases_text = "## 历史相似案例\n"
        for i, case in enumerate(similar_cases, 1):
            similar_cases_text += f"\n### 案例 {i} (相似度: {case.get('similarity_score', 0):.2f})\n"
            similar_cases_text += f"{case.get('content', '')}\n"
    
    prompt = f"""
你是故障诊断专家。请综合以下所有信息进行最终诊断。

## 告警信息
- 模型: {alert.get('model')}
- 错误率: {alert.get('error_rate')}
- 延迟: {alert.get('latency')}ms
- 时间: {alert.get('timestamp')}

## 监控指标
{json.dumps(metrics, ensure_ascii=False, indent=2)}

## 日志分析结果
{json.dumps(log_result, ensure_ascii=False, indent=2)}

## 依赖检查结果
{json.dumps(dep_result, ensure_ascii=False, indent=2)}

{similar_cases_text}

请综合分析：
1. 根因是什么？（最可能的原因）
2. 为什么会导致当前症状？（详细说明因果关系）
3. 如何快速恢复？（具体的操作步骤）
4. 如何预防？（长期解决方案）
5. 置信度（0-1）
6. 是否需要收集更多信息？

输出 JSON 格式：
{{
    "root_cause": "根因描述",
    "explanation": "详细说明",
    "quick_fix": ["步骤1", "步骤2", "步骤3"],
    "long_term_solution": "长期解决方案",
    "confidence": 0.85,
    "need_more_info": false,
    "additional_info_needed": []
}}
"""
    
    response = llm.invoke([
        SystemMessage(content="你是一个专业的系统故障诊断专家。"),
        HumanMessage(content=prompt)
    ])
    
    try:
        content = response.content.strip()
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()
        
        result = json.loads(content)
        
        state['root_cause'] = result['root_cause']
        state['explanation'] = result['explanation']
        state['quick_fix'] = result['quick_fix']
        state['long_term_solution'] = result['long_term_solution']
        state['confidence'] = result['confidence']
        state['need_replan'] = result.get('need_more_info', False)
        
        print(f"  ✓ 诊断完成 (置信度: {state['confidence']:.2f})")
        
        if state['need_replan']:
            print(f"  ⚠️ 需要更多信息: {result.get('additional_info_needed', [])}")
    
    except json.JSONDecodeError as e:
        print(f"  ✗ JSON 解析失败: {e}")
        state['root_cause'] = "诊断失败"
        state['explanation'] = response.content
        state['quick_fix'] = ["请人工分析"]
        state['long_term_solution'] = "N/A"
        state['confidence'] = 0.0
        state['need_replan'] = False
    
    return state


def should_replan(state: CoordinatorState) -> Literal["plan", "check_confidence"]:
    """决策：是否需要重新规划"""
    if state.get('need_replan', False):
        replan_count = state.get('replan_count', 0)
        
        if replan_count >= config.MAX_REPLAN_ITERATIONS:
            print(f"\n  ⚠️ 达到最大重规划次数 {config.MAX_REPLAN_ITERATIONS}")
            return "check_confidence"
        
        state['replan_count'] = replan_count + 1
        return "plan"
    
    return "check_confidence"


def should_ask_human(state: CoordinatorState) -> Literal["ask_human", "generate_report"]:
    """决策：是否需要人工介入"""
    confidence = state.get('confidence', 0.0)
    
    if confidence < config.CONFIDENCE_THRESHOLD:
        print(f"\n  ⚠️ 置信度 {confidence:.2f} < {config.CONFIDENCE_THRESHOLD}，需要人工介入")
        return "ask_human"
    
    return "generate_report"


def ask_human_node(state: CoordinatorState) -> CoordinatorState:
    """人工介入节点"""
    print("\n[协调器 - 人工介入]")
    print(f"  初步诊断: {state['root_cause']}")
    print(f"  置信度: {state['confidence']:.2f}")
    
    state['need_human'] = True
    
    return state


def generate_report_node(state: CoordinatorState) -> CoordinatorState:
    """生成报告节点"""
    print("\n[协调器 - 生成报告]")
    
    alert = state['alert']
    log_result = state.get('log_analysis_result', {})
    dep_result = state.get('dependency_check_result', {})
    
    # 格式化快速修复步骤
    quick_fix_text = "\n".join([
        f"{i+1}. {step}" for i, step in enumerate(state['quick_fix'])
    ])
    
    # 格式化日志分析
    log_findings = "\n".join([
        f"- {finding}" for finding in log_result.get('key_findings', [])
    ])
    
    # 格式化依赖检查
    dep_findings = "\n".join([
        f"- {finding}" for finding in dep_result.get('key_findings', [])
    ])
    
    report = f"""
# 故障诊断报告 (多 Agent 协作)

## 告警信息
- **模型**: {alert['model']}
- **错误率**: {alert.get('error_rate', 'N/A')}
- **延迟**: {alert.get('latency', 'N/A')}ms
- **时间**: {alert.get('timestamp', 'N/A')}

## 根因分析
**{state['root_cause']}**

## 详细说明
{state['explanation']}

## 快速修复步骤
{quick_fix_text}

## 长期解决方案
{state['long_term_solution']}

## 子 Agent 分析结果

### 日志分析 Agent (置信度: {log_result.get('confidence', 0):.2f})
{log_findings if log_findings else '无关键发现'}

### 依赖检查 Agent (置信度: {dep_result.get('confidence', 0):.2f})
{dep_findings if dep_findings else '无关键发现'}

## 诊断置信度
{state['confidence'] * 100:.1f}%

{'## ⚠️ 建议人工复核' if state.get('need_human', False) else ''}

---
*本报告由多 Agent 系统自动生成*
*生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
*推理策略: 混合策略 (Plan-and-Execute + ReAct)*
"""
    
    state['final_report'] = report
    state['diagnosis_complete'] = True
    
    # 保存诊断案例到向量库
    checkpoint_manager = get_checkpoint_manager()
    checkpoint_manager.save_diagnosis_case(
        alert=alert,
        diagnosis={
            "root_cause": state['root_cause'],
            "explanation": state['explanation'],
            "quick_fix": state['quick_fix'],
            "confidence": state['confidence']
        }
    )
    
    print("  ✓ 报告生成完成")
    
    return state


# ==================== 构建 Graph ====================

def create_coordinator_graph():
    """创建协调器 Agent 图（混合推理策略）"""
    workflow = StateGraph(CoordinatorState)
    
    # 添加节点
    workflow.add_node("plan", plan_node)
    workflow.add_node("execute", execute_node)
    workflow.add_node("diagnose", diagnose_node)
    workflow.add_node("ask_human", ask_human_node)
    workflow.add_node("generate_report", generate_report_node)
    
    # 定义流程
    workflow.set_entry_point("plan")
    workflow.add_edge("plan", "execute")
    workflow.add_edge("execute", "diagnose")
    
    # 条件边：是否需要重新规划
    workflow.add_conditional_edges(
        "diagnose",
        should_replan,
        {
            "plan": "plan",
            "check_confidence": "check_confidence"
        }
    )
    
    # 虚拟节点用于置信度检查
    workflow.add_node("check_confidence", lambda s: s)
    workflow.add_conditional_edges(
        "check_confidence",
        should_ask_human,
        {
            "ask_human": "ask_human",
            "generate_report": "generate_report"
        }
    )
    
    workflow.add_edge("ask_human", "generate_report")
    workflow.add_edge("generate_report", END)
    
    return workflow.compile()


# ==================== 辅助函数 ====================

def get_default_plan() -> List[Dict]:
    """默认诊断计划"""
    return [
        {
            "step": 1,
            "description": "搜索历史相似案例",
            "action": "search_similar_cases",
            "parallel_group": 1
        },
        {
            "step": 2,
            "description": "获取监控指标",
            "action": "get_all_metrics",
            "parallel_group": 1
        },
        {
            "step": 3,
            "description": "日志深度分析",
            "action": "log_analysis_agent",
            "parallel_group": 2
        },
        {
            "step": 4,
            "description": "依赖服务检查",
            "action": "dependency_check_agent",
            "parallel_group": 2
        },
        {
            "step": 5,
            "description": "综合诊断",
            "action": "final_diagnosis",
            "parallel_group": 3
        }
    ]


# ==================== 主函数 ====================

def diagnose_with_multi_agent(
    alert_data: Dict,
    thread_id: Optional[str] = None
) -> str:
    """
    使用多 Agent 系统诊断故障
    
    Args:
        alert_data: 告警数据
        thread_id: 对话线程 ID（用于持久化）
    
    Returns:
        诊断报告
    """
    print("=" * 60)
    print("多 Agent 故障诊断系统 (混合推理策略)")
    print("=" * 60)
    
    # 生成线程 ID
    if thread_id is None:
        thread_id = f"diagnosis_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    # 创建图（带持久化）
    checkpoint_manager = get_checkpoint_manager()
    graph = create_coordinator_graph()
    
    # 配置检查点
    config_dict = {
        "configurable": {
            "thread_id": thread_id
        }
    }
    
    # 初始状态
    initial_state = {
        "alert": alert_data,
        "thread_id": thread_id,
        "log_analysis_result": None,
        "dependency_check_result": None,
        "metrics_data": None,
        "similar_cases": [],
        "plan": [],
        "executed_steps": [],
        "need_replan": False,
        "replan_count": 0,
        "root_cause": "",
        "explanation": "",
        "quick_fix": [],
        "long_term_solution": "",
        "confidence": 0.0,
        "need_human": False,
        "final_report": "",
        "diagnosis_complete": False
    }
    
    # 执行图（带检查点）
    result = graph.invoke(initial_state, config=config_dict)
    
    print("\n" + "=" * 60)
    print("诊断完成")
    print("=" * 60)
    print(f"线程 ID: {thread_id}")
    
    return result['final_report']
