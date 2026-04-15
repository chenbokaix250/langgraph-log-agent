# LangGraph 多Agent日志分析系统复刻提示词

## 项目概述

构建一个基于LangGraph的多Agent日志分析系统，具有以下核心能力：
1. **日志清洗**：根据关键字预处理日志，提取有效信息
2. **动态Skill指派**：结合问题描述和日志特征智能调度分析策略
3. **结论生成**：多Agent协作产出综合分析报告
4. **知识反哺**：清洗后的日志和结论自动沉淀为Skill模板

## 技术栈

```
Python 3.10+
LangGraph (多Agent编排)
LangChain (LLM集成)
ChromaDB (向量知识库)
阿里百炼API / 其他LLM API
Rich (命令行美化)
```

## 项目结构

```
log_analysis_agent/
├── main.py              # 主入口（交互模式）
├── graph.py             # LangGraph工作流定义
├── state.py             # 状态定义（TypedDict）
├── config.py            # 配置文件
├── preprocess/          # 日志预处理模块
│   ├── __init__.py
│   ├── cleaner.py       # 日志清洗器（关键字提取）
│   └── extractor.py     # 信息抽取器
├── agents/              # Agent实现
│   ├── __init__.py
│   ├── supervisor.py    # 主控Agent（Skill指派决策）
│   └── analyzers.py     # 专业分析Agent
├── skills/              # Skill模板库
│   ├── __init__.py
│   ├── skill_manager.py # Skill管理器
│   └── templates/       # Skill模板文件
├── knowledge/           # 知识库模块
│   ├── __init__.py
│   ├── knowledge_store.py    # 向量存储
│   ├── skill_generator.py    # Skill生成器
│   └── feedback.py           # 知识反哺模块
├── prompts/             # 各Agent提示词
├── tools/               # 工具函数
└── requirements.txt
```

---

## 核心业务流程

```
┌─────────────────────────────────────────────────────────────┐
│                      用户输入                                │
│              (原始日志 + 问题描述)                            │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              1. 日志清洗 (Preprocess)                        │
│  • 关键字识别：ERROR/WARN/Exception/超时/失败等             │
│  • 时间窗口提取：故障发生前后N分钟                           │
│  • 相关服务筛选：根据问题描述匹配服务名                      │
│  • 结构化输出：清洗后的日志片段 + 元数据                     │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              2. Skill匹配 (Skill Manager)                   │
│  • 向量检索：搜索历史相似案例                                │
│  • 问题分类：判断问题类型（错误/性能/安全/业务）             │
│  • Skill推荐：返回匹配的Skill模板列表                        │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              3. 动态指派 (Supervisor)                        │
│  • 分析问题描述意图                                         │
│  • 结合Skill推荐结果                                        │
│  • 制定Agent调用计划                                        │
│  • 分配清洗后的日志片段                                     │
└────────────────────────┬────────────────────────────────────┘
                         │
            ┌────────────┼────────────┬────────────┐
            ▼            ▼            ▼            ▼
     ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐
     │ 错误分析 │  │ 性能分析 │  │ 安全分析 │  │ 业务分析 │
     │  Agent   │  │  Agent   │  │  Agent   │  │  Agent   │
     └──────────┘  └──────────┘  └──────────┘  └──────────┘
            │            │            │            │
            └────────────┴────────────┴────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              4. 结论生成 (Summary)                           │
│  • 整合各Agent分析结果                                       │
│  • 提取关键知识点                                            │
│  • 生成结构化报告                                            │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              5. 知识反哺 (Feedback)                          │
│  • 保存清洗日志 → 作为训练样本                               │
│  • 保存结论 → 提取解决方案模板                               │
│  • 更新/生成Skill → 持续迭代                                 │
│  • 更新向量库 → 增强检索能力                                 │
└─────────────────────────────────────────────────────────────┘
```

---

## 关键代码实现

### 1. 状态定义 (state.py)

