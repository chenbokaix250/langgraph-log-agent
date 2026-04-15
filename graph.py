"""
LangGraph工作流定义（集成知识库）
"""
from typing import List, Dict, Any
from langgraph.graph import StateGraph, END

from state import LogAnalysisState
from agents import create_supervisor_node, create_analyzer_nodes
from knowledge import get_knowledge_base, get_skill_generator


def route_to_analyzers(state: LogAnalysisState) -> List[str]:
    """
    根据派发计划路由到相应的分析Agent

    Args:
        state: 当前状态

    Returns:
        需要调用的Agent列表
    """
    dispatch_plan = state.get('dispatch_plan', [])

    # 提取需要调用的Agent
    agents_to_call = []
    for task in dispatch_plan:
        agent = task.get('agent', '')
        if agent and agent not in agents_to_call:
            agents_to_call.append(agent)

    # 如果没有派发计划，默认调用错误分析
    if not agents_to_call:
        agents_to_call = ['error_analyzer']

    return agents_to_call


def knowledge_save_node(state: LogAnalysisState) -> Dict[str, Any]:
    """
    将分析结果保存到知识库

    Args:
        state: 包含完整分析结果的状态

    Returns:
        更新的状态字段
    """
    kb = get_knowledge_base()

    # 提取日志类型（根据派发计划判断）
    log_type = "mixed"
    dispatch_plan = state.get('dispatch_plan', [])
    if dispatch_plan:
        agents = [t.get('agent', '') for t in dispatch_plan]
        if 'error_analyzer' in agents:
            log_type = "error"
        elif 'performance_analyzer' in agents:
            log_type = "performance"
        elif 'security_analyzer' in agents:
            log_type = "security"
        elif 'business_analyzer' in agents:
            log_type = "business"

    # 提取标签
    tags = []
    for key in ['error_result', 'performance_result', 'security_result', 'business_result']:
        if state.get(key):
            tags.append(key.replace('_result', ''))

    # 保存到知识库
    knowledge_id = kb.add_knowledge(
        analysis_result={
            'initial_analysis': state.get('initial_analysis', ''),
            'error_result': state.get('error_result'),
            'performance_result': state.get('performance_result'),
            'security_result': state.get('security_result'),
            'business_result': state.get('business_result'),
            'final_conclusion': state.get('final_conclusion', '')
        },
        question=state['question'],
        log_type=log_type,
        tags=tags
    )

    return {
        'knowledge_id': knowledge_id,
        'analysis_history': [f"分析结果已保存到知识库: {knowledge_id}"]
    }


def skill_check_node(state: LogAnalysisState) -> Dict[str, Any]:
    """
    检查是否有相关Skill可参考

    Args:
        state: 当前状态

    Returns:
        更新的状态字段
    """
    kb = get_knowledge_base()

    # 根据问题搜索相似案例
    similar_cases = kb.search_similar(
        query=state['question'],
        n_results=3
    )

    if similar_cases:
        # 提取参考信息
        references = []
        for case in similar_cases:
            metadata = case.get('metadata', {})
            references.append({
                'id': case['id'],
                'error_type': metadata.get('error_type', ''),
                'root_cause': metadata.get('root_cause', '')[:100] if metadata.get('root_cause') else '',
                'distance': case.get('distance')
            })

        return {
            'skill_references': references,
            'analysis_history': [f"找到{len(similar_cases)}个相似案例可参考"]
        }

    return {
        'skill_references': [],
        'analysis_history': ["无相似案例参考"]
    }


