"""
知识库管理命令行工具
"""
import sys
from pathlib import Path
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from knowledge import get_knowledge_base, get_skill_generator, get_knowledge_reporter

console = Console()


def show_stats():
    """显示知识库统计"""
    kb = get_knowledge_base()
    stats = kb.get_statistics()

    console.print(Panel(
        f"[bold]知识库总量[/bold]: {stats['total_count']}条",
        title="知识库统计",
        border_style="blue"
    ))

    # 日志类型表格
    if stats['log_types']:
        table = Table(title="日志类型分布")
        table.add_column("类型", style="cyan")
        table.add_column("数量", style="green")
        for k, v in stats['log_types'].items():
            table.add_row(k, str(v))
        console.print(table)

    # 错误类型表格
    if stats['error_types']:
        table = Table(title="错误类型分布")
        table.add_column("类型", style="cyan")
        table.add_column("数量", style="green")
        for k, v in stats['error_types'].items():
            table.add_row(k, str(v))
        console.print(table)

    # 最近分析
    if stats['recent_analyses']:
        console.print("\n[bold]最近分析[/bold]:")
        for kb in stats['recent_analyses']:
            console.print(f"  - {kb['timestamp']}: {kb['question'][:50]}...")


def search_knowledge(query: str, n: int = 5):
    """搜索知识库"""
    kb = get_knowledge_base()
    results = kb.search_similar(query, n_results=n)

    if not results:
        console.print("[yellow]未找到相关知识[/yellow]")
        return

    console.print(f"\n[bold green]找到 {len(results)} 条相关知识[/bold green]")

    for i, result in enumerate(results, 1):
        metadata = result['metadata']
        console.print(Panel(
            f"""
[bold]问题[/bold]: {metadata.get('question', 'N/A')[:100]}
[bold]错误类型[/bold]: {metadata.get('error_type', 'N/A')}
[bold]根因[/bold]: {metadata.get('root_cause', 'N/A')[:100]}
[bold]相似度[/bold]: {result.get('distance', 'N/A')}
""",
            title=f"案例 {i}: {result['id']}",
            border_style="cyan"
        ))


def generate_skills():
    """生成分析Skill"""
    console.print("[bold blue]正在从知识库生成Skill...[/bold blue]")

    sg = get_skill_generator()
    skills = sg.auto_generate_skills()

    if not skills:
        console.print("[yellow]知识库案例不足，暂无Skill可生成[/yellow]")
        return

    console.print(f"\n[bold green]成功生成 {len(skills)} 个Skill[/bold green]")

    table = Table(title="生成的Skill")
    table.add_column("名称", style="cyan")
    table.add_column("案例数", style="green")
    table.add_column("路径", style="yellow")

    for skill in skills:
        table.add_row(skill['name'], str(skill['case_count']), skill['path'])

    console.print(table)


def generate_report(report_type: str = "weekly"):
    """生成知识报告"""
    console.print(f"[bold blue]正在生成{report_type}报告...[/bold blue]")

    reporter = get_knowledge_reporter()

    if report_type == "weekly":
        report = reporter.generate_weekly_report()
    elif report_type == "monthly":
        report = reporter.generate_monthly_report()
    else:
        report = reporter.generate_weekly_report()

    console.print(Panel(
        f"""
[bold]报告周期[/bold]: {report['period']}
[bold]知识库总量[/bold]: {report['summary']['total_knowledge']}
[bold]本周新增[/bold]: {report['summary'].get('new_this_week', 'N/A')}
[bold]增长率[/bold]: {report['summary'].get('growth_rate', 'N/A')}
""",
        title=report['title'],
        border_style="green"
    ))

    # 高频问题
    if 'top_issues' in report:
        console.print("\n[bold]高频问题[/bold]:")
        for issue in report['top_issues']:
            console.print(f"  - {issue['keyword']}: {issue['frequency']}次 ({issue['severity']})")

    # 改进建议
    suggestions = report.get('recommended_actions', []) + report.get('improvement_suggestions', [])
    if suggestions:
        console.print("\n[bold]改进建议[/bold]:")
        for suggestion in suggestions:
            console.print(f"  - {suggestion}")

    # Skill候选
    if 'skill_candidates' in report:
        console.print("\n[bold]Skill候选[/bold]:")
        for candidate in report['skill_candidates']:
            console.print(f"  - {candidate['pattern']}: {candidate['case_count']}案例 (优先级{candidate['priority']})")

    console.print(f"\n[green]报告已保存到 knowledge/reports/ 目录[/green]")


def list_all_knowledge():
    """列出所有知识点"""
    kb = get_knowledge_base()
    all_knowledge = kb.get_all_knowledge()

    if not all_knowledge:
        console.print("[yellow]知识库为空[/yellow]")
        return

    console.print(f"\n[bold green]知识库共 {len(all_knowledge)} 条[/bold green]")

    table = Table(title="知识点列表")
    table.add_column("ID", style="cyan")
    table.add_column("问题", style="green")
    table.add_column("错误类型", style="yellow")
    table.add_column("时间", style="blue")

    for kb in all_knowledge[:20]:  # 只显示前20条
        metadata = kb['metadata']
        table.add_row(
            kb['id'],
            metadata.get('question', 'N/A')[:30] + "...",
            metadata.get('error_type', 'N/A'),
            metadata.get('timestamp', 'N/A')
        )

    console.print(table)
    if len(all_knowledge) > 20:
        console.print(f"[yellow]... 还有 {len(all_knowledge) - 20} 条[/yellow]")


def main():
    """主函数"""
    console.print("[bold green]知识库管理工具[/bold green]")
    console.print("命令: stats, search <query>, skills, report [weekly|monthly], list, quit")
    console.print()

    while True:
        console.print("[bold]>[/bold] ", end="")
        command = input().strip()

        if command.lower() in ['quit', 'exit', 'q']:
            break

        parts = command.split()
        cmd = parts[0].lower()

        if cmd == 'stats':
            show_stats()
        elif cmd == 'search' and len(parts) > 1:
            query = ' '.join(parts[1:])
            n = 5
            if '--n' in parts:
                try:
                    idx = parts.index('--n')
                    n = int(parts[idx + 1])
                except:
                    pass
            search_knowledge(query, n)
        elif cmd == 'skills':
            generate_skills()
        elif cmd == 'report':
            report_type = parts[1] if len(parts) > 1 else 'weekly'
            generate_report(report_type)
        elif cmd == 'list':
            list_all_knowledge()
        elif cmd == 'help':
            console.print("""
命令说明:
  stats           - 显示知识库统计
  search <query>  - 搜索相关知识
  skills          - 生成分析Skill
  report [type]   - 生成报告 (weekly/monthly)
  list            - 列出所有知识点
  quit            - 退出
""")
        else:
            console.print("[red]未知命令，输入 'help' 查看帮助[/red]")

        console.print()


if __name__ == "__main__":
    load_dotenv()
    main()