```python
from typing import TypedDict, List, Optional, Annotated
import operator

class CleanedLog(TypedDict):
    """清洗后的日志结构"""
    raw_content: str           # 原始日志
    cleaned_content: str       # 清洗后的内容
    keywords: List[str]        # 提取的关键字
    time_window: tuple         # 时间窗口 (start, end)
    services: List[str]        # 相关服务
    error_types: List[str]     # 错误类型列表
    metadata: dict             # 其他元数据

class SkillMatch(TypedDict):
    """Skill匹配结果"""
    skill_id: str
    skill_name: str
    confidence: float          # 匹配置信度
    template: dict             # Skill模板内容

class LogAnalysisState(TypedDict):
    """完整工作流状态"""
    # 输入
    raw_log: str                        # 原始日志
    question: str                       # 用户问题
    
    # 预处理阶段
    cleaned_log: Optional[CleanedLog]   # 清洗结果
    keywords: List[str]                 # 关键字列表
    
    # Skill匹配阶段
    matched_skills: List[SkillMatch]    # 匹配的Skill
    
    # 分析阶段
    dispatch_plan: List[dict]           # Agent派发计划
    error_result: Optional[str]
    performance_result: Optional[str]
    security_result: Optional[str]
    business_result: Optional[str]
    
    # 结论阶段
    final_conclusion: str               # 最终结论
    key_points: dict                    # 提取的关键知识点
    
    # 反哺阶段
    feedback_saved: bool                # 是否已反哺
    new_skill_generated: Optional[str]  # 新生成的SkillID
    
    # 元数据
    analysis_history: Annotated[List[str], operator.add]
```

### 2. 日志清洗器 (preprocess/cleaner.py)

```python
"""
日志清洗器 - 根据关键字清洗日志
"""
import re
from typing import List, Dict, Any
from datetime import datetime

class LogCleaner:
    """日志清洗器"""
    
    # 默认关键字配置
    DEFAULT_KEYWORDS = {
        'error': ['ERROR', 'FATAL', 'CRITICAL', 'Exception', '失败', '崩溃', '错误'],
        'warning': ['WARN', 'WARNING', '警告', '异常', '超时'],
        'performance': ['timeout', 'slow', '延迟', '耗时', 'ms', '性能', '响应时间'],
        'security': ['auth', 'login', 'permission', 'security', '攻击', '权限'],
        'business': ['order', 'payment', '用户', '业务', '交易', '订单']
    }
    
    def __init__(self, custom_keywords: Dict[str, List[str]] = None):
        self.keywords = custom_keywords or self.DEFAULT_KEYWORDS
    
    def clean(self, raw_log: str, question: str) -> CleanedLog:
        """
        清洗日志
        
        Args:
            raw_log: 原始日志内容
            question: 用户问题（用于辅助判断关注点）
        
        Returns:
            CleanedLog: 清洗后的结构化日志
        """
        # 1. 根据问题提取关注的关键字类别
        focus_types = self._extract_focus_types(question)
        
        # 2. 提取相关关键字
        extracted_keywords = self._extract_keywords(raw_log, focus_types)
        
        # 3. 提取时间窗口
        time_window = self._extract_time_window(raw_log, extracted_keywords)
        
        # 4. 按关键字和时间窗口筛选日志行
        cleaned_lines = self._filter_lines(raw_log, extracted_keywords, time_window)
        
        # 5. 提取服务名
        services = self._extract_services(raw_log)
        
        # 6. 提取错误类型
        error_types = self._extract_error_types(cleaned_lines)
        
        return CleanedLog(
            raw_content=raw_log,
            cleaned_content='\n'.join(cleaned_lines),
            keywords=extracted_keywords,
            time_window=time_window,
            services=services,
            error_types=error_types,
            metadata={
                'original_lines': len(raw_log.split('\n')),
                'cleaned_lines': len(cleaned_lines),
                'focus_types': focus_types
            }
        )
    
    def _extract_focus_types(self, question: str) -> List[str]:
        """根据问题判断关注点"""
        question_lower = question.lower()
        focus = []
        
        if any(kw in question_lower for kw in ['错误', '失败', '报错', '异常', 'error']):
            focus.append('error')
        if any(kw in question_lower for kw in ['慢', '超时', '性能', '响应', 'timeout']):
            focus.append('performance')
        if any(kw in question_lower for kw in ['安全', '攻击', '权限', 'auth']):
            focus.append('security')
        if any(kw in question_lower for kw in ['业务', '订单', '交易', '用户']):
            focus.append('business')
        
        return focus if focus else ['error', 'warning']
    
    def _extract_keywords(self, log: str, focus_types: List[str]) -> List[str]:
        """提取关键字"""
        keywords = set()
        for type_name in focus_types:
            if type_name in self.keywords:
                keywords.update(self.keywords[type_name])
        return list(keywords)
    
    def _extract_time_window(self, log: str, keywords: List[str]) -> tuple:
        """提取时间窗口"""
        # 找第一个关键错误的时间
        lines = log.split('\n')
        time_pattern = r'(\d{4}-\d{2}-\d{2}[\sT]\d{2}:\d{2}:\d{2})'
        
        error_times = []
        for line in lines:
            if any(kw in line for kw in keywords):
                match = re.search(time_pattern, line)
                if match:
                    error_times.append(match.group(1))
        
        if error_times:
            # 取第一个错误前后各5分钟
            first_error = error_times[0]
            return (first_error, error_times[-1])
        
        return ("unknown", "unknown")
    
    def _filter_lines(self, log: str, keywords: List[str], time_window: tuple) -> List[str]:
        """筛选相关日志行"""
        lines = log.split('\n')
        filtered = []
        
        for line in lines:
            # 包含关键字则保留
            if any(kw.lower() in line.lower() for kw in keywords):
                filtered.append(line)
            # INFO行如果在关键字行前后也保留
            elif 'INFO' in line and filtered:
                # 保留上下文
                pass
        
        return filtered
    
    def _extract_services(self, log: str) -> List[str]:
        """提取服务名"""
        patterns = [
            r'\[([a-zA-Z_-]+)\]',
            r'(\w+Service)',
            r'(\w+Controller)',
        ]
        services = set()
        for pattern in patterns:
            matches = re.findall(pattern, log)
            services.update(matches)
        return list(services)
    
    def _extract_error_types(self, lines: List[str]) -> List[str]:
        """提取错误类型"""
        error_types = set()
        patterns = [
            r'(\w+Exception)',
            r'(\w+Error)',
            r'(失败)',
        ]
        for line in lines:
            for pattern in patterns:
                matches = re.findall(pattern, line)
                error_types.update(matches)
        return list(error_types)
```