def build_log_analysis_graph(llm):
    """
    构建日志分析多Agent工作流图（集成知识库）

    Args:
        llm: LangChain LLM实例

    Returns:
        编译后的工作流图
    """
    # 创建状态图
    workflow = StateGraph(LogAnalysisState)

    # 创建节点函数
    supervisor_analyze, supervisor_summary = create_supervisor_node(llm)
    analyzer_nodes = create_analyzer_nodes(llm)

    # 添加节点
    workflow.add_node("skill_check", skill_check_node)  # 新增：Skill检查
    workflow.add_node("supervisor_analyze", supervisor_analyze)
    workflow.add_node("error_analyzer", analyzer_nodes['error_analyzer'])
    workflow.add_node("performance_analyzer", analyzer_nodes['performance_analyzer'])
    workflow.add_node("security_analyzer", analyzer_nodes['security_analyzer'])
    workflow.add_node("business_analyzer", analyzer_nodes['business_analyzer'])
    workflow.add_node("supervisor_summary", supervisor_summary)
    workflow.add_node("knowledge_save", knowledge_save_node)  # 新增：知识保存

    # 设置入口点：先检查是否有相关Skill
    workflow.set_entry_point("skill_check")

    # skill_check -> supervisor_analyze
    workflow.add_edge("skill_check", "supervisor_analyze")

    # 添加条件边：从supervisor_analyze根据派发计划路由到各分析器
    workflow.add_conditional_edges(
        "supervisor_analyze",
        route_to_analyzers,
        {
            "error_analyzer": "error_analyzer",
            "performance_analyzer": "performance_analyzer",
            "security_analyzer": "security_analyzer",
            "business_analyzer": "business_analyzer",
            "supervisor_summary": "supervisor_summary"
        }
    )

    # 所有分析器完成后都路由到汇总节点
    workflow.add_edge("error_analyzer", "supervisor_summary")
    workflow.add_edge("performance_analyzer", "supervisor_summary")
    workflow.add_edge("security_analyzer", "supervisor_summary")
    workflow.add_edge("business_analyzer", "supervisor_summary")

    # 汇总完成后保存到知识库
    workflow.add_edge("supervisor_summary", "knowledge_save")

    # 知识保存后结束
    workflow.add_edge("knowledge_save", END)

    # 编译图
    return workflow.compile()


def build_parallel_graph(llm):
    """
    构建支持并行执行的工作流图（使用fan-out/fan-in模式）

    注意：LangGraph会自动并行执行没有依赖关系的节点
    """
    # 基本结构和build_log_analysis_graph相同
    # LangGraph在执行条件边返回多个目标时会自动并行
    return build_log_analysis_graph(llm)


# 可选：带状态持久化的版本
def build_graph_with_checkpointer(llm, checkpointer):
    """
    构建带状态持久化的工作流图

    Args:
        llm: LangChain LLM实例
        checkpointer: LangGraph checkpointer实例

    Returns:
        编译后的工作流图（支持持久化）
    """
    workflow = build_log_analysis_graph(llm)
    return workflow.compile(checkpointer=checkpointer)


# 可选：带人机协作的版本
def build_graph_with_human_review(llm, human_review_node):
    """
    构建带人机协作的工作流图

    在supervisor_analyze后添加人工审核节点
    """
    workflow = StateGraph(LogAnalysisState)

    supervisor_analyze, supervisor_summary = create_supervisor_node(llm)
    analyzer_nodes = create_analyzer_nodes(llm)

    # 添加节点
    workflow.add_node("supervisor_analyze", supervisor_analyze)
    workflow.add_node("human_review", human_review_node)  # 人工审核节点
    workflow.add_node("error_analyzer", analyzer_nodes['error_analyzer'])
    workflow.add_node("performance_analyzer", analyzer_nodes['performance_analyzer'])
    workflow.add_node("security_analyzer", analyzer_nodes['security_analyzer'])
    workflow.add_node("business_analyzer", analyzer_nodes['business_analyzer'])
    workflow.add_node("supervisor_summary", supervisor_summary)

    # 修改边：在派发前插入人工审核
    workflow.set_entry_point("supervisor_analyze")
    workflow.add_edge("supervisor_analyze", "human_review")

    workflow.add_conditional_edges(
        "human_review",
        route_to_analyzers,
        {
            "error_analyzer": "error_analyzer",
            "performance_analyzer": "performance_analyzer",
            "security_analyzer": "security_analyzer",
            "business_analyzer": "business_analyzer"
        }
    )

    workflow.add_edge("error_analyzer", "supervisor_summary")
    workflow.add_edge("performance_analyzer", "supervisor_summary")
    workflow.add_edge("security_analyzer", "supervisor_summary")
    workflow.add_edge("business_analyzer", "supervisor_summary")
    workflow.add_edge("supervisor_summary", END)

    return workflow.compile()