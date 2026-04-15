# LLM 配置 (阿里云百炼 Anthropic兼容模式)
# 接入点: https://coding.dashscope.aliyuncs.com/apps/anthropic
# 支持的模型: qwen3.6-plus, qwen-max 等
ANTHROPIC_API_KEY = "your-api-key-here"
ANTHROPIC_BASE_URL = "https://coding.dashscope.aliyuncs.com/apps/anthropic"
ANTHROPIC_MODEL = "qwen3.6-plus"

# Agent 配置
ENABLED_AGENTS = ["error", "performance", "security", "business"]

# 日志分析配置
MAX_LOG_LENGTH = 50000  # 最大日志长度
MAX_SNIPPET_LENGTH = 5000  # 每个片段最大长度