### 3. Skill管理器 (skills/skill_manager.py)

```python
"""
Skill管理器 - 匹配和推荐分析Skill
"""
from typing import List, Dict, Any
from knowledge import get_knowledge_base

class SkillManager:
    """Skill模板管理器"""
    
    def __init__(self):
        self.kb = get_knowledge_base()
    
    def match_skills(
        self,
        question: str,
        keywords: List[str],
        error_types: List[str]
    ) -> List[SkillMatch]:
        """
        根据问题和日志特征匹配Skill
        
        Args:
            question: 用户问题
            keywords: 提取的关键字
            error_types: 错误类型
        
        Returns:
            匹配的Skill列表
        """
        # 1. 向量检索相似案例
        similar_cases = self.kb.search_similar(question, n_results=5)
        
        # 2. 按错误类型精确匹配
        skill_matches = []
        
        for case in similar_cases:
            metadata = case['metadata']
            case_error_type = metadata.get('error_type', '')
            
            # 计算匹配置信度
            confidence = self._calculate_confidence(
                case_error_type, error_types, keywords
            )
            
            if confidence > 0.5:
                skill_matches.append(SkillMatch(
                    skill_id=case['id'],
                    skill_name=f"skill_{case_error_type}",
                    confidence=confidence,
                    template={
                        'error_type': case_error_type,
                        'root_cause': metadata.get('root_cause', ''),
                        'solutions': metadata.get('solutions', [])
                    }
                ))
        
        # 3. 按置信度排序
        skill_matches.sort(key=lambda x: x['confidence'], reverse=True)
        
        return skill_matches[:3]
    
    def _calculate_confidence(
        self,
        case_error_type: str,
        error_types: List[str],
        keywords: List[str]
    ) -> float:
        """计算匹配置信度"""
        confidence = 0.0
        
        # 错误类型完全匹配
        if case_error_type in error_types:
            confidence += 0.5
        
        # 关键字重叠
        overlap = sum(1 for kw in keywords if kw.lower() in case_error_type.lower())
        confidence += overlap * 0.1
        
        return min(confidence, 1.0)
    
    def recommend_workflow(self, skill_matches: List[SkillMatch]) -> List[str]:
        """根据Skill推荐分析流程"""
        if not skill_matches:
            return ['error_analyzer', 'performance_analyzer']
        
        # 根据匹配Skill提取推荐Agent
        recommended = set()
        for match in skill_matches:
            error_type = match['template'].get('error_type', '')
            
            if 'Exception' in error_type or 'Error' in error_type:
                recommended.add('error_analyzer')
            if 'timeout' in error_type.lower() or 'slow' in error_type.lower():
                recommended.add('performance_analyzer')
            if 'auth' in error_type.lower() or 'security' in error_type.lower():
                recommended.add('security_analyzer')
        
        return list(recommended) if recommended else ['error_analyzer']
```

