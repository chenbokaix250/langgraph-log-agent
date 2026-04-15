"""
LLM 辅助工具
"""
import json
import re
from typing import List, Dict, Any, Optional, Union


def extract_text_from_response(response: Union[str, list]) -> str:
    """
    从LLM响应中提取文本内容
    处理百炼返回的特殊格式: [{'type': 'thinking', ...}, {'type': 'text', 'text': '...'}]
    """
    if isinstance(response, str):
        return response

    if isinstance(response, list):
        # 从列表中提取text类型的内容
        text_parts = []
        for item in response:
            if isinstance(item, dict):
                if item.get('type') == 'text':
                    text_parts.append(item.get('text', ''))
                # 也处理thinking内容（可选）
                elif item.get('type') == 'thinking':
                    # thinking内容通常不需要展示给用户
                    pass
        return '\n'.join(text_parts) if text_parts else str(response)

    return str(response)


def parse_dispatch_plan(response: Union[str, list]) -> List[Dict]:
    """
    从LLM响应中解析派发计划
    """
    # 先提取文本内容
    response_text = extract_text_from_response(response)

    # 尝试提取JSON
    json_patterns = [
        r'```json\s*(.+?)\s*```',
        r'```\s*(.+?)\s*```',
        r'\{[\s\S]*"dispatch_plan"[\s\S]*\}',
    ]

    for pattern in json_patterns:
        match = re.search(pattern, response_text, re.DOTALL)
        if match:
            try:
                json_str = match.group(1) if '```' in pattern else match.group(0)
                data = json.loads(json_str)
                if isinstance(data, dict) and 'dispatch_plan' in data:
                    return data['dispatch_plan']
                elif isinstance(data, list):
                    return data
            except json.JSONDecodeError:
                continue

    # 如果无法解析JSON，尝试从文本中提取
    return extract_plan_from_text(response_text)


def extract_plan_from_text(response: str) -> List[Dict]:
    """
    从非结构化文本中提取派发计划
    """
    plan = []

    # 关键词映射
    agent_keywords = {
        'error': ['error', '错误', '异常', 'exception', 'crash', '崩溃'],
        'performance': ['performance', '性能', 'timeout', 'slow', '超时', '延迟'],
        'security': ['security', '安全', 'attack', '攻击', 'auth', '权限'],
        'business': ['business', '业务', 'order', '订单', 'payment', '支付']
    }

    response_lower = response.lower()

    for agent_type, keywords in agent_keywords.items():
        if any(kw in response_lower for kw in keywords):
            plan.append({
                'agent': f'{agent_type}_analyzer',
                'snippet': '',  # 将在后续填充
                'focus': f'分析{agent_type}相关问题'
            })

    return plan if plan else [{'agent': 'error_analyzer', 'snippet': '', 'focus': '通用错误分析'}]


def extract_analysis_text(response: Union[str, list]) -> str:
    """
    从响应中提取分析文本
    """
    # 先提取文本内容
    response_text = extract_text_from_response(response)

    # 移除JSON部分
    cleaned = re.sub(r'```json[\s\S]*?```', '', response_text)
    cleaned = re.sub(r'```[\s\S]*?```', '', cleaned)

    # 提取分析部分
    analysis_match = re.search(r'(initial_analysis|分析)[：:]\s*(.+?)(?=\n\n|dispatch_plan|$)',
                               cleaned, re.DOTALL | re.IGNORECASE)
    if analysis_match:
        return analysis_match.group(2).strip()

    return cleaned.strip()[:1000]  # 返回清理后的文本


def format_agent_result(agent_name: str, result: Union[str, list]) -> str:
    """
    格式化子Agent的分析结果
    """
    # 提取文本内容
    result_text = extract_text_from_response(result)

    agent_titles = {
        'error_analyzer': '错误分析',
        'performance_analyzer': '性能分析',
        'security_analyzer': '安全分析',
        'business_analyzer': '业务分析'
    }

    title = agent_titles.get(agent_name, agent_name)
    return f"### {title}\n\n{result_text}"


def merge_results(results: List[Dict[str, Any]]) -> str:
    """
    合并多个分析结果
    """
    merged = []

    for r in results:
        if r.get('result'):
            merged.append(format_agent_result(r['agent'], r['result']))

    return '\n\n---\n\n'.join(merged)


def create_summary_prompt(
    question: str,
    initial_analysis: str,
    agent_results: Dict[str, Optional[str]]
) -> str:
    """
    创建汇总提示词
    """
    results_text = []
    for agent_name, result in agent_results.items():
        if result:
            results_text.append(format_agent_result(agent_name, result))

    return f"""
请汇总以下分析结果，回答用户的原始问题。

## 用户原始问题
{question}

## 初步分析
{initial_analysis}

## 各专业Agent分析结果
{'\n\n'.join(results_text) if results_text else '暂无详细分析结果'}

## 请提供
1. **问题根因**：问题的根本原因是什么
2. **影响范围**：问题影响了哪些功能、用户、服务
3. **解决建议**：具体的解决方案（区分短期和长期）
4. **后续行动**：下一步应该做什么
"""


def estimate_token_count(text: str) -> int:
    """
    粗略估算token数量（中文约1.5字符/token，英文约4字符/token）
    """
    chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
    other_chars = len(text) - chinese_chars

    return int(chinese_chars / 1.5 + other_chars / 4)