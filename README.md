# LangGraph 多Agent日志分析系统

基于LangGraph的多Agent协作日志分析系统，支持智能日志清洗、动态Skill指派、多维度分析和知识库持续迭代。

## ✨ 核心特性

| 特性 | 描述 |
|-----|-----|
| 🧠 **智能日志清洗** | 自动识别关键字，提取时间窗口和相关服务 |
| 🎯 **动态Skill指派** | 结合问题描述和历史案例智能调度分析策略 |
| 🤖 **多Agent协作** | Supervisor统筹，4个专业Agent并行分析 |
| 📚 **知识库迭代** | 分析结果自动沉淀为Skill模板，持续优化 |
| 🔍 **向量检索** | ChromaDB支持相似案例语义检索 |
| 📊 **自动报告** | 周报/月报自动生成，统计趋势和改进建议 |

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                      用户输入                                │
│              (原始日志 + 问题描述)                            │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              Skill检查 (历史案例检索)                        │
│  向量检索相似案例 → 推荐分析策略                             │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│        Supervisor Agent (分析决策中心)                       │
│  理解问题 → 提取关键片段 → 制定派发计划                      │
└────────────────────────┬────────────────────────────────────┘
                         │
    ┌────────────┬───────┴───────┬────────────┐
    ▼            ▼               ▼            ▼
┌────────┐  ┌────────┐      ┌────────┐  ┌────────┐
│ 错误   │  │ 性能   │      │ 安全   │  │ 业务   │
│ 分析   │  │ 分析   │      │ 分析   │  │ 分析   │
│ Agent  │  │ Agent  │      │ Agent  │  │ Agent  │
└────────┘  └────────┘      └────────┘  └────────┘
    │            │               │            │
    └────────────┴───────────────┴────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              Supervisor Agent (结论汇总)                     │
│  整合各Agent分析 → 生成结构化报告                            │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              知识库保存 (持续迭代)                            │
│  存入向量库 → 生成Skill模板 → 产出报告                       │
└─────────────────────────────────────────────────────────────┘
```

## 🚀 快速开始

### 环境要求
- Python 3.10+
- 支持Anthropic/OpenAI兼容API（阿里百炼、DeepSeek等）

### 安装步骤

```bash
# 克隆项目
git clone https://github.com/your-username/langgraph-log-agent.git
cd langgraph-log-agent

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 配置API
cp .env.example .env
# 编辑 .env 填入你的API Key
```

### 配置说明

```bash
# .env 配置示例（阿里百炼）
ANTHROPIC_API_KEY=sk-your-api-key
ANTHROPIC_BASE_URL=https://coding.dashscope.aliyuncs.com/apps/anthropic
ANTHROPIC_MODEL=qwen3.6-plus

# 或使用OpenAI兼容接口
OPENAI_API_KEY=sk-your-api-key
OPENAI_BASE_URL=https://api.openai.com/v1
MODEL_NAME=gpt-4o
```

### 运行示例

```bash
# 运行内置示例
python example.py

# 进入交互模式
python main.py

# 知识库管理
python knowledge_cli.py
```

## 📖 使用指南

### 交互模式命令

```
输入日志内容后，可使用以下命令：
- stats    查看知识库统计
- skills   生成分析Skill模板
- report   生成周报/月报
- quit     退出系统
```

### 知识库CLI命令

```bash
python knowledge_cli.py

> stats           # 显示知识库统计
> search 数据库错误  # 搜索相似案例
> skills          # 生成Skill模板
> report weekly   # 生成周报
> report monthly  # 生成月报
> list            # 列出所有知识点
```

### 编程接口

```python
from langchain_anthropic import ChatAnthropic
from graph import build_log_analysis_graph
from knowledge import get_knowledge_base, get_skill_generator

# 初始化
llm = ChatAnthropic(model="qwen3.6-plus", api_key="your-key")
graph = build_log_analysis_graph(llm)

# 执行分析
result = graph.invoke({
    "raw_log": "你的日志内容...",
    "question": "你想问的问题..."
})

print(result["final_conclusion"])

