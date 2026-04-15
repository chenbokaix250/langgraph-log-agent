"""
日志分析多Agent系统主入口
"""
import os
import asyncio
from typing import Optional
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.progress import Progress, SpinnerColumn, TextColumn

from graph import build_log_analysis_graph
from state import LogAnalysisState
from config import ANTHROPIC_API_KEY, ANTHROPIC_BASE_URL, ANTHROPIC_MODEL
from knowledge import get_knowledge_base, get_skill_generator, get_knowledge_reporter

console = Console()


def load_environment():
    """加载环境配置"""
    load_dotenv()

    # 百炼Anthropic兼容模式
    api_key = os.getenv("ANTHROPIC_API_KEY")
    base_url = os.getenv("ANTHROPIC_BASE_URL", "https://coding.dashscope.aliyuncs.com/apps/anthropic")
    model = os.getenv("ANTHROPIC_MODEL", "qwen3.6-plus")

    if not api_key or api_key == "your-api-key-here":
        console.print("[yellow]请设置ANTHROPIC_API_KEY环境变量或在.env中配置[/yellow]")
        return None

    return api_key, base_url, model


def create_llm(api_key: str, base_url: str, model: str):
    """创建LLM实例（百炼Anthropic兼容模式）"""
    return ChatAnthropic(
        model=model,
        temperature=0,
        api_key=api_key,
        base_url=base_url
    )


def print_analysis_result(result: dict):
    """打印分析结果"""
    console.print()
    console.rule("[bold green]分析完成[/bold green]")
    console.print()

    # 打印相似案例参考（如果有）
    if result.get('skill_references'):
        console.print(Panel(
            "\n".join([
                f"- {ref['id']}: {ref['error_type']} (相似度: {ref.get('distance', 'N/A')})"
                for ref in result['skill_references']
            ]),
            title="[bold yellow]相似案例参考[/bold]",
            border_style="yellow"
        ))
        console.print()

    # 打印初步分析
    if result.get('initial_analysis'):
        console.print(Panel(
            Markdown(result['initial_analysis']),
            title="[bold]初步分析[/bold]",
            border_style="blue"
        ))
        console.print()

    # 打印各Agent分析结果
    agent_names = {
        'error_result': '错误分析',
        'performance_result': '性能分析',
        'security_result': '安全分析',
        'business_result': '业务分析'
    }

    for key, title in agent_names.items():
        if result.get(key):
            console.print(Panel(
                Markdown(result[key]),
                title=f"[bold]{title}[/bold]",
                border_style="cyan"
            ))
            console.print()

    # 打印最终结论
    if result.get('final_conclusion'):
        console.print(Panel(
            Markdown(result['final_conclusion']),
            title="[bold red]最终结论[/bold]",
            border_style="red"
        ))

    # 打印知识库保存信息
    if result.get('knowledge_id'):
        console.print()
        console.print(f"[green]✓ 分析结果已保存到知识库: {result['knowledge_id']}[/green]")


async def run_analysis_async(
    log_content: str,
    question: str,
    graph,
    show_progress: bool = True
):
    """
    异步运行分析（支持流式输出）

    Args:
        log_content: 日志内容
        question: 用户问题
        graph: 工作流图
        show_progress: 是否显示进度

    Returns:
        分析结果
    """
    initial_state: LogAnalysisState = {
        "log_content": log_content,
        "question": question,
        "skill_references": None,
        "initial_analysis": "",
        "dispatch_plan": [],
        "relevant_snippets": [],
        "error_result": None,
        "performance_result": None,
        "security_result": None,
        "business_result": None,
        "final_conclusion": "",
        "knowledge_id": None,
        "analysis_history": []
    }

    if show_progress:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
            transient=True
        ) as progress:
            task = progress.add_task("分析进行中...", total=None)

            # 流式执行
            current_node = None
            async for event in graph.astream_events(initial_state, version="v2"):
                if event["event"] == "on_chain_start":
                    current_node = event.get("name", "")
                    progress.update(task, description=f"正在执行: {current_node}")

            result = await graph.ainvoke(initial_state)
    else:
        result = await graph.ainvoke(initial_state)

    return result


def run_analysis(
    log_content: str,
    question: str,
    graph
):
    """
    同步运行分析

    Args:
        log_content: 日志内容
        question: 用户问题
        graph: 工作流图

    Returns:
        分析结果
    """
    initial_state: LogAnalysisState = {
        "log_content": log_content,
        "question": question,
        "skill_references": None,
        "initial_analysis": "",
        "dispatch_plan": [],
        "relevant_snippets": [],
        "error_result": None,
        "performance_result": None,
        "security_result": None,
        "business_result": None,
        "final_conclusion": "",
        "knowledge_id": None,
        "analysis_history": []
    }

    console.print("[bold blue]开始分析...[/bold blue]")

    result = graph.invoke(initial_state)

    return result


