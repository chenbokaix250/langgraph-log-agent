"""
子Agent基类和具体实现
"""
from pathlib import Path
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from langchain_core.messages import SystemMessage, HumanMessage

from state import LogAnalysisState
from tools import truncate_content, extract_text_from_response


class BaseAnalyzerAgent(ABC):
    """分析Agent基类"""

    def __init__(self, llm, agent_type: str):
        self.llm = llm
        self.agent_type = agent_type
        self.prompt = self._load_prompt()

    def _load_prompt(self) -> str:
        """加载提示词"""
        prompt_path = Path(__file__).parent.parent / "prompts" / f"{self.agent_type}.md"
        if prompt_path.exists():
            return prompt_path.read_text(encoding='utf-8')
        return self._default_prompt()

    @abstractmethod
    def _default_prompt(self) -> str:
        """默认提示词"""
        pass

    def analyze(self, state: LogAnalysisState) -> Dict[str, Any]:
        """
        执行分析

        Args:
            state: 当前状态

        Returns:
            分析结果
        """
        # 1. 检查是否被派发任务
        dispatch_plan = state.get('dispatch_plan', [])
        my_tasks = [t for t in dispatch_plan if t['agent'] == f'{self.agent_type}_analyzer']

        if not my_tasks:
            return self._empty_result()

        # 2. 合分配发的所有片段
        snippets = []
        focuses = []
        for task in my_tasks:
            if task.get('snippet'):
                snippets.append(task['snippet'])
            if task.get('focus'):
                focuses.append(task['focus'])

        combined_snippet = '\n\n---\n\n'.join(snippets)
        combined_focus = '; '.join(focuses)

        # 3. 截断过长的片段
        combined_snippet = truncate_content(combined_snippet, 5000)

        # 4. 构建消息
        messages = [
            SystemMessage(content=self.prompt),
            HumanMessage(content=self._build_user_message(state, combined_snippet, combined_focus))
        ]

        # 5. 调用LLM分析
        response = self.llm.invoke(messages)

        # 6. 提取文本内容（处理百炼特殊格式）
        result_text = extract_text_from_response(response.content)

        # 7. 返回结果
        return {
            f'{self.agent_type}_result': result_text,
            'analysis_history': [f'{self.agent_type}_analyzer完成分析']
        }

    def _build_user_message(
        self,
        state: LogAnalysisState,
        snippet: str,
        focus: str
    ) -> str:
        """构建分析消息"""
        return f"""
## 原始问题
{state['question']}

## 初步分析
{state.get('initial_analysis', '暂无初步分析')}

## 分配的日志片段
{snippet}

## 分析重点
{focus}

## 请分析
请根据你的专业领域，深入分析以上日志片段，给出详细分析结论。
"""

    def _empty_result(self) -> Dict[str, Any]:
        """空结果"""
        return {
            f'{self.agent_type}_result': None,
            'analysis_history': []
        }


class ErrorAnalyzer(BaseAnalyzerAgent):
    """错误分析Agent"""

    def __init__(self, llm):
        super().__init__(llm, 'error')

    def _default_prompt(self) -> str:
        return """你是错误日志分析专家。
分析错误类型、根因、影响范围，给出解决建议。
输出格式：
## 错误概览
## 根因分析
## 影响评估
## 解决建议"""


class PerformanceAnalyzer(BaseAnalyzerAgent):
    """性能分析Agent"""

    def __init__(self, llm):
        super().__init__(llm, 'performance')

    def _default_prompt(self) -> str:
        return """你是性能分析专家。
分析性能瓶颈、响应时间、资源使用，给出优化建议。
输出格式：
## 性能概览
## 瓶颈分析
## 优化建议"""


class SecurityAnalyzer(BaseAnalyzerAgent):
    """安全分析Agent"""

    def __init__(self, llm):
        super().__init__(llm, 'security')

    def _default_prompt(self) -> str:
        return """你是安全分析专家。
识别安全威胁、异常访问、潜在攻击，给出处置建议。
输出格式：
## 安全评估
## 威胁识别
## 处置建议"""


class BusinessAnalyzer(BaseAnalyzerAgent):
    """业务分析Agent"""

    def __init__(self, llm):
        super().__init__(llm, 'business')

    def _default_prompt(self) -> str:
        return """你是业务分析专家。
从业务角度分析流程问题、数据异常、用户影响。
输出格式：
## 业务概览
## 问题分析
## 建议措施"""


def create_analyzer_nodes(llm):
    """创建所有分析Agent节点"""
    error_agent = ErrorAnalyzer(llm)
    performance_agent = PerformanceAnalyzer(llm)
    security_agent = SecurityAnalyzer(llm)
    business_agent = BusinessAnalyzer(llm)

    def error_analyzer_node(state: LogAnalysisState):
        return error_agent.analyze(state)

    def performance_analyzer_node(state: LogAnalysisState):
        return performance_agent.analyze(state)

    def security_analyzer_node(state: LogAnalysisState):
        return security_agent.analyze(state)

    def business_analyzer_node(state: LogAnalysisState):
        return business_agent.analyze(state)

    return {
        'error_analyzer': error_analyzer_node,
        'performance_analyzer': performance_analyzer_node,
        'security_analyzer': security_analyzer_node,
        'business_analyzer': business_analyzer_node
    }