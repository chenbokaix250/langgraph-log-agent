"""
日志分析多Agent系统 - 状态定义
"""
from typing import TypedDict, List, Optional, Annotated
import operator


class DispatchTask(TypedDict):
    """派发任务"""
    agent: str           # 目标Agent名称
    snippet: str         # 相关日志片段
    focus: str           # 分析重点


class LogAnalysisState(TypedDict):
    """日志分析工作流状态"""

    # ========== 输入 ==========
    log_content: str                    # 原始日志内容
    question: str                       # 用户问题

    # ========== Skill参考 ==========
    skill_references: Optional[List[dict]]  # 相似案例参考

    # ========== Supervisor 阶段 ==========
    initial_analysis: str               # 初步分析结果
    dispatch_plan: List[DispatchTask]   # 派发计划
    relevant_snippets: List[str]        # 提取的关键片段

    # ========== 子Agent结果 ==========
    error_result: Optional[str]         # 错误分析结果
    performance_result: Optional[str]   # 性能分析结果
    security_result: Optional[str]      # 安全分析结果
    business_result: Optional[str]      # 业务分析结果

    # ========== 输出 ==========
    final_conclusion: str              # 最终结论
    knowledge_id: Optional[str]        # 知识库保存ID

    # ========== 元数据 ==========
    analysis_history: Annotated[List[str], operator.add]  # 分析历史记录