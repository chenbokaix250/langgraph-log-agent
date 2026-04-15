"""
工具函数模块
"""
import re
from typing import List, Tuple
from datetime import datetime


def extract_log_snippets(
    log_content: str,
    keywords: List[str],
    context_lines: int = 5
) -> List[str]:
    """
    根据关键词提取日志片段

    Args:
        log_content: 完整日志内容
        keywords: 关键词列表
        context_lines: 上下文行数

    Returns:
        提取的日志片段列表
    """
    lines = log_content.split('\n')
    snippets = []
    seen_ranges = set()

    for i, line in enumerate(lines):
        if any(kw.lower() in line.lower() for kw in keywords):
            # 计算范围
            start = max(0, i - context_lines)
            end = min(len(lines), i + context_lines + 1)

            # 检查是否与已有范围重叠
            range_key = (start, end)
            if not any(abs(s - start) < context_lines * 2 or abs(e - end) < context_lines * 2
                      for s, e in seen_ranges):
                snippet = '\n'.join(lines[start:end])
                snippets.append(snippet)
                seen_ranges.add(range_key)

    return snippets


def parse_error_stack(log_content: str) -> List[dict]:
    """
    解析错误堆栈信息

    Returns:
        错误信息列表，每个包含：
        - error_type: 错误类型
        - message: 错误消息
        - stack_trace: 堆栈信息
        - timestamp: 时间戳
    """
    errors = []

    # 匹配错误行模式
    error_pattern = r'(\d{4}-\d{2}-\d{2}[\sT]\d{2}:\d{2}:\d{2})[.\d]*\s*(ERROR|FATAL|CRITICAL)\s*\[?[^\]]*\]?\s*(.+?)(?=\n\s*at|\n\n|\Z)'

    for match in re.finditer(error_pattern, log_content, re.MULTILINE | re.DOTALL):
        timestamp_str, level, message = match.groups()

        # 尝试解析异常类型
        error_type = "Unknown"
        if "Exception" in message or "Error" in message:
            type_match = re.search(r'(\w+(?:Exception|Error))', message)
            if type_match:
                error_type = type_match.group(1)

        # 提取堆栈
        stack_start = match.end()
        stack_trace = ""
        if stack_start < len(log_content):
            # 找到堆栈跟踪
            remaining = log_content[stack_start:stack_start + 2000]
            stack_lines = []
            for line in remaining.split('\n'):
                if line.strip().startswith('at ') or line.strip().startswith('Caused by'):
                    stack_lines.append(line)
                elif stack_lines and not line.strip():
                    break
            stack_trace = '\n'.join(stack_lines[:20])  # 限制堆栈行数

        errors.append({
            'timestamp': timestamp_str,
            'level': level,
            'error_type': error_type,
            'message': message.strip()[:500],  # 限制消息长度
            'stack_trace': stack_trace[:2000]   # 限制堆栈长度
        })

    return errors


def extract_time_range(log_content: str) -> Tuple[str, str]:
    """
    提取日志的时间范围

    Returns:
        (开始时间, 结束时间)
    """
    time_pattern = r'(\d{4}-\d{2}-\d{2}[\sT]\d{2}:\d{2}:\d{2})'
    matches = re.findall(time_pattern, log_content)

    if matches:
        return matches[0], matches[-1]
    return "未知", "未知"


def extract_service_names(log_content: str) -> List[str]:
    """
    从日志中提取服务/组件名称
    """
    # 常见的服务名模式
    patterns = [
        r'\[([a-zA-Z_-]+)\]',           # [service-name]
        r'(\w+Service)',                 # XxxService
        r'(\w+Controller)',              # XxxController
        r'(\w+Handler)',                 # XxxHandler
        r'from\s+([a-zA-Z.]+)',          # from package.name
    ]

    services = set()
    for pattern in patterns:
        for match in re.finditer(pattern, log_content):
            services.add(match.group(1))

    return sorted(list(services))[:10]  # 返回前10个


def summarize_log_stats(log_content: str) -> dict:
    """
    统计日志基本信息
    """
    lines = log_content.split('\n')

    # 统计各级别日志数量
    levels = {
        'ERROR': 0,
        'WARN': 0,
        'INFO': 0,
        'DEBUG': 0,
        'FATAL': 0
    }

    for line in lines:
        for level in levels:
            if level in line.upper():
                levels[level] += 1
                break

    return {
        'total_lines': len(lines),
        'time_range': extract_time_range(log_content),
        'error_count': levels['ERROR'] + levels['FATAL'],
        'warning_count': levels['WARN'],
        'services': extract_service_names(log_content),
        'level_distribution': levels
    }


def truncate_content(content: str, max_length: int = 5000) -> str:
    """
    截断内容，添加省略标记
    """
    if len(content) <= max_length:
        return content
    return content[:max_length] + f"\n... [已截断，原始长度: {len(content)}]"