def show_knowledge_stats():
    """显示知识库统计"""
    kb = get_knowledge_base()
    stats = kb.get_statistics()

    console.print(Panel(
        f"""
知识库总量: {stats['total_count']}条

日志类型分布:
{chr(10).join(f'  - {k}: {v}' for k, v in stats['log_types'].items())}

错误类型分布:
{chr(10).join(f'  - {k}: {v}' for k, v in stats['error_types'].items())}

最近分析:
{chr(10).join(f'  - {kb["timestamp"]}: {kb["question"][:30]}...' for kb in stats['recent_analyses'])}
""",
        title="[bold blue]知识库统计[/bold]",
        border_style="blue"
    ))
    console.print()


def generate_skills():
    """生成分析Skill"""
    console.print("[bold blue]正在从知识库生成Skill...[/bold blue]")

    sg = get_skill_generator()
    skills = sg.auto_generate_skills()

    if skills:
        console.print(Panel(
            "\n".join([
                f"- {s['name']}: {s['case_count']}案例 → {s['path']}"
                for s in skills
            ]),
            title="[bold green]生成的Skill[/bold]",
            border_style="green"
        ))
    else:
        console.print("[yellow]知识库案例不足，暂无Skill可生成[/yellow]")
    console.print()


def generate_report():
    """生成知识报告"""
    console.print("[bold blue]正在生成知识报告...[/bold blue]")

    reporter = get_knowledge_reporter()
    report = reporter.generate_weekly_report()

    console.print(Panel(
        f"""
报告周期: {report['period']}

概要:
  - 知识库总量: {report['summary']['total_knowledge']}
  - 本周新增: {report['summary']['new_this_week']}
  - 增长率: {report['summary']['growth_rate']}

高频问题:
{chr(10).join(f'  - {i["keyword"]}: {i["frequency"]}次 ({i["severity"]})' for i in report['top_issues'])}

改进建议:
{chr(10).join(f'  - {s}' for s in report['recommended_actions'])}

Skill候选:
{chr(10).join(f'  - {c["pattern"]}: {c["case_count"]}案例 (优先级{c["priority"]})' for c in report['skill_candidates'])}
""",
        title="[bold green]知识周报[/bold]",
        border_style="green"
    ))
    console.print()


def interactive_mode(graph):
    """交互模式"""
    console.print("[bold green]日志分析多Agent系统（集成知识库）[/bold green]")
    console.print("输入日志内容和问题进行分析，输入 'quit' 退出")
    console.print("输入 'stats' 查看知识库统计，'skills' 生成Skill，'report' 生成报告")
    console.print()

    while True:
        # 获取日志
        console.print("[bold]请输入日志内容（支持多行，以空行结束）:[/bold]")
        log_lines = []
        while True:
            line = input()
            if line == "":
                break
            # 检查命令
            if line.lower() == 'quit':
                return
            if line.lower() == 'stats':
                show_knowledge_stats()
                continue
            if line.lower() == 'skills':
                generate_skills()
                continue
            if line.lower() == 'report':
                generate_report()
                continue
            log_lines.append(line)

        if not log_lines:
            console.print("[yellow]日志内容为空，请重新输入[/yellow]")
            continue

        log_content = "\n".join(log_lines)

        # 获取问题
        console.print("[bold]请输入问题:[/bold]")
        question = input()

        if question.lower() == 'quit':
            break

        if not question:
            console.print("[yellow]问题为空，请重新输入[/yellow]")
            continue

        # 执行分析
        console.print()
        result = run_analysis(log_content, question, graph)
        print_analysis_result(result)

        console.print()


def main():
    """主函数"""
    # 加载环境
    env = load_environment()
    if not env:
        console.print("[red]无法加载API配置[/red]")
        return

    api_key, base_url, model = env

    # 创建LLM
    llm = create_llm(api_key, base_url, model)

    # 构建工作流
    console.print("[bold blue]构建多Agent工作流...[/bold blue]")
    graph = build_log_analysis_graph(llm)

    console.print("[green]工作流构建完成[/green]")
    console.print()

    # 进入交互模式
    interactive_mode(graph)


if __name__ == "__main__":
    main()