### 4. Supervisor Agent修改 (agents/supervisor.py)

```python
"""
Supervisor Agent - 结合Skill进行动态指派
"""
class SupervisorAgent:
    
    def analyze_with_skills(
        self,
        state: LogAnalysisState,
        skill_matches: List[SkillMatch]
    ) -> Dict[str, Any]:
        """
        结合Skill匹配结果进行分析和指派
        """
        # 1. 检查是否有匹配的Skill
        if skill_matches:
            # 使用Skill推荐的Agent
            recommended_agents = self.skill_manager.recommend_workflow(skill_matches)
            
            # 从清洗日志中提取片段分配给各Agent
            dispatch_plan = self._build_dispatch_plan_with_skills(
                state['cleaned_log'],
                recommended_agents,
                skill_matches
            )
        else:
            # 无匹配Skill，使用LLM分析
            dispatch_plan = self._analyze_and_dispatch(state)
        
        return {
            'dispatch_plan': dispatch_plan,
            'matched_skills': skill_matches,
            'initial_analysis': self._generate_initial_analysis(state, skill_matches)
        }
    
    def _build_dispatch_plan_with_skills(
        self,
        cleaned_log: CleanedLog,
        agents: List[str],
        skills: List[SkillMatch]
    ) -> List[dict]:
        """基于Skill构建派发计划"""
        plan = []
        cleaned_content = cleaned_log['cleaned_content']
        
        for agent in agents:
            # 从清洗日志中提取该Agent相关的片段
            snippet = self._extract_agent_snippet(cleaned_content, agent)
            
            # 从Skill模板中提取分析重点
            focus = self._extract_focus_from_skills(skills, agent)
            
            plan.append({
                'agent': agent,
                'snippet': snippet,
                'focus': focus,
                'skill_reference': skills[0]['skill_id'] if skills else None
            })
        
        return plan
    
    def _extract_agent_snippet(self, content: str, agent: str) -> str:
        """提取Agent相关片段"""
        agent_keywords = {
            'error_analyzer': ['ERROR', 'Exception', 'FATAL', '失败'],
            'performance_analyzer': ['timeout', 'slow', '延迟', 'ms'],
            'security_analyzer': ['auth', 'login', 'permission'],
            'business_analyzer': ['order', 'payment', '用户']
        }
        
        keywords = agent_keywords.get(agent, ['ERROR'])
        lines = content.split('\n')
        relevant = [line for line in lines if any(kw in line for kw in keywords)]
        
        return '\n'.join(relevant[:20])  # 限制行数
    
    def _extract_focus_from_skills(self, skills: List[SkillMatch], agent: str) -> str:
        """从Skill模板提取分析重点"""
        if not skills:
            return "通用分析"
        
        # 取最高置信度Skill的模板
        template = skills[0]['template']
        
        # 根据Agent类型提取相关部分
        if agent == 'error_analyzer':
            return f"重点分析: {template.get('error_type', '')}的根因"
        elif agent == 'performance_analyzer':
            solutions = template.get('solutions', [])
            return f"参考历史解决方案: {solutions[0] if solutions else '性能瓶颈分析'}"
        
        return "基于历史Skill模板分析"
```

### 5. 知识反哺模块 (knowledge/feedback.py)

