"""
Supervisor Agent - 主控Agent
"""
from pathlib import Path
from langchain_core.messages import SystemMessage, HumanMessage
from typing import Dict, Any

from state import LogAnalysisState, DispatchTask
from tools import (
    summarize_log_stats,
    truncate_content,
    parse_dispatch_plan,
    extract_analysis_text,
    extract_text_from_response
)


class SupervisorAgent:
    """日志分析主管Agent"""

    def __init__(self, llm):
        self.llm = llm
        self.prompt = self._load_prompt()

    def _load_prompt(self) -> str:
        """加载提示词"""
        prompt_path = Path(__file__).parent.parent / "prompts" / "supervisor.md"
        if prompt_path.exists():
            return prompt_path.read_text(encoding='utf-8')
        return self._default_prompt()

    def _default_prompt(self) -> str:
        """默认提示词"""
        return """你是日志分析主管，负责：
1. 理解用户问题意图
2. 提取关键日志片段
3. 决定调用哪些专业Agent
4. 汇总结论

可用Agent：error_analyzer, performance_analyzer, security_analyzer, business_analyzer

输出JSON格式的派发计划。"""

    def analyze(self, state: LogAnalysisState) -> Dict[str, Any]:
        """
        分析日志并制定派发计划

        Args:
            state: 当前状态

        Returns:
            更新后的状态字段
        """
        # 1. 统计日志基本信息
        stats = summarize_log_stats(state['log_content'])

        # 2. 截断过长的日志
        truncated_log = truncate_content(state['log_content'], max_length=15000)

        # 3. 构建提示
        messages = [
            SystemMessage(content=self.prompt),
            HumanMessage(content=self._build_user_message(state, stats, truncated_log))
        ]

        # 4. 调用LLM
        response = self.llm.invoke(messages)

        # 5. 解析响应（处理百炼特殊格式）
        response_text = extract_text_from_response(response.content)
        dispatch_plan = parse_dispatch_plan(response.content)
        initial_analysis = extract_analysis_text(response.content)

        # 6. 确保dispatch_plan格式正确
        normalized_plan = self._normalize_plan(dispatch_plan, state['log_content'])

        return {
            "initial_analysis": initial_analysis,
            "dispatch_plan": normalized_plan,
            "relevant_snippets": [p.get('snippet', '') for p in normalized_plan],
            "analysis_history": ["Supervisor完成初步分析和派发规划"]
        }

    def _build_user_message(
        self,
        state: LogAnalysisState,
        stats: Dict,
        truncated_log: str
    ) -> str:
        """构建用户消息"""
        return f"""
## 用户问题
{state['question']}

## 日志统计信息
- 时间范围: {stats['time_range'][0]} ~ {stats['time_range'][1]}
- 总行数: {stats['total_lines']}
- 错误数: {stats['error_count']}
- 警告数: {stats['warning_count']}
- 涉及服务: {', '.join(stats['services']) if stats['services'] else '未识别'}

## 日志内容
{truncated_log}

## 任务
请分析以上日志和问题，给出：
1. 初步分析结论
2. 需要调用哪些Agent（格式：json）
3. 给每个Agent传递哪些日志片段和分析重点
"""

    def _normalize_plan(
        self,
        plan: list,
        log_content: str
    ) -> list[DispatchTask]:
        """标准化派发计划格式"""
        normalized = []

        for task in plan:
            agent = task.get('agent', '')
            snippet = task.get('snippet', '')
            focus = task.get('focus', '')

            # 确保agent名称正确
            if not agent.endswith('_analyzer'):
                agent = f"{agent}_analyzer"

            # 如果没有片段，提取相关内容
            if not snippet:
                snippet = self._extract_relevant_snippet(log_content, agent)

            # 确保focus存在
            if not focus:
                focus = self._get_default_focus(agent)

            normalized.append(DispatchTask(
                agent=agent,
                snippet=truncate_content(snippet, 3000),
                focus=focus
            ))

        return normalized if normalized else self._default_plan(log_content)

    def _extract_relevant_snippet(self, log_content: str, agent: str) -> str:
        """根据Agent类型提取相关片段"""
        from tools import extract_log_snippets

        agent_keywords = {
            'error_analyzer': ['ERROR', 'Exception', 'FATAL', '失败', '崩溃'],
            'performance_analyzer': ['timeout', 'slow', '延迟', '耗时', 'ms'],
            'security_analyzer': ['auth', 'login', 'permission', 'security', '攻击'],
            'business_analyzer': ['order', 'payment', '用户', '业务', '交易']
        }

        keywords = agent_keywords.get(agent, ['ERROR', 'WARN'])
        snippets = extract_log_snippets(log_content, keywords, context_lines=10)

        return '\n\n'.join(snippets[:3]) if snippets else log_content[:3000]

    def _get_default_focus(self, agent: str) -> str:
        """获取默认分析重点"""
        focuses = {
            'error_analyzer': '分析错误类型、根因和影响范围',
            'performance_analyzer': '分析性能瓶颈和优化方向',
            'security_analyzer': '识别安全威胁和风险',
            'business_analyzer': '分析业务流程和数据异常'
        }
        return focuses.get(agent, '通用分析')

    def _default_plan(self, log_content: str) -> list[DispatchTask]:
        """默认派发计划"""
        return [DispatchTask(
            agent='error_analyzer',
            snippet=truncate_content(log_content, 3000),
            focus='分析日志中的错误和异常'
        )]

    def summarize(
        self,
        state: LogAnalysisState
    ) -> Dict[str, Any]:
        """
        汇总所有子Agent的分析结果

        Args:
            state: 包含所有分析结果的状态

        Returns:
            最终结论
        """
        from tools import create_summary_prompt

        # 构建汇总提示
        summary_prompt = create_summary_prompt(
            question=state['question'],
            initial_analysis=state.get('initial_analysis', ''),
            agent_results={
                'error_analyzer': state.get('error_result'),
                'performance_analyzer': state.get('performance_result'),
                'security_analyzer': state.get('security_result'),
                'business_analyzer': state.get('business_result')
            }
        )

        messages = [
            SystemMessage(content=self.prompt),
            HumanMessage(content=summary_prompt)
        ]

        response = self.llm.invoke(messages)

        # 提取文本内容（处理百炼特殊格式）
        final_conclusion = extract_text_from_response(response.content)

        return {
            "final_conclusion": final_conclusion,
            "analysis_history": ["Supervisor完成结论汇总"]
        }


def create_supervisor_node(llm):
    """创建Supervisor节点函数"""
    agent = SupervisorAgent(llm)

    def supervisor_analyze_node(state: LogAnalysisState):
        return agent.analyze(state)

    def supervisor_summary_node(state: LogAnalysisState):
        return agent.summarize(state)

    return supervisor_analyze_node, supervisor_summary_node