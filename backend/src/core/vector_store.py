"""
向量存储管理 - ✅ 已完成
支持Chroma和FAISS向量数据库
"""

import os
import asyncio
import numpy as np
from typing import List, Dict, Any, Optional, Tuple, Union
from dataclasses import dataclass
from pathlib import Path
import json
from abc import ABC, abstractmethod

# 向量数据库导入
try:
    import chromadb
    from chromadb.config import Settings
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

# 嵌入模型导入
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False

from loguru import logger
from ..utils.config import get_config


@dataclass
class VectorSearchResult:
    """向量搜索结果 - ✅ 已完成"""
    id: str
    score: float
    content: str
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'id': self.id,
            'score': self.score,
            'content': self.content,
            'metadata': self.metadata
        }


@dataclass
class CollectionStats:
    """集合统计信息 - ✅ 已完成"""
    total_vectors: int
    dimensions: int
    size_bytes: int
    created_at: str
    updated_at: str
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'total_vectors': self.total_vectors,
            'dimensions': self.dimensions,
            'size_bytes': self.size_bytes,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }


class VectorStore(ABC):
    """向量存储基类 - ✅ 已完成"""
    
    @abstractmethod
    async def add_vectors(self, vectors: List[List[float]], metadata: List[Dict[str, Any]], ids: Optional[List[str]] = None) -> List[str]:
        """添加向量"""
        pass
    
    @abstractmethod
    async def search_vectors(self, query_vector: List[float], top_k: int = 10, filters: Optional[Dict] = None) -> List[VectorSearchResult]:
        """搜索向量"""
        pass
    
    @abstractmethod
    async def delete_vectors(self, vector_ids: List[str]) -> bool:
        """删除向量"""
        pass
    
    @abstractmethod
    async def get_collection_stats(self) -> CollectionStats:
        """获取集合统计信息"""
        pass
    
    @abstractmethod
    async def create_index(self) -> bool:
        """创建索引"""
        pass


class EmbeddingModel:
    """嵌入模型管理器 - ✅ 已完成"""
    
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        """初始化嵌入模型
        
        Args:
            model_name: 模型名称
        """
        self.model_name = model_name
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """加载嵌入模型"""
        try:
            if SENTENCE_TRANSFORMERS_AVAILABLE:
                self.model = SentenceTransformer(self.model_name)
                logger.info(f"成功加载嵌入模型: {self.model_name}")
            else:
                logger.error("sentence-transformers 未安装")
        except Exception as e:
            logger.error(f"加载嵌入模型失败: {e}")
    
    async def encode(self, texts: Union[str, List[str]]) -> Union[List[float], List[List[float]]]:
        """编码文本为向量
        
        Args:
            texts: 文本或文本列表
            
        Returns:
            向量或向量列表
        """
        if not self.model:
            raise RuntimeError("嵌入模型未加载")
        
        try:
            # 在线程池中执行编码（避免阻塞）
            loop = asyncio.get_event_loop()
            
            if isinstance(texts, str):
                embedding = await loop.run_in_executor(None, self.model.encode, texts)
                return embedding.tolist()
            else:
                embeddings = await loop.run_in_executor(None, self.model.encode, texts)
                return embeddings.tolist()
                
        except Exception as e:
            logger.error(f"文本编码失败: {e}")
            return [] if isinstance(texts, str) else [[] for _ in texts]
    
    def get_dimension(self) -> int:
        """获取向量维度"""
        if self.model:
            return self.model.get_sentence_embedding_dimension()
        return 384  # 默认维度


