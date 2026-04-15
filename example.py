"""
示例：运行分析
"""
import os
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic

from graph import build_log_analysis_graph
from state import LogAnalysisState

# 加载环境
load_dotenv()

# 百炼Anthropic兼容模式配置
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
BASE_URL = os.getenv("ANTHROPIC_BASE_URL", "https://coding.dashscope.aliyuncs.com/apps/anthropic")
MODEL_NAME = os.getenv("ANTHROPIC_MODEL", "qwen3.6-plus")

# 示例日志
SAMPLE_LOG = """
2024-01-15 10:23:45 ERROR [http-handler-1] DatabaseConnectionException: Connection refused to host db.internal:5432
    at com.app.db.ConnectionPool.getConnection(ConnectionPool.java:89)
    at com.app.service.UserService.getUser(UserService.java:45)
    at com.app.controller.UserController.handleRequest(UserController.java:32)
    Suppressed: java.net.SocketTimeoutException: connect timed out

2024-01-15 10:23:46 WARN  [http-handler-2] Request timeout after 30000ms for /api/users/123
    Request ID: req-abc123
    Client: 192.168.1.100

2024-01-15 10:24:01 ERROR [http-handler-3] UserService.getUser failed after 3 retries
    Last exception: DatabaseConnectionException: Connection pool exhausted
    Active connections: 100/100
    Waiting requests: 45

2024-01-15 10:24:15 INFO  [db-monitor] Database health check: FAILED
    Primary db: DOWN (last seen 10:23:40)
    Replica db: UP (last seen 10:24:10)
    Connection pool: EXHAUSTED

2024-01-15 10:25:00 WARN  [alert-system] Service degradation detected
    Affected services: UserService, OrderService
    User impact: 500+ users affected
    Business impact: 23 orders pending

2024-01-15 10:30:00 ERROR [order-service] OrderService.createOrder failed: UserService unavailable
    Order ID: order-xyz789
    Customer: customer@example.com
    Amount: $299.00
"""

SAMPLE_QUESTION = "系统出了什么问题？为什么用户服务报错？对业务有什么影响？应该怎么解决？"


def run_example():
    """运行示例分析"""
    if not ANTHROPIC_API_KEY:
        print("请设置ANTHROPIC_API_KEY环境变量")
        print("例如: export ANTHROPIC_API_KEY='your-key-here'")
        return None

    # 初始化LLM（百炼Anthropic兼容模式）
    llm = ChatAnthropic(
        model=MODEL_NAME,
        temperature=0,
        api_key=ANTHROPIC_API_KEY,
        base_url=BASE_URL
    )

    # 构建工作流
    graph = build_log_analysis_graph(llm)

    # 准备初始状态
    initial_state: LogAnalysisState = {
        "log_content": SAMPLE_LOG,
        "question": SAMPLE_QUESTION,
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

    # 执行分析
    print("=" * 60)
    print("开始分析...")
    print("=" * 60)

    result = graph.invoke(initial_state)

    # 打印结果
    print("\n" + "=" * 60)
    print("初步分析")
    print("=" * 60)
    print(result.get("initial_analysis", ""))

    print("\n" + "=" * 60)
    print("派发计划")
    print("=" * 60)
    for task in result.get("dispatch_plan", []):
        print(f"- Agent: {task['agent']}")
        print(f"  Focus: {task['focus']}")
        print(f"  Snippet长度: {len(task.get('snippet', ''))}")
        print()

    print("\n" + "=" * 60)
    print("错误分析结果")
    print("=" * 60)
    print(result.get("error_result", "无"))

    print("\n" + "=" * 60)
    print("性能分析结果")
    print("=" * 60)
    print(result.get("performance_result", "无"))

    print("\n" + "=" * 60)
    print("业务分析结果")
    print("=" * 60)
    print(result.get("business_result", "无"))

    print("\n" + "=" * 60)
    print("最终结论")
    print("=" * 60)
    print(result.get("final_conclusion", ""))

    # 知识库保存信息
    if result.get("knowledge_id"):
        print("\n" + "=" * 60)
        print("知识库")
        print("=" * 60)
        print(f"✓ 分析结果已保存到知识库: {result['knowledge_id']}")

    return result


def visualize_graph():
    """可视化工作流图"""
    if not ANTHROPIC_API_KEY:
        print("请设置ANTHROPIC_API_KEY环境变量")
        return

    llm = ChatAnthropic(
        model=MODEL_NAME,
        temperature=0,
        api_key=ANTHROPIC_API_KEY,
        base_url=BASE_URL
    )
    graph = build_log_analysis_graph(llm)

    # 尝试生成图形表示
    try:
        print("图结构已生成")
        print("工作流图结构（Mermaid格式）：")
        print(graph.get_graph().draw_mermaid())
    except Exception as e:
        print(f"无法生成图形: {e}")


if __name__ == "__main__":
    if not ANTHROPIC_API_KEY:
        print("请设置ANTHROPIC_API_KEY环境变量")
        print("例如: export ANTHROPIC_API_KEY='your-key-here'")
    else:
        run_example()