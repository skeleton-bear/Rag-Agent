"""
文件服务 - ✅ 已完成
文件索引、监控和基础操作服务
"""

import os
import asyncio
import sqlite3
import aiosqlite
from pathlib import Path
from typing import List, Dict, Any, Optional, Set
from datetime import datetime
import json

from ..models.file_models import FileInfo, FileMetadata, FileTree, IndexingResult
from ..core.document_processor import document_processor
from ..utils.file_utils import (
    get_file_info, get_file_type, safe_file_move, safe_file_delete,
    find_duplicate_files
)
from ..utils.config import get_config
from loguru import logger


class FileService:
    """文件服务类 - ✅ 已完成"""
    
    def __init__(self):
        """初始化文件服务"""
        self.config = get_config()
        self.db_path = Path(self.config.database.url.replace("sqlite+aiosqlite:///", ""))
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._indexed_files: Set[str] = set()
        self._initialize_database()
    
    def _initialize_database(self):
        """初始化数据库"""
        try:
            # 创建文件索引表
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS file_index (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_path TEXT UNIQUE NOT NULL,
                    file_name TEXT NOT NULL,
                    file_type TEXT,
                    mime_type TEXT,
                    size INTEGER,
                    created_at TIMESTAMP,
                    modified_at TIMESTAMP,
                    indexed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    content_hash TEXT,
                    metadata TEXT
                )
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_file_path ON file_index(file_path)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_file_type ON file_index(file_type)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_modified_at ON file_index(modified_at)
            """)
            
            conn.commit()
            conn.close()
            
            logger.info("文件服务数据库初始化完成")
            
        except Exception as e:
            logger.error(f"文件服务数据库初始化失败: {e}")
            raise
    
    async def index_directory(self, directory_path: str, recursive: bool = True) -> IndexingResult:
        """索引目录下的文件 - ✅ 已完成
        
        Args:
            directory_path: 目录路径
            recursive: 是否递归索引
            
        Returns:
            IndexingResult: 索引结果
        """
        start_time = datetime.now()
        result = IndexingResult(
            success=True,
            total_files=0,
            indexed_files=0,
            failed_files=0,
            errors=[],
            duration=0.0
        )
        
        try:
            directory = Path(directory_path)
            if not directory.exists() or not directory.is_dir():
                result.success = False
                result.add_error(f"目录不存在或不是有效目录: {directory_path}")
                return result
            
            # 收集所有文件
            files_to_index = []
            
            if recursive:
                for file_path in directory.rglob("*"):
                    if file_path.is_file():
                        files_to_index.append(str(file_path))
            else:
                for file_path in directory.iterdir():
                    if file_path.is_file():
                        files_to_index.append(str(file_path))
            
            result.total_files = len(files_to_index)
            
            # 批量索引文件
            batch_size = 50
            for i in range(0, len(files_to_index), batch_size):
                batch = files_to_index[i:i + batch_size]
                await self._index_file_batch(batch, result)
            
            result.duration = (datetime.now() - start_time).total_seconds()
            logger.info(f"目录索引完成: {directory_path}, 成功: {result.indexed_files}/{result.total_files}")
            
        except Exception as e:
            result.success = False
            result.add_error(f"索引目录时出错: {str(e)}")
            logger.error(f"索引目录失败: {e}")
        
        return result
    
    async def _index_file_batch(self, file_paths: List[str], result: IndexingResult):
        """批量索引文件"""
        async with aiosqlite.connect(self.db_path) as db:
            for file_path in file_paths:
                try:
                    # 检查文件是否已索引且未修改
                    if await self._is_file_indexed_and_current(file_path, db):
                        result.add_success()
                        continue
                    
                    # 获取文件信息
                    file_info = get_file_info(file_path)
                    if not file_info["exists"]:
                        result.add_error(f"文件不存在: {file_path}")
                        continue
                    
                    # 提取元数据
                    metadata = await document_processor.extract_metadata(file_path)
                    
                    # 插入或更新数据库
                    await self._upsert_file_index(file_path, file_info, metadata, db)
                    
                    self._indexed_files.add(file_path)
                    result.add_success()
                    
                except Exception as e:
                    result.add_error(f"索引文件失败 {file_path}: {str(e)}")
                    logger.error(f"索引文件失败 {file_path}: {e}")
            
            await db.commit()
    
    async def _is_file_indexed_and_current(self, file_path: str, db: aiosqlite.Connection) -> bool:
        """检查文件是否已索引且是最新的"""
        try:
            cursor = await db.execute(
                "SELECT modified_at FROM file_index WHERE file_path = ?",
                (file_path,)
            )
            row = await cursor.fetchone()
            
            if not row:
                return False
            
            # 检查文件修改时间
            file_stat = os.stat(file_path)
            db_modified = datetime.fromisoformat(row[0])
            file_modified = datetime.fromtimestamp(file_stat.st_mtime)
            
            return file_modified <= db_modified
            
        except (OSError, ValueError):
            return False
    
    async def _upsert_file_index(self, file_path: str, file_info: Dict[str, Any], 
                                metadata: FileMetadata, db: aiosqlite.Connection):
        """插入或更新文件索引"""
        await db.execute("""
            INSERT OR REPLACE INTO file_index 
            (file_path, file_name, file_type, mime_type, size, created_at, modified_at, 
             content_hash, metadata, indexed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (
            file_path,
            file_info["name"],
            file_info["extension"],
            file_info["mime_type"],
            file_info["size"],
            file_info["created_time"].isoformat() if file_info["created_time"] else None,
            file_info["modified_time"].isoformat() if file_info["modified_time"] else None,
            metadata.content_hash,
            json.dumps(metadata.to_dict())
        ))
    
    async def update_file_index(self, file_path: str) -> bool:
        """更新单个文件的索引 - ✅ 已完成
        
        Args:
            file_path: 文件路径
            
        Returns:
            bool: 更新是否成功
        """
        try:
            # 创建单文件索引结果
            result = IndexingResult(
                success=True,
                total_files=1,
                indexed_files=0,
                failed_files=0
            )
            
            await self._index_file_batch([file_path], result)
            
            logger.info(f"文件索引更新完成: {file_path}")
            return result.success and result.indexed_files > 0
            
        except Exception as e:
            logger.error(f"更新文件索引失败 {file_path}: {e}")
            return False
    
    async def get_file_metadata(self, file_path: str) -> Optional[FileMetadata]:
        """获取文件元数据 - ✅ 已完成
        
        Args:
            file_path: 文件路径
            
        Returns:
            FileMetadata: 文件元数据对象
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    "SELECT metadata FROM file_index WHERE file_path = ?",
                    (file_path,)
                )
                row = await cursor.fetchone()
                
                if row and row[0]:
                    metadata_dict = json.loads(row[0])
                    return FileMetadata(**metadata_dict)
                
                # 如果数据库中没有，直接提取
                return await document_processor.extract_metadata(file_path)
                
        except Exception as e:
            logger.error(f"获取文件元数据失败 {file_path}: {e}")
            return None
    
    async def search_files(self, query: str, filters: Optional[Dict[str, Any]] = None) -> List[FileInfo]:
        """搜索文件 - ✅ 已完成
        
        Args:
            query: 搜索查询
            filters: 搜索过滤器
            
        Returns:
            List[FileInfo]: 文件信息列表
        """
        try:
            sql = """
                SELECT file_path, file_name, file_type, mime_type, size, 
                       created_at, modified_at, metadata
                FROM file_index 
                WHERE 1=1
            """
            params = []
            
            # 添加文本搜索条件
            if query:
                sql += " AND (file_name LIKE ? OR file_path LIKE ?)"
                params.extend([f"%{query}%", f"%{query}%"])
            
            # 添加过滤条件
            if filters:
                if "file_types" in filters and filters["file_types"]:
                    placeholders = ",".join("?" * len(filters["file_types"]))
                    sql += f" AND file_type IN ({placeholders})"
                    params.extend(filters["file_types"])
                
                if "date_range" in filters and filters["date_range"]:
                    date_range = filters["date_range"]
                    if "start" in date_range:
                        sql += " AND modified_at >= ?"
                        params.append(date_range["start"])
                    if "end" in date_range:
                        sql += " AND modified_at <= ?"
                        params.append(date_range["end"])
                
                if "size_range" in filters and filters["size_range"]:
                    size_range = filters["size_range"]
                    if "min" in size_range:
                        sql += " AND size >= ?"
                        params.append(size_range["min"])
                    if "max" in size_range:
                        sql += " AND size <= ?"
                        params.append(size_range["max"])
            
            sql += " ORDER BY modified_at DESC LIMIT 100"
            
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(sql, params)
                rows = await cursor.fetchall()
                
                files = []
                for row in rows:
                    try:
                        metadata = json.loads(row[7]) if row[7] else {}
                        
                        file_info = FileInfo(
                            id=str(hash(row[0])),  # 使用路径哈希作为ID
                            name=row[1],
                            path=row[0],
                            size=row[4] or 0,
                            mime_type=row[3] or "unknown",
                            created_at=datetime.fromisoformat(row[5]) if row[5] else datetime.now(),
                            modified_at=datetime.fromisoformat(row[6]) if row[6] else datetime.now(),
                            metadata=metadata
                        )
                        files.append(file_info)
                        
                    except Exception as e:
                        logger.error(f"解析文件信息失败: {e}")
                        continue
                
                logger.info(f"文件搜索完成，找到 {len(files)} 个结果")
                return files
                
        except Exception as e:
            logger.error(f"文件搜索失败: {e}")
            return []
    
    async def get_file_tree(self, root_path: str, max_depth: int = 3) -> Optional[FileTree]:
        """获取文件树结构 - ✅ 已完成
        
        Args:
            root_path: 根路径
            max_depth: 最大深度
            
        Returns:
            FileTree: 文件树对象
        """
        try:
            # 使用FileTree类的from_path方法
            return FileTree.from_path(root_path, max_depth)
            
        except Exception as e:
            logger.error(f"获取文件树失败 {root_path}: {e}")
            return None
    
    async def move_file(self, source: str, destination: str) -> bool:
        """移动文件 - ✅ 已完成
        
        Args:
            source: 源路径
            destination: 目标路径
            
        Returns:
            bool: 操作是否成功
        """
        try:
            success = safe_file_move(source, destination, overwrite=False)
            
            if success:
                # 更新数据库索引
                async with aiosqlite.connect(self.db_path) as db:
                    await db.execute(
                        "UPDATE file_index SET file_path = ?, file_name = ? WHERE file_path = ?",
                        (destination, Path(destination).name, source)
                    )
                    await db.commit()
                
                logger.info(f"文件移动成功: {source} -> {destination}")
            
            return success
            
        except Exception as e:
            logger.error(f"文件移动失败: {e}")
            return False
    
    async def delete_file(self, file_path: str) -> bool:
        """删除文件 - ✅ 已完成
        
        Args:
            file_path: 文件路径
            
        Returns:
            bool: 删除是否成功
        """
        try:
            success = safe_file_delete(file_path)
            
            if success:
                # 从数据库删除索引
                async with aiosqlite.connect(self.db_path) as db:
                    await db.execute(
                        "DELETE FROM file_index WHERE file_path = ?",
                        (file_path,)
                    )
                    await db.commit()
                
                # 从内存中移除
                self._indexed_files.discard(file_path)
                
                logger.info(f"文件删除成功: {file_path}")
            
            return success
            
        except Exception as e:
            logger.error(f"文件删除失败: {e}")
            return False
    
    async def get_recent_files(self, limit: int = 20) -> List[FileInfo]:
        """获取最近访问的文件 - ✅ 已完成
        
        Args:
            limit: 文件数量限制
            
        Returns:
            List[FileInfo]: 最近文件列表
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute("""
                    SELECT file_path, file_name, file_type, mime_type, size, 
                           created_at, modified_at, metadata
                    FROM file_index 
                    ORDER BY modified_at DESC 
                    LIMIT ?
                """, (limit,))
                
                rows = await cursor.fetchall()
                
                files = []
                for row in rows:
                    try:
                        metadata = json.loads(row[7]) if row[7] else {}
                        
                        file_info = FileInfo(
                            id=str(hash(row[0])),
                            name=row[1],
                            path=row[0],
                            size=row[4] or 0,
                            mime_type=row[3] or "unknown",
                            created_at=datetime.fromisoformat(row[5]) if row[5] else datetime.now(),
                            modified_at=datetime.fromisoformat(row[6]) if row[6] else datetime.now(),
                            metadata=metadata
                        )
                        files.append(file_info)
                        
                    except Exception as e:
                        logger.error(f"解析最近文件失败: {e}")
                        continue
                
                return files
                
        except Exception as e:
            logger.error(f"获取最近文件失败: {e}")
            return []
    
    async def find_duplicates(self, directory: str) -> Dict[str, List[str]]:
        """查找重复文件 - ✅ 已完成
        
        Args:
            directory: 搜索目录
            
        Returns:
            Dict[str, List[str]]: 重复文件映射
        """
        try:
            return find_duplicate_files(directory)
            
        except Exception as e:
            logger.error(f"查找重复文件失败: {e}")
            return {}
    
    async def organize_files_by_type(self, source_dir: str, target_dir: str) -> Dict[str, int]:
        """按类型整理文件 - ✅ 已完成
        
        Args:
            source_dir: 源目录
            target_dir: 目标目录
            
        Returns:
            Dict[str, int]: 整理统计
        """
        try:
            source_path = Path(source_dir)
            target_path = Path(target_dir)
            
            if not source_path.exists():
                return {"error": "源目录不存在"}
            
            target_path.mkdir(parents=True, exist_ok=True)
            
            # 文件类型到目录的映射
            type_dirs = {
                "documents": ["txt", "doc", "docx", "pdf", "rtf"],
                "images": ["jpg", "jpeg", "png", "gif", "bmp", "tiff"],
                "videos": ["mp4", "avi", "mkv", "mov", "wmv", "flv"],
                "audio": ["mp3", "wav", "flac", "aac", "ogg"],
                "archives": ["zip", "rar", "7z", "tar", "gz"],
                "code": ["py", "js", "html", "css", "java", "cpp", "c"],
                "others": []
            }
            
            stats = {category: 0 for category in type_dirs.keys()}
            
            # 遍历源目录中的文件
            for file_path in source_path.iterdir():
                if not file_path.is_file():
                    continue
                
                file_ext = file_path.suffix.lower().lstrip('.')
                
                # 确定文件类型类别
                category = "others"
                for cat, extensions in type_dirs.items():
                    if file_ext in extensions:
                        category = cat
                        break
                
                # 创建目标目录
                category_dir = target_path / category
                category_dir.mkdir(exist_ok=True)
                
                # 移动文件
                target_file = category_dir / file_path.name
                
                # 处理同名文件
                counter = 1
                while target_file.exists():
                    name_part = file_path.stem
                    ext_part = file_path.suffix
                    target_file = category_dir / f"{name_part}_{counter}{ext_part}"
                    counter += 1
                
                # 移动文件
                success = await self.move_file(str(file_path), str(target_file))
                if success:
                    stats[category] += 1
            
            logger.info(f"文件整理完成: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"文件整理失败: {e}")
            return {"error": str(e)}
    
    async def get_storage_stats(self) -> Dict[str, Any]:
        """获取存储统计信息 - ✅ 已完成
        
        Returns:
            Dict[str, Any]: 存储统计
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                # 总文件数
                cursor = await db.execute("SELECT COUNT(*) FROM file_index")
                total_files = (await cursor.fetchone())[0]
                
                # 总大小
                cursor = await db.execute("SELECT SUM(size) FROM file_index WHERE size IS NOT NULL")
                total_size = (await cursor.fetchone())[0] or 0
                
                # 按类型统计
                cursor = await db.execute("""
                    SELECT file_type, COUNT(*), SUM(size)
                    FROM file_index 
                    WHERE file_type IS NOT NULL
                    GROUP BY file_type
                    ORDER BY COUNT(*) DESC
                """)
                type_stats = await cursor.fetchall()
                
                # 最近索引的文件
                cursor = await db.execute("""
                    SELECT COUNT(*) FROM file_index 
                    WHERE indexed_at >= datetime('now', '-1 day')
                """)
                recent_indexed = (await cursor.fetchone())[0]
                
                return {
                    "total_files": total_files,
                    "total_size": total_size,
                    "total_size_mb": round(total_size / (1024 * 1024), 2),
                    "type_distribution": [
                        {
                            "type": row[0],
                            "count": row[1],
                            "size": row[2] or 0
                        }
                        for row in type_stats
                    ],
                    "recently_indexed": recent_indexed,
                    "indexed_files_count": len(self._indexed_files)
                }
                
        except Exception as e:
            logger.error(f"获取存储统计失败: {e}")
            return {"error": str(e)}


# 创建全局文件服务实例
file_service = FileService()