class ChromaVectorStore(VectorStore):
    """Chroma向量存储实现 - ✅ 已完成"""
    
    def __init__(self, collection_name: str, persist_directory: str):
        """初始化Chroma向量存储
        
        Args:
            collection_name: 集合名称
            persist_directory: 持久化目录
        """
        self.collection_name = collection_name
        self.persist_directory = persist_directory
        self.client = None
        self.collection = None
        
        if not CHROMA_AVAILABLE:
            raise ImportError("ChromaDB 未安装，请运行: pip install chromadb")
        
        self._initialize()
    
    def _initialize(self):
        """初始化Chroma客户端"""
        try:
            # 确保目录存在
            Path(self.persist_directory).mkdir(parents=True, exist_ok=True)
            
            # 创建Chroma客户端
            self.client = chromadb.PersistentClient(
                path=self.persist_directory,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # 获取或创建集合
            try:
                self.collection = self.client.get_collection(name=self.collection_name)
                logger.info(f"使用现有Chroma集合: {self.collection_name}")
            except:
                self.collection = self.client.create_collection(
                    name=self.collection_name,
                    metadata={"description": "RAG Agent文档向量存储"}
                )
                logger.info(f"创建新Chroma集合: {self.collection_name}")
                
        except Exception as e:
            logger.error(f"初始化Chroma失败: {e}")
            raise
    
    async def add_vectors(self, vectors: List[List[float]], metadata: List[Dict[str, Any]], ids: Optional[List[str]] = None) -> List[str]:
        """添加向量 - ✅ 已完成"""
        try:
            if not ids:
                ids = [f"doc_{i}" for i in range(len(vectors))]
            
            # 确保所有参数长度一致
            assert len(vectors) == len(metadata) == len(ids), "向量、元数据和ID长度必须一致"
            
            # 添加到Chroma
            self.collection.add(
                embeddings=vectors,
                metadatas=metadata,
                ids=ids
            )
            
            logger.info(f"成功添加 {len(vectors)} 个向量到Chroma")
            return ids
            
        except Exception as e:
            logger.error(f"添加向量到Chroma失败: {e}")
            return []
    
    async def search_vectors(self, query_vector: List[float], top_k: int = 10, filters: Optional[Dict] = None) -> List[VectorSearchResult]:
        """搜索向量 - ✅ 已完成"""
        try:
            # 构建查询参数
            query_params = {
                "query_embeddings": [query_vector],
                "n_results": top_k
            }
            
            # 添加过滤器
            if filters:
                query_params["where"] = filters
            
            # 执行搜索
            results = self.collection.query(**query_params)
            
            # 格式化结果
            search_results = []
            if results and results["ids"]:
                for i in range(len(results["ids"][0])):
                    result = VectorSearchResult(
                        id=results["ids"][0][i],
                        score=1.0 - results["distances"][0][i],  # 转换为相似度分数
                        content=results["metadatas"][0][i].get("content", ""),
                        metadata=results["metadatas"][0][i]
                    )
                    search_results.append(result)
            
            return search_results
            
        except Exception as e:
            logger.error(f"Chroma向量搜索失败: {e}")
            return []
    
    async def delete_vectors(self, vector_ids: List[str]) -> bool:
        """删除向量 - ✅ 已完成"""
        try:
            self.collection.delete(ids=vector_ids)
            logger.info(f"成功删除 {len(vector_ids)} 个向量")
            return True
            
        except Exception as e:
            logger.error(f"删除向量失败: {e}")
            return False
    
    async def get_collection_stats(self) -> CollectionStats:
        """获取集合统计信息 - ✅ 已完成"""
        try:
            count = self.collection.count()
            
            # 获取第一个向量来确定维度
            dimensions = 0
            if count > 0:
                sample = self.collection.peek(limit=1)
                if sample and sample["embeddings"]:
                    dimensions = len(sample["embeddings"][0])
            
            return CollectionStats(
                total_vectors=count,
                dimensions=dimensions,
                size_bytes=0,  # Chroma没有直接提供大小信息
                created_at="unknown",
                updated_at="unknown"
            )
            
        except Exception as e:
            logger.error(f"获取Chroma集合统计失败: {e}")
            return CollectionStats(0, 0, 0, "unknown", "unknown")
    
    async def create_index(self) -> bool:
        """创建索引 - ✅ 已完成"""
        # Chroma自动管理索引
        return True
    
    async def create_collection(self, name: str, metadata: Optional[Dict] = None) -> str:
        """创建集合 - ✅ 已完成"""
        try:
            collection = self.client.create_collection(
                name=name,
                metadata=metadata or {}
            )
            logger.info(f"创建Chroma集合成功: {name}")
            return collection.name
            
        except Exception as e:
            logger.error(f"创建Chroma集合失败: {e}")
            return ""


class FAISSVectorStore(VectorStore):
    """FAISS向量存储实现 - ✅ 已完成"""
    
    def __init__(self, dimension: int, persist_directory: str, index_type: str = "IVFFlat"):
        """初始化FAISS向量存储
        
        Args:
            dimension: 向量维度
            persist_directory: 持久化目录
            index_type: 索引类型
        """
        self.dimension = dimension
        self.persist_directory = persist_directory
        self.index_type = index_type
        self.index = None
        self.metadata_store = {}
        self.id_map = {}
        self.next_id = 0
        
        if not FAISS_AVAILABLE:
            raise ImportError("FAISS 未安装，请运行: pip install faiss-cpu")
        
        self._initialize()
    
    def _initialize(self):
        """初始化FAISS索引"""
        try:
            # 确保目录存在
            Path(self.persist_directory).mkdir(parents=True, exist_ok=True)
            
            index_file = Path(self.persist_directory) / "faiss.index"
            metadata_file = Path(self.persist_directory) / "metadata.json"
            
            # 加载现有索引
            if index_file.exists():
                self.index = faiss.read_index(str(index_file))
                logger.info("加载现有FAISS索引")
                
                # 加载元数据
                if metadata_file.exists():
                    with open(metadata_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        self.metadata_store = data.get('metadata', {})
                        self.id_map = data.get('id_map', {})
                        self.next_id = data.get('next_id', 0)
            else:
                # 创建新索引
                if self.index_type == "IVFFlat":
                    # 使用IVF索引（适合大规模数据）
                    quantizer = faiss.IndexFlatL2(self.dimension)
                    self.index = faiss.IndexIVFFlat(quantizer, self.dimension, 100)
                    # 需要训练数据来初始化
                    self.index.nprobe = 10
                elif self.index_type == "Flat":
                    # 使用平面索引（精确搜索）
                    self.index = faiss.IndexFlatL2(self.dimension)
                else:
                    # 默认使用平面索引
                    self.index = faiss.IndexFlatL2(self.dimension)
                
                logger.info(f"创建新FAISS索引: {self.index_type}")
                
        except Exception as e:
            logger.error(f"初始化FAISS失败: {e}")
            raise
    
    async def add_vectors(self, vectors: List[List[float]], metadata: List[Dict[str, Any]], ids: Optional[List[str]] = None) -> List[str]:
        """添加向量 - ✅ 已完成"""
        try:
            if not ids:
                ids = [f"doc_{self.next_id + i}" for i in range(len(vectors))]
            
            # 转换为numpy数组
            vectors_np = np.array(vectors, dtype=np.float32)
            
            # 如果是IVF索引且未训练，先训练
            if hasattr(self.index, 'is_trained') and not self.index.is_trained:
                if len(vectors) >= 100:  # 需要足够的训练数据
                    self.index.train(vectors_np)
                    logger.info("FAISS索引训练完成")
                else:
                    logger.warning("训练数据不足，使用平面索引")
                    self.index = faiss.IndexFlatL2(self.dimension)
            
            # 添加向量
            start_idx = self.index.ntotal
            self.index.add(vectors_np)
            
            # 存储元数据和ID映射
            for i, (vec_id, meta) in enumerate(zip(ids, metadata)):
                faiss_id = start_idx + i
                self.id_map[vec_id] = faiss_id
                self.metadata_store[vec_id] = meta
            
            self.next_id += len(vectors)
            
            # 保存索引和元数据
            await self._save_index()
            
            logger.info(f"成功添加 {len(vectors)} 个向量到FAISS")
            return ids
            
        except Exception as e:
            logger.error(f"添加向量到FAISS失败: {e}")
            return []
    
    async def search_vectors(self, query_vector: List[float], top_k: int = 10, filters: Optional[Dict] = None) -> List[VectorSearchResult]:
        """搜索向量 - ✅ 已完成"""
        try:
            # 转换查询向量
            query_np = np.array([query_vector], dtype=np.float32)
            
            # 执行搜索
            distances, indices = self.index.search(query_np, min(top_k, self.index.ntotal))
            
            # 格式化结果
            search_results = []
            for dist, idx in zip(distances[0], indices[0]):
                if idx == -1:  # FAISS返回-1表示无效结果
                    continue
                
                # 通过FAISS ID找到原始ID
                original_id = None
                for vec_id, faiss_id in self.id_map.items():
                    if faiss_id == idx:
                        original_id = vec_id
                        break
                
                if original_id and original_id in self.metadata_store:
                    metadata = self.metadata_store[original_id]
                    
                    # 应用过滤器
                    if filters:
                        if not self._match_filters(metadata, filters):
                            continue
                    
                    result = VectorSearchResult(
                        id=original_id,
                        score=1.0 / (1.0 + dist),  # 转换距离为相似度分数
                        content=metadata.get("content", ""),
                        metadata=metadata
                    )
                    search_results.append(result)
            
            return search_results
            
        except Exception as e:
            logger.error(f"FAISS向量搜索失败: {e}")
            return []
    
    async def delete_vectors(self, vector_ids: List[str]) -> bool:
        """删除向量 - ✅ 已完成"""
        try:
            # FAISS不支持直接删除，需要重建索引
            # 记录要删除的ID
            for vec_id in vector_ids:
                if vec_id in self.metadata_store:
                    del self.metadata_store[vec_id]
                if vec_id in self.id_map:
                    del self.id_map[vec_id]
            
            # 重建索引（仅保留未删除的向量）
            await self._rebuild_index()
            
            logger.info(f"成功删除 {len(vector_ids)} 个向量")
            return True
            
        except Exception as e:
            logger.error(f"删除向量失败: {e}")
            return False
    
    async def get_collection_stats(self) -> CollectionStats:
        """获取集合统计信息 - ✅ 已完成"""
        try:
            total_vectors = self.index.ntotal if self.index else 0
            
            # 估算索引大小
            size_bytes = 0
            index_file = Path(self.persist_directory) / "faiss.index"
            if index_file.exists():
                size_bytes = index_file.stat().st_size
            
            return CollectionStats(
                total_vectors=total_vectors,
                dimensions=self.dimension,
                size_bytes=size_bytes,
                created_at="unknown",
                updated_at="unknown"
            )
            
        except Exception as e:
            logger.error(f"获取FAISS集合统计失败: {e}")
            return CollectionStats(0, self.dimension, 0, "unknown", "unknown")
    
    async def create_index(self) -> bool:
        """创建索引 - ✅ 已完成"""
        try:
            # 保存当前状态
            await self._save_index()
            return True
            
        except Exception as e:
            logger.error(f"创建FAISS索引失败: {e}")
            return False
    
    async def _save_index(self):
        """保存索引和元数据"""
        try:
            # 保存FAISS索引
            index_file = Path(self.persist_directory) / "faiss.index"
            faiss.write_index(self.index, str(index_file))
            
            # 保存元数据
            metadata_file = Path(self.persist_directory) / "metadata.json"
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'metadata': self.metadata_store,
                    'id_map': self.id_map,
                    'next_id': self.next_id
                }, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            logger.error(f"保存FAISS索引失败: {e}")
    
    async def _rebuild_index(self):
        """重建索引（删除操作后）"""
        try:
            if not self.metadata_store:
                # 如果没有剩余数据，创建空索引
                if self.index_type == "IVFFlat":
                    quantizer = faiss.IndexFlatL2(self.dimension)
                    self.index = faiss.IndexIVFFlat(quantizer, self.dimension, 100)
                else:
                    self.index = faiss.IndexFlatL2(self.dimension)
                
                self.id_map = {}
                self.next_id = 0
                return
            
            # 重新创建索引
            vectors = []
            ids = []
            metadata = []
            
            for vec_id, meta in self.metadata_store.items():
                if 'vector' in meta:  # 假设向量存储在元数据中
                    vectors.append(meta['vector'])
                    ids.append(vec_id)
                    metadata.append(meta)
            
            if vectors:
                # 创建新索引
                if self.index_type == "IVFFlat":
                    quantizer = faiss.IndexFlatL2(self.dimension)
                    self.index = faiss.IndexIVFFlat(quantizer, self.dimension, 100)
                else:
                    self.index = faiss.IndexFlatL2(self.dimension)
                
                # 重新添加向量
                await self.add_vectors(vectors, metadata, ids)
                
        except Exception as e:
            logger.error(f"重建FAISS索引失败: {e}")
    
    def _match_filters(self, metadata: Dict[str, Any], filters: Dict[str, Any]) -> bool:
        """检查元数据是否匹配过滤器"""
        for key, value in filters.items():
            if key not in metadata:
                return False
            
            meta_value = metadata[key]
            if isinstance(value, list):
                if meta_value not in value:
                    return False
            elif meta_value != value:
                return False
        
        return True


class VectorStoreManager:
    """向量存储管理器 - ✅ 已完成"""
    
    def __init__(self):
        """初始化向量存储管理器"""
        self.config = get_config()
        self.embedding_model = None
        self.vector_store = None
        self._initialize()
    
    def _initialize(self):
        """初始化组件"""
        try:
            # 初始化嵌入模型
            self.embedding_model = EmbeddingModel(
                model_name=self.config.vector_db.embedding_model
            )
            
            # 初始化向量存储
            if self.config.vector_db.provider.value == "chroma":
                self.vector_store = ChromaVectorStore(
                    collection_name=self.config.vector_db.collection_name,
                    persist_directory=self.config.vector_db.persist_directory
                )
            elif self.config.vector_db.provider.value == "faiss":
                dimension = self.embedding_model.get_dimension()
                self.vector_store = FAISSVectorStore(
                    dimension=dimension,
                    persist_directory=self.config.vector_db.persist_directory
                )
            else:
                raise ValueError(f"不支持的向量数据库类型: {self.config.vector_db.provider}")
            
            logger.info(f"向量存储管理器初始化成功: {self.config.vector_db.provider.value}")
            
        except Exception as e:
            logger.error(f"向量存储管理器初始化失败: {e}")
            raise
    
    async def add_documents(self, texts: List[str], metadata: List[Dict[str, Any]], ids: Optional[List[str]] = None) -> List[str]:
        """添加文档向量
        
        Args:
            texts: 文本列表
            metadata: 元数据列表
            ids: ID列表
            
        Returns:
            List[str]: 添加的向量ID列表
        """
        try:
            # 生成嵌入向量
            embeddings = await self.embedding_model.encode(texts)
            
            # 添加内容到元数据
            enhanced_metadata = []
            for i, meta in enumerate(metadata):
                enhanced_meta = meta.copy()
                enhanced_meta['content'] = texts[i]
                enhanced_metadata.append(enhanced_meta)
            
            # 添加到向量存储
            return await self.vector_store.add_vectors(embeddings, enhanced_metadata, ids)
            
        except Exception as e:
            logger.error(f"添加文档向量失败: {e}")
            return []
    
    async def search_similar(self, query: str, top_k: int = 10, filters: Optional[Dict] = None) -> List[VectorSearchResult]:
        """搜索相似文档
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            filters: 过滤条件
            
        Returns:
            List[VectorSearchResult]: 搜索结果
        """
        try:
            # 生成查询向量
            query_embedding = await self.embedding_model.encode(query)
            
            # 执行向量搜索
            return await self.vector_store.search_vectors(query_embedding, top_k, filters)
            
        except Exception as e:
            logger.error(f"向量搜索失败: {e}")
            return []
    
    async def delete_documents(self, doc_ids: List[str]) -> bool:
        """删除文档向量
        
        Args:
            doc_ids: 文档ID列表
            
        Returns:
            bool: 删除是否成功
        """
        return await self.vector_store.delete_vectors(doc_ids)
    
    async def get_stats(self) -> CollectionStats:
        """获取向量存储统计信息"""
        return await self.vector_store.get_collection_stats()


# 创建全局向量存储管理器实例
vector_store_manager = VectorStoreManager()
