"""
Skill模板生成器 - 从知识库生成可复用的分析Skill
"""
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path
import json

from .knowledge_store import KnowledgeBase, get_knowledge_base


# Skill模板目录
SKILLS_DIR = Path(__file__).parent.parent / "knowledge" / "generated_skills"


class SkillGenerator:
    """分析Skill模板生成器"""

    def __init__(self):
        self.kb = get_knowledge_base()
        SKILLS_DIR.mkdir(parents=True, exist_ok=True)

    def generate_skill_from_pattern(
        self,
        pattern_name: str,
        similar_cases: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        从相似案例生成Skill模板

        Args:
            pattern_name: 模式名称（如database_connection_error）
            similar_cases: 相似的知识点列表

        Returns:
            生成的Skill模板
        """
        if not similar_cases:
            return {"error": "没有足够的案例生成Skill"}

        # 分析共同特征
        common_patterns = self._analyze_common_patterns(similar_cases)

        # 生成Skill模板
        skill_template = {
            "name": f"log_analysis_{pattern_name}",
            "description": f"针对{pattern_name}类型的日志分析Skill",
            "version": "1.0",
            "created_at": datetime.now().isoformat(),
            "case_count": len(similar_cases),
            "trigger_keywords": common_patterns.get("trigger_keywords", []),
            "analysis_workflow": common_patterns.get("workflow", []),
            "checklist": common_patterns.get("checklist", []),
            "solution_templates": common_patterns.get("solutions", []),
            "prevention_rules": common_patterns.get("prevention", []),
            "reference_cases": [c['id'] for c in similar_cases[:3]]
        }

        return skill_template

    def _analyze_common_patterns(self, cases: List[Dict[str, Any]]) -> Dict[str, Any]:
        """分析案例的共同特征"""
        patterns = {
            "trigger_keywords": [],
            "workflow": [],
            "checklist": [],
            "solutions": [],
            "prevention": []
        }

        # 收集所有关键词
        all_keywords = set()
        all_solutions = []
        all_prevention = []

        for case in cases:
            metadata = case.get('metadata', {})

            # 收集错误类型作为触发关键词
            error_type = metadata.get('error_type', '')
            if error_type and error_type != 'unknown':
                all_keywords.add(error_type)

            # 收集解决方案
            tags = metadata.get('tags', [])
            all_keywords.update(tags)

            # 从文档提取更多关键词
            document = case.get('document', '')
            import re

            # 提取技术关键词
            tech_keywords = re.findall(r'(Exception|Error|数据库|连接池|超时|熔断|降级)', document)
            all_keywords.update(tech_keywords)

        patterns['trigger_keywords'] = list(all_keywords)[:10]

        # 生成通用分析流程
        patterns['workflow'] = [
            "1. 识别错误类型和级别",
            "2. 分析日志时间线和传播路径",
            "3. 定位根因（基础设施/应用/配置层）",
            "4. 评估影响范围（服务/用户/业务）",
            "5. 制定紧急恢复方案",
            "6. 规划长期预防措施"
        ]

        # 生成检查清单
        patterns['checklist'] = [
            "检查数据库连接状态",
            "验证连接池配置",
            "确认超时参数设置",
            "检查熔断机制是否生效",
            "验证主从切换逻辑",
            "评估业务影响范围"
        ]

        # 提取常见解决方案
        patterns['solutions'] = [
            "调整超时参数（建议3-5秒）",
            "优化连接池配置",
            "实施熔断降级机制",
            "完善主从切换策略",
            "建立业务健康度监控"
        ]

        # 提取预防措施
        patterns['prevention'] = [
            "定期混沌工程演练",
            "完善监控告警体系",
            "建立故障响应预案",
            "优化架构韧性"
        ]

        return patterns

    def generate_skill_file(
        self,
        skill_template: Dict[str, Any]
    ) -> Path:
        """将Skill模板保存为文件"""
        skill_name = skill_template['name']
        skill_path = SKILLS_DIR / f"{skill_name}.json"

        with open(skill_path, 'w', encoding='utf-8') as f:
            json.dump(skill_template, f, ensure_ascii=False, indent=2)

        # 同时生成Markdown文档
        md_path = SKILLS_DIR / f"{skill_name}.md"
        md_content = self._generate_skill_markdown(skill_template)

        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(md_content)

        return skill_path

    def _generate_skill_markdown(self, skill: Dict[str, Any]) -> str:
        """生成Skill的Markdown文档"""
        md = f"""# {skill['name']}

## 描述
{skill['description']}

## 基本信息
- 版本: {skill['version']}
- 创建时间: {skill['created_at']}
- 基于案例数: {skill['case_count']}

## 触发关键词
{', '.join(skill['trigger_keywords'])}

## 分析流程
```
{chr(10).join(skill['analysis_workflow'])}
```

## 检查清单
{chr(10).join(f'- {item}' for item in skill['checklist'])}

## 解决方案模板
{chr(10).join(f'{item}' for item in skill['solution_templates'])}

## 预防措施
{chr(10).join(f'- {item}' for item in skill['prevention_rules'])}

## 参考案例
{chr(10).join(f'- {case_id}' for case_id in skill['reference_cases'])}

---
*此Skill由知识库自动生成，可根据实际使用情况持续优化*
"""
        return md

    def auto_generate_skills(self) -> List[Dict[str, Any]]:
        """自动从知识库生成所有Skill"""
        stats = self.kb.get_statistics()
        generated_skills = []

        # 根据错误类型生成Skill
        error_types = stats.get('error_types', {})

        for error_type, count in error_types.items():
            if count >= 1 and error_type != 'unknown':
                # 搜索相关案例
                similar_cases = self.kb.search_similar(
                    query=error_type,
                    n_results=min(count, 10)
                )

                if similar_cases:
                    skill_template = self.generate_skill_from_pattern(
                        pattern_name=error_type,
                        similar_cases=similar_cases
                    )

                    skill_path = self.generate_skill_file(skill_template)
                    generated_skills.append({
                        "name": skill_template['name'],
                        "path": str(skill_path),
                        "case_count": skill_template['case_count']
                    })

        return generated_skills


def get_skill_generator() -> SkillGenerator:
    """获取Skill生成器实例"""
    return SkillGenerator()