```python
"""
知识反哺模块 - 将清洗日志和结论沉淀为Skill
"""
from typing import Dict, Any
from .knowledge_store import get_knowledge_base
from .skill_generator import get_skill_generator

class KnowledgeFeedback:
    """知识反哺处理器"""
    
    def __init__(self):
        self.kb = get_knowledge_base()
        self.sg = get_skill_generator()
    
    def feedback(
        self,
        cleaned_log: CleanedLog,
        final_conclusion: str,
        question: str
    ) -> Dict[str, Any]:
        """
        将分析结果反哺到知识库
        
        Args:
            cleaned_log: 清洗后的日志（作为训练样本）
            final_conclusion: 分析结论（提取解决方案）
            question: 原始问题
        
        Returns:
            反哺结果（包含新SkillID等）
        """
        # 1. 提取关键知识点
        key_points = self._extract_key_points(final_conclusion)
        
        # 2. 保存到知识库（清洗日志作为文档）
        knowledge_id = self.kb.add_knowledge(
            analysis_result={
                'cleaned_log': cleaned_log['cleaned_content'],
                'keywords': cleaned_log['keywords'],
                'error_types': cleaned_log['error_types'],
                'final_conclusion': final_conclusion,
                'key_points': key_points
            },
            question=question,
            log_type=self._determine_log_type(cleaned_log),
            tags=cleaned_log['error_types']
        )
        
        # 3. 检查是否需要生成新Skill
        # 当同类错误积累超过阈值时自动生成
        error_type = cleaned_log['error_types'][0] if cleaned_log['error_types'] else 'unknown'
        similar_count = self._count_similar_cases(error_type)
        
        new_skill_id = None
        if similar_count >= 3:  # 阈值可配置
            new_skill_id = self._generate_skill(error_type)
        
        return {
            'knowledge_id': knowledge_id,
            'new_skill_generated': new_skill_id,
            'feedback_saved': True,
            'similar_case_count': similar_count
        }
    
    def _extract_key_points(self, conclusion: str) -> dict:
        """从结论中提取关键知识点"""
        import re
        
        key_points = {}
        
        # 提取根因
        root_cause_patterns = [
            r'根因[：:]\s*(.+?)(?=\n\n|\n##|$)',
            r'根本原因[：:]\s*(.+?)(?=\n\n|\n##|$)',
        ]
        for pattern in root_cause_patterns:
            match = re.search(pattern, conclusion, re.DOTALL)
            if match:
                key_points['root_cause'] = match.group(1).strip()[:200]
        
        # 提取解决方案
        solution_patterns = [
            r'解决建议[^\n]*\n(.+?)(?=\n\n|\n##|$)',
            r'修复方案[^\n]*\n(.+?)(?=\n\n|\n##|$)',
        ]
        for pattern in solution_patterns:
            match = re.search(pattern, conclusion, re.DOTALL)
            if match:
                items = re.findall(r'\d+\.\s*([^\n]+)', match.group(1))
                key_points['solutions'] = items[:5]
        
        return key_points
    
    def _determine_log_type(self, cleaned_log: CleanedLog) -> str:
        """确定日志类型"""
        if cleaned_log['error_types']:
            return 'error'
        keywords = cleaned_log['keywords']
        if any('timeout' in kw.lower() or 'slow' in kw.lower() for kw in keywords):
            return 'performance'
        return 'mixed'
    
    def _count_similar_cases(self, error_type: str) -> int:
        """统计相似案例数量"""
        stats = self.kb.get_statistics()
        error_types = stats.get('error_types', {})
        return error_types.get(error_type, 0)
    
    def _generate_skill(self, error_type: str) -> str:
        """生成新Skill"""
        similar_cases = self.kb.search_similar(error_type, n_results=10)
        skill_template = self.sg.generate_skill_from_pattern(error_type, similar_cases)
        skill_path = self.sg.generate_skill_file(skill_template)
        return skill_template['name']
```

### 6. 工作流修改 (graph.py)

