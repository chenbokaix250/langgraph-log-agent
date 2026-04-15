"""
知识总结报告生成器
"""
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from pathlib import Path
from collections import Counter

from .knowledge_store import KnowledgeBase, get_knowledge_base


# 报告存储目录
REPORTS_DIR = Path(__file__).parent.parent / "knowledge" / "reports"


class KnowledgeReporter:
    """知识总结报告生成器"""

    def __init__(self):
        self.kb = get_knowledge_base()
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    def generate_weekly_report(self) -> Dict[str, Any]:
        """生成周报"""
        stats = self.kb.get_statistics()
        all_knowledge = self.kb.get_all_knowledge()

        # 筛选本周新增
        this_week_start = datetime.now() - timedelta(days=7)
        this_week_cases = [
            kb for kb in all_knowledge
            if datetime.fromisoformat(kb['metadata'].get('created_at', '1970-01-01')) >= this_week_start
        ]

        report = {
            "title": "日志分析知识库周报",
            "period": f"{this_week_start.strftime('%Y-%m-%d')} ~ {datetime.now().strftime('%Y-%m-%d')}",
            "generated_at": datetime.now().isoformat(),
            "summary": {
                "total_knowledge": stats['total_count'],
                "new_this_week": len(this_week_cases),
                "growth_rate": f"{len(this_week_cases) / max(stats['total_count'] - len(this_week_cases), 1) * 100:.1f}%"
            },
            "error_distribution": self._analyze_error_distribution(all_knowledge),
            "common_patterns": self._extract_common_patterns(all_knowledge),
            "top_issues": self._identify_top_issues(all_knowledge),
            "recommended_actions": self._generate_recommendations(all_knowledge),
            "skill_candidates": self._identify_skill_candidates(stats)
        }

        # 保存报告
        self._save_report(report, "weekly")

        return report

    def generate_monthly_report(self) -> Dict[str, Any]:
        """生成月报"""
        stats = self.kb.get_statistics()
        all_knowledge = self.kb.get_all_knowledge()

        report = {
            "title": "日志分析知识库月报",
            "period": datetime.now().strftime('%Y年%m月'),
            "generated_at": datetime.now().isoformat(),
            "summary": {
                "total_knowledge": stats['total_count'],
                "log_types": stats['log_types'],
                "error_types": stats['error_types']
            },
            "trend_analysis": self._analyze_trends(all_knowledge),
            "knowledge_evolution": self._analyze_evolution(all_knowledge),
            "skill_coverage": self._analyze_skill_coverage(all_knowledge),
            "improvement_suggestions": self._generate_improvement_suggestions(all_knowledge)
        }

        # 保存报告
        self._save_report(report, "monthly")

        return report

    def _analyze_error_distribution(self, knowledge_list: List[Dict]) -> Dict[str, Any]:
        """分析错误分布"""
        error_counter = Counter()

        for kb in knowledge_list:
            error_type = kb['metadata'].get('error_type', 'unknown')
            error_counter[error_type] += 1

        return {
            "distribution": dict(error_counter.most_common(10)),
            "top_3": error_counter.most_common(3),
            "total_types": len(error_counter)
        }

    def _extract_common_patterns(self, knowledge_list: List[Dict]) -> List[str]:
        """提取常见模式"""
        patterns = []

        # 分析根因模式
        root_cause_patterns = Counter()
        for kb in knowledge_list:
            root_cause = kb['metadata'].get('root_cause', '')
            if root_cause:
                # 简化根因描述
                import re
                simplified = re.sub(r'[^\w\s]', '', root_cause[:50])
                root_cause_patterns[simplified] += 1

        for pattern, count in root_cause_patterns.most_common(5):
            if count >= 2:
                patterns.append(f"{pattern} (出现{count}次)")

        return patterns

    def _identify_top_issues(self, knowledge_list: List[Dict]) -> List[Dict]:
        """识别高频问题"""
        issue_counter = Counter()

        for kb in knowledge_list:
            question = kb['metadata'].get('question', '')
            # 提取问题关键词
            import re
            keywords = re.findall(r'(数据库|连接|超时|错误|故障|性能)', question)
            issue_counter.update(keywords)

        top_issues = []
        for keyword, count in issue_counter.most_common(5):
            top_issues.append({
                "keyword": keyword,
                "frequency": count,
                "severity": "高" if count >= 5 else "中" if count >= 2 else "低"
            })

        return top_issues

    def _generate_recommendations(self, knowledge_list: List[Dict]) -> List[str]:
        """生成改进建议"""
        recommendations = []

        # 基于错误分布提供建议
        error_dist = self._analyze_error_distribution(knowledge_list)
        top_errors = error_dist.get('top_3', [])

        for error, count in top_errors:
            if '数据库' in error or '连接' in error:
                recommendations.append(f"建议重点优化数据库连接策略（相关案例{count}个）")
            elif '超时' in error:
                recommendations.append(f"建议调整超时参数配置（相关案例{count}个）")

        # 通用建议
        if len(knowledge_list) >= 5:
            recommendations.append("知识库已积累足够案例，建议生成专用分析Skill")
        if len(knowledge_list) >= 10:
            recommendations.append("建议进行架构层面的系统性优化")

        return recommendations

    def _identify_skill_candidates(self, stats: Dict) -> List[Dict]:
        """识别可生成Skill的模式"""
        candidates = []

        error_types = stats.get('error_types', {})
        for error_type, count in error_types.items():
            if count >= 2 and error_type != 'unknown':
                candidates.append({
                    "pattern": error_type,
                    "case_count": count,
                    "priority": "高" if count >= 5 else "中" if count >= 3 else "低"
                })

        return sorted(candidates, key=lambda x: x['case_count'], reverse=True)

    def _analyze_trends(self, knowledge_list: List[Dict]) -> Dict[str, Any]:
        """分析趋势"""
        # 按时间分组
        monthly_counts = Counter()

        for kb in knowledge_list:
            created_at = kb['metadata'].get('created_at', '1970-01-01')
            try:
                month = datetime.fromisoformat(created_at).strftime('%Y-%m')
                monthly_counts[month] += 1
            except:
                pass

        return {
            "monthly_distribution": dict(monthly_counts),
            "growth_trend": "上升" if len(monthly_counts) > 0 and monthly_counts.most_common(1)[0][1] > 5 else "稳定"
        }

    def _analyze_evolution(self, knowledge_list: List[Dict]) -> Dict[str, Any]:
        """分析知识演化"""
        # 分析解决方案的演变
        solution_keywords = Counter()

        import re
        for kb in knowledge_list:
            solutions = kb['metadata'].get('tags', [])
            for solution in solutions:
                solution_keywords[solution] += 1

        return {
            "popular_solutions": dict(solution_keywords.most_common(10)),
            "solution_diversity": len(solution_keywords)
        }

    def _analyze_skill_coverage(self, knowledge_list: List[Dict]) -> Dict[str, Any]:
        """分析Skill覆盖度"""
        error_types = Counter()
        for kb in knowledge_list:
            error_type = kb['metadata'].get('error_type', 'unknown')
            error_types[error_type] += 1

        # 估算Skill覆盖率
        skill_coverable = sum(count for error, count in error_types.items() if count >= 2 and error != 'unknown')
        total = len(knowledge_list)

        coverage_rate = skill_coverable / max(total, 1) * 100

        return {
            "coverage_rate": f"{coverage_rate:.1f}%",
            "skill_generatable": skill_coverable,
            "total_cases": total
        }

    def _generate_improvement_suggestions(self, knowledge_list: List[Dict]) -> List[str]:
        """生成改进建议"""
        suggestions = []

        coverage = self._analyze_skill_coverage(knowledge_list)

        if coverage['skill_generatable'] >= 3:
            suggestions.append("建议自动生成分析Skill，提升分析效率")

        trends = self._analyze_trends(knowledge_list)
        if trends['growth_trend'] == '上升':
            suggestions.append("知识库增长良好，建议建立定期Skill生成机制")

        if len(knowledge_list) >= 20:
            suggestions.append("知识库规模充足，建议实施智能检索增强")

        return suggestions

    def _save_report(self, report: Dict[str, Any], report_type: str):
        """保存报告"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_path = REPORTS_DIR / f"{report_type}_report_{timestamp}.json"

        with open(report_path, 'w', encoding='utf-8') as f:
            import json
            json.dump(report, f, ensure_ascii=False, indent=2)

        # 同时生成Markdown版本
        md_path = REPORTS_DIR / f"{report_type}_report_{timestamp}.md"
        md_content = self._generate_report_markdown(report)

        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(md_content)

    def _generate_report_markdown(self, report: Dict[str, Any]) -> str:
        """生成报告Markdown"""
        md = f"""# {report['title']}

## 报告周期
{report['period']}

## 概要统计
- 知识库总量: {report['summary']['total_knowledge']}
"""

        if 'new_this_week' in report['summary']:
            md += f"- 本周新增: {report['summary']['new_this_week']}\n"
            md += f"- 增长率: {report['summary']['growth_rate']}\n"

        md += "\n## 错误分布\n"
        if 'error_distribution' in report:
            for error, count in report['error_distribution']['distribution'].items():
                md += f"- {error}: {count}次\n"

        md += "\n## 常见模式\n"
        if 'common_patterns' in report:
            for pattern in report['common_patterns']:
                md += f"- {pattern}\n"

        md += "\n## 改进建议\n"
        for suggestion in report.get('recommended_actions', []) + report.get('improvement_suggestions', []):
            md += f"- {suggestion}\n"

        md += "\n## Skill候选\n"
        if 'skill_candidates' in report:
            for candidate in report['skill_candidates']:
                md += f"- {candidate['pattern']} ({candidate['case_count']}案例, 优先级{candidate['priority']})\n"

        md += f"\n---\n*报告生成时间: {report['generated_at']}*\n"

        return md


def get_knowledge_reporter() -> KnowledgeReporter:
    """获取报告生成器实例"""
    return KnowledgeReporter()