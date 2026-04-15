"""
知识库模块 - 向量数据库存储与检索
"""
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path
import json
import chromadb
from chromadb.config import Settings

# 知识库存储路径
KNOWLEDGE_DIR = Path(__file__).parent.parent / "knowledge" / "chromadb"


class KnowledgeBase:
    """日志分析知识库"""

    def __init__(self, collection_name: str = "log_analysis_knowledge"):
        """初始化向量数据库"""
        # 确保目录存在
        KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)

        # 初始化ChromaDB（持久化存储）
        self.client = chromadb.PersistentClient(
            path=str(KNOWLEDGE_DIR),
            settings=Settings(anonymized_telemetry=False)
        )

        # 创建或获取集合
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "日志分析知识点存储"}
        )

        # 累计分析次数
        self.analysis_count = self._get_count()

    def _get_count(self) -> int:
        """获取当前知识库条目数"""
        return self.collection.count()

    def add_knowledge(
        self,
        analysis_result: Dict[str, Any],
        question: str,
        log_type: str = "unknown",
        tags: List[str] = None
    ) -> str:
        """
        将分析结果添加到知识库

        Args:
            analysis_result: 完整的分析结果
            question: 用户问题
            log_type: 日志类型（如database_error, performance_issue）
            tags: 标签列表

        Returns:
            知识点ID
        """
        # 生成唯一ID
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        knowledge_id = f"kb_{timestamp}_{self.analysis_count}"

        # 提取关键知识点
        key_points = self._extract_key_points(analysis_result)

        # 构建文档内容
        document = self._build_document(
            question=question,
            key_points=key_points,
            analysis_result=analysis_result,
            log_type=log_type
        )

        # 添加元数据
        metadata = {
            "question": question,
            "log_type": log_type,
            "tags": tags or [],
            "timestamp": timestamp,
            "analysis_count": self.analysis_count,
            "error_type": self._extract_error_type(analysis_result),
            "root_cause": self._extract_root_cause(analysis_result)
        }

        # 存入向量数据库
        self.collection.add(
            ids=[knowledge_id],
            documents=[document],
            metadatas=[metadata]
        )

        self.analysis_count += 1

        # 同步保存到JSON（用于Skill生成）
        self._save_to_json(knowledge_id, document, metadata)

        return knowledge_id

    def _extract_key_points(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """从分析结果中提取关键知识点"""
        key_points = {}

        # 提取问题类型
        if result.get("error_result"):
            key_points["error_type"] = self._extract_error_type(result)

        # 提取根因
        root_cause = self._extract_root_cause(result)
        if root_cause:
            key_points["root_cause"] = root_cause

        # 提取解决方案
        solutions = self._extract_solutions(result)
        if solutions:
            key_points["solutions"] = solutions

        # 提取预防措施
        prevention = self._extract_prevention(result)
        if prevention:
            key_points["prevention"] = prevention

        return key_points

    def _extract_error_type(self, result: Dict[str, Any]) -> str:
        """提取错误类型"""
        text = ""
        for key in ["error_result", "initial_analysis", "final_conclusion"]:
            if result.get(key):
                text += str(result[key])

        # 常见错误类型模式
        patterns = [
            r'(\w+Exception)',
            r'(\w+Error)',
            r'(数据库.*故障)',
            r'(连接池.*耗尽)',
            r'(超时)',
            r'(内存溢出)',
        ]

        import re
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)

        return "unknown"

    def _extract_root_cause(self, result: Dict[str, Any]) -> str:
        """提取根因"""
        text = str(result.get("final_conclusion", ""))

        # 查找根因部分
        import re
        patterns = [
            r'根因[：:]\s*(.+?)(?=\n\n|\n##|$)',
            r'根本原因[：:]\s*(.+?)(?=\n\n|\n##|$)',
            r'Root cause[：:]\s*(.+?)(?=\n\n|\n##|$)',
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            if match:
                return match.group(1).strip()[:500]

        return ""

    def _extract_solutions(self, result: Dict[str, Any]) -> List[str]:
        """提取解决方案"""
        text = str(result.get("final_conclusion", ""))

        solutions = []

        # 查找解决方案部分
        import re
        patterns = [
            r'解决建议[^\n]*\n(.+?)(?=\n\n|\n##|$)',
            r'修复方案[^\n]*\n(.+?)(?=\n\n|\n##|$)',
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                solutions_text = match.group(1)
                # 提取条目
                items = re.findall(r'\d+\.\s*([^\n]+)', solutions_text)
                solutions.extend(items[:5])

        return solutions[:5]

    def _extract_prevention(self, result: Dict[str, Any]) -> List[str]:
        """提取预防措施"""
        text = str(result.get("final_conclusion", ""))

        prevention = []

        import re
        patterns = [
            r'预防措施[^\n]*\n(.+?)(?=\n\n|\n##|$)',
            r'后续行动[^\n]*\n(.+?)(?=\n\n|\n##|$)',
            r'长期治理[^\n]*\n(.+?)(?=\n\n|\n##|$)',
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                prevention_text = match.group(1)
                items = re.findall(r'\d+\.\s*([^\n]+)', prevention_text)
                prevention.extend(items[:5])

        return prevention[:5]

    def _build_document(
        self,
        question: str,
        key_points: Dict[str, Any],
        analysis_result: Dict[str, Any],
        log_type: str
    ) -> str:
        """构建用于向量检索的文档"""
        document_parts = [
            f"问题: {question}",
            f"日志类型: {log_type}",
        ]

        if key_points.get("error_type"):
            document_parts.append(f"错误类型: {key_points['error_type']}")

        if key_points.get("root_cause"):
            document_parts.append(f"根因: {key_points['root_cause']}")

        if key_points.get("solutions"):
            document_parts.append(f"解决方案: {', '.join(key_points['solutions'])}")

        if key_points.get("prevention"):
            document_parts.append(f"预防措施: {', '.join(key_points['prevention'])}")

        # 添加最终结论摘要
        final = analysis_result.get("final_conclusion", "")
        if final:
            # 提取结论摘要（前500字）
            document_parts.append(f"结论摘要: {final[:500]}")

        return "\n".join(document_parts)

    def _save_to_json(
        self,
        knowledge_id: str,
        document: str,
        metadata: Dict[str, Any]
    ):
        """同步保存到JSON文件（用于Skill生成）"""
        json_dir = KNOWLEDGE_DIR / "json_records"
        json_dir.mkdir(parents=True, exist_ok=True)

        record = {
            "id": knowledge_id,
            "document": document,
            "metadata": metadata,
            "created_at": datetime.now().isoformat()
        }

        json_path = json_dir / f"{knowledge_id}.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(record, f, ensure_ascii=False, indent=2)

    def search_similar(
        self,
        query: str,
        n_results: int = 5,
        filter_metadata: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        搜索相似的知识点

        Args:
            query: 查询文本（如问题描述）
            n_results: 返回结果数量
            filter_metadata: 元数据过滤条件

        Returns:
            相似知识点列表
        """
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results,
            where=filter_metadata
        )

        knowledge_list = []
        for i, id in enumerate(results['ids'][0]):
            knowledge_list.append({
                "id": id,
                "document": results['documents'][0][i],
                "metadata": results['metadatas'][0][i],
                "distance": results['distances'][0][i] if 'distances' in results else None
            })

        return knowledge_list

    def get_all_knowledge(self) -> List[Dict[str, Any]]:
        """获取所有知识点"""
        all_items = self.collection.get()

        knowledge_list = []
        for i, id in enumerate(all_items['ids']):
            knowledge_list.append({
                "id": id,
                "document": all_items['documents'][i],
                "metadata": all_items['metadatas'][i]
            })

        return knowledge_list

    def get_statistics(self) -> Dict[str, Any]:
        """获取知识库统计信息"""
        all_knowledge = self.get_all_knowledge()

        stats = {
            "total_count": len(all_knowledge),
            "log_types": {},
            "error_types": {},
            "recent_analyses": []
        }

        for kb in all_knowledge:
            metadata = kb['metadata']

            # 统计日志类型
            log_type = metadata.get('log_type', 'unknown')
            stats['log_types'][log_type] = stats['log_types'].get(log_type, 0) + 1

            # 统计错误类型
            error_type = metadata.get('error_type', 'unknown')
            stats['error_types'][error_type] = stats['error_types'].get(error_type, 0) + 1

        # 最近的分析
        recent = sorted(all_knowledge, key=lambda x: x['metadata'].get('timestamp', ''), reverse=True)[:5]
        stats['recent_analyses'] = [
            {
                "id": kb['id'],
                "question": kb['metadata'].get('question', ''),
                "timestamp": kb['metadata'].get('timestamp', '')
            }
            for kb in recent
        ]

        return stats


# 全局知识库实例
_kb_instance: Optional[KnowledgeBase] = None


def get_knowledge_base() -> KnowledgeBase:
    """获取知识库实例"""
    global _kb_instance
    if _kb_instance is None:
        _kb_instance = KnowledgeBase()
    return _kb_instance