"""
持久化管理器 - PostgreSQL + Faiss
支持跨对话和单对话的消息持久化
"""
import os
from typing import Optional, Dict, Any, List
from datetime import datetime
import json

from langgraph.checkpoint.postgres import PostgresSaver
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document

import config


class CheckpointManager:
    """
    检查点管理器
    - PostgreSQL: 存储对话状态和检查点
    - Faiss: 存储历史案例向量
    """
    
    def __init__(self):
        """初始化持久化管理器"""
        # PostgreSQL 检查点存储
        self.postgres_saver = PostgresSaver.from_conn_string(
            config.POSTGRES_CONNECTION_STRING
        )
        
        # 初始化数据库表
        self.postgres_saver.setup()
        
        # Faiss 向量存储
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=config.OPENAI_API_KEY
        )
        
        # 加载或创建 Faiss 索引
        self.vectorstore = self._load_or_create_faiss_index()
    
    def _load_or_create_faiss_index(self) -> FAISS:
        """加载或创建 Faiss 索引"""
        index_path = config.FAISS_INDEX_PATH
        
        if os.path.exists(index_path):
            print(f"加载现有 Faiss 索引: {index_path}")
            return FAISS.load_local(
                index_path,
                self.embeddings,
                allow_dangerous_deserialization=True
            )
        else:
            print(f"创建新的 Faiss 索引: {index_path}")
            # 创建空索引
            dummy_docs = [Document(page_content="初始化文档", metadata={})]
            vectorstore = FAISS.from_documents(dummy_docs, self.embeddings)
            
            # 保存索引
            os.makedirs(os.path.dirname(index_path), exist_ok=True)
            vectorstore.save_local(index_path)
            
            return vectorstore
    
    def get_postgres_saver(self) -> PostgresSaver:
        """获取 PostgreSQL 检查点存储器"""
        return self.postgres_saver
    
    def save_diagnosis_case(
        self,
        alert: Dict[str, Any],
        diagnosis: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        保存诊断案例到向量数据库
        
        Args:
            alert: 告警信息
            diagnosis: 诊断结果
            metadata: 额外元数据
        
        Returns:
            案例 ID
        """
        # 构造文档内容
        content = f"""
告警信息:
- 模型: {alert.get('model')}
- 错误率: {alert.get('error_rate')}
- 延迟: {alert.get('latency')}ms

诊断结果:
- 根因: {diagnosis.get('root_cause')}
- 说明: {diagnosis.get('explanation')}
- 修复步骤: {', '.join(diagnosis.get('quick_fix', []))}
"""
        
        # 构造元数据
        doc_metadata = {
            "timestamp": datetime.now().isoformat(),
            "model": alert.get('model'),
            "error_rate": alert.get('error_rate'),
            "latency": alert.get('latency'),
            "root_cause": diagnosis.get('root_cause'),
            "confidence": diagnosis.get('confidence', 0.0),
            **(metadata or {})
        }
        
        # 创建文档
        doc = Document(page_content=content, metadata=doc_metadata)
        
        # 添加到向量库
        doc_ids = self.vectorstore.add_documents([doc])
        
        # 保存索引
        self.vectorstore.save_local(config.FAISS_INDEX_PATH)
        
        print(f"✓ 诊断案例已保存到向量库: {doc_ids[0]}")
        
        return doc_ids[0]
    
    def search_similar_cases(
        self,
        alert: Dict[str, Any],
        k: int = 3
    ) -> List[Dict[str, Any]]:
        """
        搜索相似的历史案例
        
        Args:
            alert: 当前告警信息
            k: 返回的案例数量
        
        Returns:
            相似案例列表
        """
        # 构造查询
        query = f"""
模型: {alert.get('model')}
错误率: {alert.get('error_rate')}
延迟: {alert.get('latency')}ms
"""
        
        # 搜索相似文档
        docs = self.vectorstore.similarity_search_with_score(query, k=k)
        
        # 格式化结果
        similar_cases = []
        for doc, score in docs:
            # 跳过初始化文档
            if doc.page_content == "初始化文档":
                continue
            
            similar_cases.append({
                "content": doc.page_content,
                "metadata": doc.metadata,
                "similarity_score": float(score)
            })
        
        return similar_cases
    
    def get_conversation_history(
        self,
        thread_id: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        获取对话历史
        
        Args:
            thread_id: 对话线程 ID
            limit: 返回的消息数量
        
        Returns:
            消息历史列表
        """
        # 从 PostgreSQL 获取检查点
        checkpoints = list(self.postgres_saver.list(
            {"configurable": {"thread_id": thread_id}},
            limit=limit
        ))
        
        history = []
        for checkpoint_tuple in checkpoints:
            checkpoint = checkpoint_tuple.checkpoint
            metadata = checkpoint_tuple.metadata
            
            history.append({
                "checkpoint_id": checkpoint_tuple.config["configurable"]["checkpoint_id"],
                "timestamp": metadata.get("timestamp"),
                "state": checkpoint.get("channel_values", {}),
            })
        
        return history
    
    def clear_conversation(self, thread_id: str):
        """
        清除对话历史
        
        Args:
            thread_id: 对话线程 ID
        """
        # 注意: PostgresSaver 不直接支持删除，需要手动实现
        # 这里只是示例，实际需要执行 SQL 删除
        print(f"⚠️ 清除对话 {thread_id} (需要手动实现 SQL 删除)")
    
    def export_statistics(self) -> Dict[str, Any]:
        """
        导出统计信息
        
        Returns:
            统计数据
        """
        # 向量库统计
        vector_count = self.vectorstore.index.ntotal if hasattr(self.vectorstore, 'index') else 0
        
        return {
            "vector_store": {
                "total_cases": vector_count,
                "index_path": config.FAISS_INDEX_PATH
            },
            "checkpoint_store": {
                "connection": config.POSTGRES_CONNECTION_STRING.split('@')[1] if '@' in config.POSTGRES_CONNECTION_STRING else "N/A"
            }
        }


# 全局单例
_checkpoint_manager: Optional[CheckpointManager] = None


def get_checkpoint_manager() -> CheckpointManager:
    """获取全局检查点管理器单例"""
    global _checkpoint_manager
    
    if _checkpoint_manager is None:
        _checkpoint_manager = CheckpointManager()
    
    return _checkpoint_manager