# 知识库操作
kb = get_knowledge_base()
stats = kb.get_statistics()              # 统计
cases = kb.search_similar("数据库错误")  # 搜索
sg = get_skill_generator()
skills = sg.auto_generate_skills()       # 生成Skill
```

## 🗂️ 项目结构

```
langgraph_log_agent/
├── main.py              # 主入口（交互模式）
├── example.py           # 示例代码
├── test_new_case.py     # 测试脚本
├── knowledge_cli.py     # 知识库CLI工具
├── graph.py             # LangGraph工作流定义
├── state.py             # 状态定义（TypedDict）
├── config.py            # 配置文件
├── requirements.txt     # 依赖列表
├── README.md            # 项目说明
├── REPLICATION_GUIDE.md # 复刻指南
│
├── agents/              # Agent实现
│   ├── supervisor.py    # 主控Agent
│   └── analyzers.py     # 专业分析Agent
│
├── knowledge/           # 知识库模块
│   ├── knowledge_store.py    # ChromaDB存储
│   ├── skill_generator.py    # Skill生成器
│   ├── knowledge_reporter.py # 报告生成器
│   ├── chromadb/             # 向量数据库
│   ├── generated_skills/     # Skill模板
│   └── reports/              # 分析报告
│
├── prompts/             # Agent提示词
│   ├── supervisor.md
│   ├── error_analyzer.md
│   ├── performance_analyzer.md
│   ├── security_analyzer.md
│   └── business_analyzer.md
│
├── tools/               # 工具函数
│   ├── log_parser.py    # 日志解析
│   └── llm_helpers.py   # LLM辅助
│
└── utils/               # 通用工具
```

## 🔧 Agent说明

| Agent | 专长 | 分析维度 |
|-------|------|---------|
| **ErrorAnalyzer** | 错误、异常、崩溃 | 错误类型、根因、堆栈、影响范围 |
| **PerformanceAnalyzer** | 性能、延迟、资源 | 响应时间、瓶颈、连接池、吞吐量 |
| **SecurityAnalyzer** | 安全、攻击、漏洞 | 访问异常、权限、威胁识别 |
| **BusinessAnalyzer** | 业务流程、数据 | 业务影响、用户影响、数据异常 |

## 📚 知识库功能

### 持续迭代流程

```
每次分析 → 自动保存知识
         ↓
积累案例 → 检索相似问题
         ↓
生成Skill → 提升分析效率
         ↓
产出报告 → 发现改进方向
         ↓
系统优化 → 反哺新案例
```

### Skill自动生成

当同类错误积累超过阈值（默认3次），系统自动生成Skill模板：

```markdown
# log_analysis_DatabaseConnectionException

## 触发关键词
连接池, 数据库, 超时, 熔断, 降级

## 分析流程
1. 识别错误类型和级别
2. 分析日志时间线和传播路径
3. 定位根因（基础设施/应用/配置层）
...

## 解决方案模板
- 调整超时参数（建议3-5秒）
- 优化连接池配置
- 实施熔断降级机制
```

### 知识报告

- **周报**：增长趋势、高频问题、Skill候选
- **月报**：趋势分析、覆盖度、演化分析

## 🛠️ 扩展指南

### 添加新Agent

```python
# 1. 创建提示词 prompts/new_analyzer.md
# 2. 在 analyzers.py 添加类
class NewAnalyzer(BaseAnalyzerAgent):
    def __init__(self, llm):
        super().__init__(llm, 'new')
    
    def _default_prompt(self):
        return "你的分析提示词..."

# 3. 在 graph.py 注册节点
workflow.add_node("new_analyzer", new_analyzer_node)
```

### 自定义日志清洗

修改 `tools/log_parser.py` 中的关键字配置：

```python
LOG_CLEAN_KEYWORDS = {
    'error': ['ERROR', 'FATAL', '你的关键字'],
    'custom': ['自定义类型关键字']
}
```

### 添加工具调用

```python
# 在 tools/ 添加新工具
def query_database(error_id: str) -> dict:
    """查询数据库获取更多信息"""
    ...

# 在 Agent 中使用
from tools import query_database
result = query_database(error_id)
```

## 📊 示例输出

### 分析报告结构

```markdown
# 系统故障分析报告

## 一、问题根因
主数据库在 10:23:40 发生宕机...

## 二、影响范围
- 用户服务：完全不可用
- 受影响用户：500+
- 业务损失：$299订单失败

## 三、解决建议
### 🚨 紧急恢复
1. 手动切换数据库至Replica
2. 重启用户服务进程

### ⏰ 短期修复
1. 排查主从切换失败原因
2. 调整超时参数

### 🏗️ 长期治理
1. 实施熔断降级机制
2. 定期混沌工程演练
```

## 🔬 技术栈

| 技术 | 用途 |
|-----|-----|
| LangGraph | 多Agent工作流编排 |
| LangChain | LLM集成框架 |
| ChromaDB | 向量知识库存储 |
| Anthropic/OpenAI API | 大语言模型 |
| Rich | 命令行美化输出 |
| Python-dotenv | 环境配置管理 |

## 📈 性能指标

- 单次分析耗时：约60-120秒（取决于日志长度和Agent数量）
- 知识检索延迟：<100ms
- Skill生成阈值：同类错误3次以上

## 🤝 贡献指南

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add amazing feature'`)
4. 推送分支 (`git push origin feature/amazing-feature`)
5. 提交 Pull Request

## 📝 待办事项

- [ ] 添加Web界面（Flask/FastAPI）
- [ ] 接入真实数据库日志查询
- [ ] 支持更多日志格式（JSON、结构化）
- [ ] Skill自动加载和应用
- [ ] 多团队知识共享机制
- [ ] 实时日志流分析

## 📄 许可证

MIT License - 详见 [LICENSE](LICENSE)

## 🙏 致谢

- LangGraph 团队提供的优秀Agent编排框架
- LangChain 社区的持续贡献
- 阿里云百炼提供的LLM API支持

---

**Star ⭐ 本项目，获取最新更新！**