```python
"""
LangGraph工作流 - 集成预处理和知识反哺
"""
from langgraph.graph import StateGraph, END

def preprocess_node(state: LogAnalysisState):
    """日志清洗节点"""
    cleaner = LogCleaner()
    cleaned_log = cleaner.clean(state['raw_log'], state['question'])
    return {
        'cleaned_log': cleaned_log,
        'keywords': cleaned_log['keywords']
    }

def skill_match_node(state: LogAnalysisState):
    """Skill匹配节点"""
    skill_manager = SkillManager()
    matched_skills = skill_manager.match_skills(
        state['question'],
        state['keywords'],
        state['cleaned_log']['error_types']
    )
    return {'matched_skills': matched_skills}

def knowledge_feedback_node(state: LogAnalysisState):
    """知识反哺节点"""
    feedback = KnowledgeFeedback()
    result = feedback.feedback(
        state['cleaned_log'],
        state['final_conclusion'],
        state['question']
    )
    return {
        'knowledge_id': result['knowledge_id'],
        'new_skill_generated': result['new_skill_generated'],
        'feedback_saved': True
    }

def build_log_analysis_graph(llm):
    """构建完整工作流"""
    workflow = StateGraph(LogAnalysisState)
    
    # 添加节点
    workflow.add_node("preprocess", preprocess_node)
    workflow.add_node("skill_match", skill_match_node)
    workflow.add_node("supervisor_analyze", supervisor_analyze_node)
    workflow.add_node("error_analyzer", error_analyzer_node)
    workflow.add_node("performance_analyzer", performance_analyzer_node)
    workflow.add_node("supervisor_summary", supervisor_summary_node)
    workflow.add_node("knowledge_feedback", knowledge_feedback_node)
    
    # 定义流程
    workflow.set_entry_point("preprocess")
    workflow.add_edge("preprocess", "skill_match")
    workflow.add_edge("skill_match", "supervisor_analyze")
    
    # 条件路由
    workflow.add_conditional_edges(
        "supervisor_analyze",
        route_to_analyzers,
        {
            "error_analyzer": "error_analyzer",
            "performance_analyzer": "performance_analyzer",
            "supervisor_summary": "supervisor_summary"
        }
    )
    
    workflow.add_edge("error_analyzer", "supervisor_summary")
    workflow.add_edge("performance_analyzer", "supervisor_summary")
    workflow.add_edge("supervisor_summary", "knowledge_feedback")
    workflow.add_edge("knowledge_feedback", END)
    
    return workflow.compile()
```

---

## 配置文件示例 (config.py)

```python
# LLM配置
ANTHROPIC_API_KEY = "your-api-key"
ANTHROPIC_BASE_URL = "https://coding.dashscope.aliyuncs.com/apps/anthropic"
ANTHROPIC_MODEL = "qwen3.6-plus"

# 日志清洗配置
LOG_CLEAN_KEYWORDS = {
    'error': ['ERROR', 'FATAL', 'Exception', '失败'],
    'warning': ['WARN', 'WARNING', '超时'],
    'performance': ['timeout', 'slow', '延迟', 'ms'],
    # 可根据业务自定义
}

# Skill生成阈值
SKILL_GENERATION_THRESHOLD = 3  # 同类错误超过3次自动生成Skill

# 知识库路径
KNOWLEDGE_DB_PATH = "./knowledge/chromadb"
```

---

## 复刻步骤

### 第1步：环境准备
```bash
# 创建项目目录
mkdir log_analysis_agent
cd log_analysis_agent

# 创建虚拟环境
python -m venv venv
source venv/bin/activate

# 安装依赖
pip install langgraph langchain-anthropic chromadb rich python-dotenv
```

### 第2步：按项目结构创建文件
```
创建以上所有目录和文件
```

### 第3步：配置API
```bash
# 创建.env文件
echo "ANTHROPIC_API_KEY=your-key" > .env
```

### 第4步：测试运行
```bash
python main.py
```

---

## 与原框架的关键差异

| 原框架 | 新框架（适配你的业务） |
|-------|---------------------|
| 直接分析原始日志 | 先清洗日志（关键字提取） |
| Supervisor纯LLM派发 | 结合Skill匹配结果派发 |
| 知识保存完整结论 | 清洗日志+结论分开保存 |
| Skill生成基于完整案例 | Skill生成基于清洗后的结构化数据 |

---

## 注意事项

1. **关键字配置**：根据你们单位的日志格式调整 `LOG_CLEAN_KEYWORDS`
2. **Skill阈值**：根据分析频率调整 `SKILL_GENERATION_THRESHOLD`
3. **日志格式适配**：时间提取、服务名提取的正则需要适配你们的日志格式
4. **API选择**：可用阿里百炼或其他兼容Anthropic/OpenAI的API

---

## 扩展建议

1. 添加日志解析工具（如解析JSON日志、结构化日志）
2. 接入真实数据库查询日志
3. 添加Web界面展示分析结果和知识库
4. 实现Skill的自动加载和应用（将生成的Skill作为Prompt模板注入）