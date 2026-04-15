# 知识库功能说明

## 功能概述

日志分析系统已集成知识库功能，实现分析结果的沉淀和持续迭代升级。

## 架构

```
分析完成 → 知识库保存 → Skill生成 → 知识报告 → 持续迭代
    │           │            │            │
    │           │            │            │
    ▼           ▼            ▼            ▼
结论存储    向量检索    模板生成    周报/月报
```

## 核心组件

### 1. 知识库存储 (knowledge_store.py)
- 使用 ChromaDB 向量数据库
- 支持语义相似度检索
- 自动提取关键知识点（错误类型、根因、解决方案）
- 同步保存JSON记录

### 2. Skill生成器 (skill_generator.py)
- 从相似案例自动生成分析Skill模板
- 提取共同模式和解决方案
- 生成JSON和Markdown文档
- 支持自动批量生成

### 3. 知识报告 (knowledge_reporter.py)
- 周报：增长趋势、高频问题、改进建议
- 月报：趋势分析、Skill覆盖度、演化分析
- 自动生成Markdown报告

## 使用方法

### 交互模式
```bash
python main.py
# 输入命令:
# stats - 查看知识库统计
# skills - 生成分析Skill
# report - 生成知识报告
```

### 知识库管理CLI
```bash
python knowledge_cli.py

# 命令:
stats           # 显示知识库统计
search <query>  # 搜索相关知识
skills          # 生成分析Skill
report weekly   # 生成周报
report monthly  # 生成月报
list            # 列出所有知识点
```

### 编程接口
```python
from knowledge import get_knowledge_base, get_skill_generator, get_knowledge_reporter

# 获取知识库统计
kb = get_knowledge_base()
stats = kb.get_statistics()

# 搜索相似案例
results = kb.search_similar("数据库连接错误", n_results=5)

# 生成Skill
sg = get_skill_generator()
skills = sg.auto_generate_skills()

# 生成报告
reporter = get_knowledge_reporter()
report = reporter.generate_weekly_report()
```

## 数据存储位置

```
knowledge/
├── chromadb/          # 向量数据库
├── json_records/      # JSON记录（用于Skill生成）
├── generated_skills/  # 生成的Skill模板
└── reports/           # 知识报告
```

## 持续迭代流程

1. **分析完成** → 自动保存到知识库
2. **积累案例** → 定期查看统计和报告
3. **生成Skill** → 从高频模式生成专用Skill
4. **优化系统** → 使用Skill提升分析效率
5. **反馈循环** → 新案例不断丰富知识库

## 下一步扩展

- 接入真实数据库查询工具
- 添加Web界面可视化
- 实现自动Skill加载和应用
- 支持多团队知识共享