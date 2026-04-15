"""
测试新的日志案例
"""
import os
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic

from graph import build_log_analysis_graph
from state import LogAnalysisState
from knowledge import get_knowledge_base

load_dotenv()

# 新的测试日志 - 性能问题场景
NEW_LOG = """
2024-02-20 14:30:15 INFO  [api-gateway] Request started: /api/products/list
    Request ID: req-perf-001
    User: user_12345

2024-02-20 14:30:45 WARN  [api-gateway] Response time exceeded threshold
    Endpoint: /api/products/list
    Duration: 45000ms (threshold: 30000ms)
    Query: SELECT * FROM products WHERE category_id IN (...500 IDs...)
    Rows returned: 15000

2024-02-20 14:31:00 ERROR [database] Query execution timeout
    Query ID: q-789
    Duration: 60000ms
    Error: Query timeout exceeded
    Lock wait: 25 concurrent queries blocking

2024-02-20 14:31:15 WARN  [cache-service] Cache miss rate high
    Service: ProductService
    Cache hit rate: 15% (normal: 80%)
    Reason: Cache eviction due to memory limit

2024-02-20 14:31:30 ERROR [api-gateway] upstream timeout
    Upstream: ProductService
    Error: 504 Gateway Timeout
    Affected requests: 120 in last 5 minutes

2024-02-20 14:32:00 INFO  [monitoring] Performance alert triggered
    Alert: High response time
    Current P95: 55s (baseline: 2s)
    Current P99: 120s
    Throughput: 5 req/s (normal: 100 req/s)

2024-02-20 14:35:00 WARN  [load-balancer] Backend health check failed
    Backend: product-service-3
    Status: unhealthy
    Reason: Response timeout
"""

NEW_QUESTION = "为什么商品列表接口响应这么慢？是什么原因导致的？如何优化？"


def test_new_case():
    """测试新的日志案例"""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    base_url = os.getenv("ANTHROPIC_BASE_URL")
    model = os.getenv("ANTHROPIC_MODEL", "qwen3.6-plus")

    if not api_key:
        print("请设置ANTHROPIC_API_KEY")
        return

    print("=" * 60)
    print("测试新案例：商品列表性能问题")
    print("=" * 60)

    # 初始化
    llm = ChatAnthropic(
        model=model,
        temperature=0,
        api_key=api_key,
        base_url=base_url
    )

    graph = build_log_analysis_graph(llm)

    # 执行分析
    result = graph.invoke({
        "log_content": NEW_LOG,
        "question": NEW_QUESTION,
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
    })

    # 显示结果
    print("\n" + "-" * 60)
    print("相似案例参考:")
    print("-" * 60)
    refs = result.get("skill_references", [])
    if refs:
        for ref in refs:
            print(f"  - {ref['id']}: {ref['error_type']}")
    else:
        print("  无相似案例")

    print("\n" + "-" * 60)
    print("派发计划:")
    print("-" * 60)
    for task in result.get("dispatch_plan", []):
        print(f"  - {task['agent']}: {task['focus'][:50]}...")

    print("\n" + "-" * 60)
    print("最终结论摘要:")
    print("-" * 60)
    conclusion = result.get("final_conclusion", "")
    print(conclusion[:500] + "..." if len(conclusion) > 500 else conclusion)

    print("\n" + "-" * 60)
    print("知识库:")
    print("-" * 60)
    print(f"  ✓ 已保存: {result.get('knowledge_id', 'N/A')}")

    # 查看知识库统计
    print("\n" + "-" * 60)
    print("知识库统计:")
    print("-" * 60)
    kb = get_knowledge_base()
    stats = kb.get_statistics()
    print(f"  总量: {stats['total_count']}条")
    print(f"  日志类型: {stats['log_types']}")
    print(f"  错误类型: {stats['error_types']}")

    return result


if __name__ == "__main__":
    test_new_case()