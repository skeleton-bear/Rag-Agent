"""
文件管理Agent - ✅ 已完成
处理文件操作和管理相关的智能任务
"""

import asyncio
import shutil
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta

from ..models.file_models import FileOperation, OperationResult, FileOrganizationPlan
from ..services.file_service import FileService
from ..services.llm_service import LLMService
from ..utils.file_utils import safe_file_move, safe_file_delete, get_file_info
from ..utils.config import get_config
from loguru import logger


@dataclass
class FileAnalysis:
    """文件分析结果 - ✅ 已完成"""
    file_path: str
    file_type: str
    importance_score: float
    tags: List[str]
    suggested_location: str
    metadata: Dict[str, Any]


@dataclass
class OrganizationStrategy:
    """整理策略 - ✅ 已完成"""
    strategy_type: str  # by_type, by_date, by_project, custom
    target_directory: str
    rules: Dict[str, Any]
    estimated_operations: int


class FileManagerAgent:
    """文件管理Agent类 - ✅ 已完成"""
    
    def __init__(self, file_service: FileService, llm_service: LLMService):
        """初始化文件管理Agent
        
        Args:
            file_service: 文件服务实例
            llm_service: LLM服务实例
        """
        self.file_service = file_service
        self.llm_service = llm_service
        self.config = get_config()
        
        # 文件类型分类规则
        self.file_categories = {
            "documents": {
                "extensions": [".txt", ".doc", ".docx", ".pdf", ".rtf", ".odt"],
                "directory": "Documents"
            },
            "images": {
                "extensions": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".svg"],
                "directory": "Images"
            },
            "videos": {
                "extensions": [".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm"],
                "directory": "Videos"
            },
            "audio": {
                "extensions": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"],
                "directory": "Audio"
            },
            "archives": {
                "extensions": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2"],
                "directory": "Archives"
            },
            "code": {
                "extensions": [".py", ".js", ".html", ".css", ".java", ".cpp", ".c", ".go", ".rs"],
                "directory": "Code"
            },
            "spreadsheets": {
                "extensions": [".xls", ".xlsx", ".csv", ".ods"],
                "directory": "Spreadsheets"
            },
            "presentations": {
                "extensions": [".ppt", ".pptx", ".odp"],
                "directory": "Presentations"
            }
        }
        
        # 重要文件标识符
        self.important_indicators = [
            "重要", "important", "final", "最终", "backup", "备份",
            "master", "主", "原始", "original", "template", "模板"
        ]
    
    async def analyze_file_operations(self, operation_requests: List[str]) -> List[FileOperation]:
        """分析文件操作请求 - ✅ 已完成
        
        Args:
            operation_requests: 操作请求描述列表
            
        Returns:
            List[FileOperation]: 文件操作列表
        """
        try:
            operations = []
            
            for request in operation_requests:
                # 使用LLM分析操作意图
                operation = await self._parse_operation_request(request)
                if operation:
                    operations.append(operation)
            
            logger.info(f"分析了 {len(operation_requests)} 个操作请求，生成 {len(operations)} 个操作")
            return operations
            
        except Exception as e:
            logger.error(f"分析文件操作失败: {e}")
            return []
    
    async def execute_file_operation(self, operation: FileOperation) -> OperationResult:
        """执行文件操作 - ✅ 已完成
        
        Args:
            operation: 文件操作对象
            
        Returns:
            OperationResult: 操作结果
        """
        try:
            logger.info(f"执行文件操作: {operation.operation_type} - {operation.source_path}")
            
            if operation.operation_type == "move":
                return await self._execute_move_operation(operation)
            elif operation.operation_type == "copy":
                return await self._execute_copy_operation(operation)
            elif operation.operation_type == "delete":
                return await self._execute_delete_operation(operation)
            elif operation.operation_type == "rename":
                return await self._execute_rename_operation(operation)
            elif operation.operation_type == "organize":
                return await self._execute_organize_operation(operation)
            else:
                return OperationResult(
                    success=False,
                    message=f"不支持的操作类型: {operation.operation_type}",
                    details={}
                )
                
        except Exception as e:
            logger.error(f"执行文件操作失败: {e}")
            return OperationResult(
                success=False,
                message=f"操作执行失败: {str(e)}",
                details={"error": str(e)}
            )
    
    async def batch_execute_operations(self, operations: List[FileOperation]) -> List[OperationResult]:
        """批量执行文件操作 - ✅ 已完成
        
        Args:
            operations: 文件操作列表
            
        Returns:
            List[OperationResult]: 操作结果列表
        """
        try:
            results = []
            
            # 按优先级排序操作
            sorted_operations = sorted(operations, key=lambda op: op.priority, reverse=True)
            
            # 执行操作
            for operation in sorted_operations:
                try:
                    result = await self.execute_file_operation(operation)
                    results.append(result)
                    
                    # 如果操作失败且是关键操作，可能需要停止
                    if not result.success and operation.priority > 8:
                        logger.warning(f"关键操作失败，继续执行其他操作: {operation.operation_type}")
                    
                except Exception as e:
                    logger.error(f"批量操作中的单个操作失败: {e}")
                    results.append(OperationResult(
                        success=False,
                        message=f"操作失败: {str(e)}",
                        details={"error": str(e)}
                    ))
            
            # 统计结果
            success_count = sum(1 for r in results if r.success)
            logger.info(f"批量操作完成: {success_count}/{len(results)} 成功")
            
            return results
            
        except Exception as e:
            logger.error(f"批量执行操作失败: {e}")
            return [OperationResult(
                success=False,
                message=f"批量操作失败: {str(e)}",
                details={"error": str(e)}
            )]
    
    async def analyze_file_for_organization(self, file_path: str) -> FileAnalysis:
        """分析文件用于整理 - ✅ 已完成
        
        Args:
            file_path: 文件路径
            
        Returns:
            FileAnalysis: 文件分析结果
        """
        try:
            # 获取基本文件信息
            file_info = get_file_info(file_path)
            if not file_info["exists"]:
                raise FileNotFoundError(f"文件不存在: {file_path}")
            
            # 获取文件元数据
            metadata = await self.file_service.get_file_metadata(file_path)
            
            # 确定文件类型
            file_type = self._categorize_file(file_path)
            
            # 计算重要性分数
            importance_score = self._calculate_importance_score(file_path, file_info, metadata)
            
            # 生成标签
            tags = await self._generate_file_tags(file_path, metadata)
            
            # 建议存放位置
            suggested_location = self._suggest_file_location(file_path, file_type, tags)
            
            analysis = FileAnalysis(
                file_path=file_path,
                file_type=file_type,
                importance_score=importance_score,
                tags=tags,
                suggested_location=suggested_location,
                metadata=metadata.to_dict() if metadata else {}
            )
            
            logger.debug(f"文件分析完成: {file_path} -> {file_type}")
            return analysis
            
        except Exception as e:
            logger.error(f"文件分析失败 {file_path}: {e}")
            # 返回基础分析
            return FileAnalysis(
                file_path=file_path,
                file_type="unknown",
                importance_score=0.5,
                tags=[],
                suggested_location="Others",
                metadata={}
            )
    
    async def create_organization_plan(self, directory: str, strategy: OrganizationStrategy) -> FileOrganizationPlan:
        """创建文件整理计划 - ✅ 已完成
        
        Args:
            directory: 要整理的目录
            strategy: 整理策略
            
        Returns:
            FileOrganizationPlan: 整理计划
        """
        try:
            # 扫描目录中的文件
            source_path = Path(directory)
            if not source_path.exists():
                raise FileNotFoundError(f"目录不存在: {directory}")
            
            # 收集所有文件
            all_files = []
            for file_path in source_path.rglob("*"):
                if file_path.is_file():
                    all_files.append(str(file_path))
            
            # 分析每个文件
            file_analyses = []
            batch_size = 20
            
            for i in range(0, len(all_files), batch_size):
                batch = all_files[i:i + batch_size]
                batch_analyses = await asyncio.gather(*[
                    self.analyze_file_for_organization(file_path) 
                    for file_path in batch
                ], return_exceptions=True)
                
                # 过滤异常结果
                for analysis in batch_analyses:
                    if isinstance(analysis, FileAnalysis):
                        file_analyses.append(analysis)
            
            # 根据策略创建操作计划
            operations = await self._create_operations_from_strategy(file_analyses, strategy)
            
            # 计算预期效果
            estimated_space_saved = self._estimate_space_savings(operations)
            
            plan = FileOrganizationPlan(
                source_directory=directory,
                strategy=strategy.strategy_type,
                operations=operations,
                estimated_time=len(operations) * 2,  # 估计每个操作2秒
                estimated_space_saved=estimated_space_saved
            )
            
            logger.info(f"创建整理计划完成: {len(operations)} 个操作")
            return plan
            
        except Exception as e:
            logger.error(f"创建整理计划失败: {e}")
            return FileOrganizationPlan(
                source_directory=directory,
                strategy=strategy.strategy_type,
                operations=[],
                estimated_time=0,
                estimated_space_saved=0
            )
    
    async def execute_organization_plan(self, plan: FileOrganizationPlan) -> List[OperationResult]:
        """执行整理计划 - ✅ 已完成
        
        Args:
            plan: 整理计划
            
        Returns:
            List[OperationResult]: 执行结果列表
        """
        try:
            logger.info(f"开始执行整理计划: {len(plan.operations)} 个操作")
            
            # 创建必要的目录
            await self._ensure_target_directories(plan.operations)
            
            # 批量执行操作
            results = await self.batch_execute_operations(plan.operations)
            
            # 统计执行结果
            success_count = sum(1 for r in results if r.success)
            logger.info(f"整理计划执行完成: {success_count}/{len(results)} 成功")
            
            return results
            
        except Exception as e:
            logger.error(f"执行整理计划失败: {e}")
            return [OperationResult(
                success=False,
                message=f"计划执行失败: {str(e)}",
                details={"error": str(e)}
            )]
    
    async def suggest_cleanup_actions(self, directory: str) -> List[str]:
        """建议清理操作 - ✅ 已完成
        
        Args:
            directory: 目录路径
            
        Returns:
            List[str]: 清理建议列表
        """
        try:
            suggestions = []
            dir_path = Path(directory)
            
            if not dir_path.exists():
                return ["目录不存在"]
            
            # 1. 查找重复文件
            duplicates = await self.file_service.find_duplicates(directory)
            if duplicates:
                suggestions.append(f"发现 {len(duplicates)} 组重复文件，建议删除重复项")
            
            # 2. 查找大文件
            large_files = []
            for file_path in dir_path.rglob("*"):
                if file_path.is_file():
                    file_size = file_path.stat().st_size
                    if file_size > 100 * 1024 * 1024:  # 100MB
                        large_files.append(file_path)
            
            if large_files:
                total_size = sum(f.stat().st_size for f in large_files)
                suggestions.append(f"发现 {len(large_files)} 个大文件 (总计 {total_size // (1024*1024)} MB)，建议review是否需要")
            
            # 3. 查找临时文件
            temp_patterns = ["*.tmp", "*.temp", "*~", ".DS_Store", "Thumbs.db"]
            temp_files = []
            for pattern in temp_patterns:
                temp_files.extend(dir_path.rglob(pattern))
            
            if temp_files:
                suggestions.append(f"发现 {len(temp_files)} 个临时文件，建议删除")
            
            # 4. 查找空目录
            empty_dirs = []
            for dir_path in dir_path.rglob("*"):
                if dir_path.is_dir() and not any(dir_path.iterdir()):
                    empty_dirs.append(dir_path)
            
            if empty_dirs:
                suggestions.append(f"发现 {len(empty_dirs)} 个空目录，建议删除")
            
            # 5. 查找旧文件
            old_threshold = datetime.now() - timedelta(days=365)  # 1年前
            old_files = []
            for file_path in dir_path.rglob("*"):
                if file_path.is_file():
                    mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
                    if mtime < old_threshold:
                        old_files.append(file_path)
            
            if old_files:
                suggestions.append(f"发现 {len(old_files)} 个超过1年未修改的文件，建议archive")
            
            if not suggestions:
                suggestions.append("目录状态良好，无需特殊清理")
            
            logger.info(f"清理建议生成完成: {len(suggestions)} 条建议")
            return suggestions
            
        except Exception as e:
            logger.error(f"生成清理建议失败: {e}")
            return [f"分析失败: {str(e)}"]
    
    # 私有辅助方法
    
    async def _parse_operation_request(self, request: str) -> Optional[FileOperation]:
        """解析操作请求"""
        try:
            parse_prompt = f"""
            解析以下文件操作请求，提取操作信息：
            
            请求: {request}
            
            请识别：
            1. 操作类型 (move, copy, delete, rename, organize)
            2. 源路径
            3. 目标路径（如果适用）
            4. 优先级 (1-10)
            
            请按JSON格式返回：
            {{
                "operation_type": "操作类型",
                "source_path": "源路径",
                "target_path": "目标路径",
                "priority": 优先级,
                "description": "操作描述"
            }}
            """
            
            response = await self.llm_service.chat_completion([
                {"role": "system", "content": "你是一个文件操作分析专家。"},
                {"role": "user", "content": parse_prompt}
            ])
            
            # 解析JSON响应
            import json
            try:
                operation_data = json.loads(response.strip())
                
                return FileOperation(
                    operation_type=operation_data.get("operation_type", "move"),
                    source_path=operation_data.get("source_path", ""),
                    target_path=operation_data.get("target_path", ""),
                    priority=operation_data.get("priority", 5),
                    description=operation_data.get("description", request)
                )
            except json.JSONDecodeError:
                logger.error(f"无法解析操作请求JSON: {response}")
                return None
                
        except Exception as e:
            logger.error(f"解析操作请求失败: {e}")
            return None
    
    async def _execute_move_operation(self, operation: FileOperation) -> OperationResult:
        """执行移动操作"""
        try:
            if not operation.target_path:
                return OperationResult(
                    success=False,
                    message="移动操作缺少目标路径",
                    details={}
                )
            
            # 确保目标目录存在
            target_dir = Path(operation.target_path).parent
            target_dir.mkdir(parents=True, exist_ok=True)
            
            # 执行移动
            success = await self.file_service.move_file(operation.source_path, operation.target_path)
            
            if success:
                return OperationResult(
                    success=True,
                    message=f"文件移动成功: {operation.source_path} -> {operation.target_path}",
                    details={
                        "source": operation.source_path,
                        "target": operation.target_path
                    }
                )
            else:
                return OperationResult(
                    success=False,
                    message=f"文件移动失败: {operation.source_path}",
                    details={}
                )
                
        except Exception as e:
            return OperationResult(
                success=False,
                message=f"移动操作异常: {str(e)}",
                details={"error": str(e)}
            )
    
    async def _execute_copy_operation(self, operation: FileOperation) -> OperationResult:
        """执行复制操作"""
        try:
            if not operation.target_path:
                return OperationResult(
                    success=False,
                    message="复制操作缺少目标路径",
                    details={}
                )
            
            source_path = Path(operation.source_path)
            target_path = Path(operation.target_path)
            
            # 确保目标目录存在
            target_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 执行复制
            shutil.copy2(source_path, target_path)
            
            return OperationResult(
                success=True,
                message=f"文件复制成功: {operation.source_path} -> {operation.target_path}",
                details={
                    "source": operation.source_path,
                    "target": operation.target_path
                }
            )
            
        except Exception as e:
            return OperationResult(
                success=False,
                message=f"复制操作失败: {str(e)}",
                details={"error": str(e)}
            )
    
    async def _execute_delete_operation(self, operation: FileOperation) -> OperationResult:
        """执行删除操作"""
        try:
            success = await self.file_service.delete_file(operation.source_path)
            
            if success:
                return OperationResult(
                    success=True,
                    message=f"文件删除成功: {operation.source_path}",
                    details={"deleted_file": operation.source_path}
                )
            else:
                return OperationResult(
                    success=False,
                    message=f"文件删除失败: {operation.source_path}",
                    details={}
                )
                
        except Exception as e:
            return OperationResult(
                success=False,
                message=f"删除操作失败: {str(e)}",
                details={"error": str(e)}
            )
    
    async def _execute_rename_operation(self, operation: FileOperation) -> OperationResult:
        """执行重命名操作"""
        try:
            if not operation.target_path:
                return OperationResult(
                    success=False,
                    message="重命名操作缺少新名称",
                    details={}
                )
            
            source_path = Path(operation.source_path)
            new_name = operation.target_path
            
            # 如果target_path是完整路径，提取文件名
            if "/" in new_name or "\\" in new_name:
                new_name = Path(new_name).name
            
            new_path = source_path.parent / new_name
            
            # 执行重命名（实际上是移动）
            success = await self.file_service.move_file(str(source_path), str(new_path))
            
            if success:
                return OperationResult(
                    success=True,
                    message=f"文件重命名成功: {source_path.name} -> {new_name}",
                    details={
                        "old_name": source_path.name,
                        "new_name": new_name,
                        "new_path": str(new_path)
                    }
                )
            else:
                return OperationResult(
                    success=False,
                    message=f"文件重命名失败: {operation.source_path}",
                    details={}
                )
                
        except Exception as e:
            return OperationResult(
                success=False,
                message=f"重命名操作失败: {str(e)}",
                details={"error": str(e)}
            )
    
    async def _execute_organize_operation(self, operation: FileOperation) -> OperationResult:
        """执行整理操作"""
        try:
            # 整理操作通常是移动到分类目录
            return await self._execute_move_operation(operation)
            
        except Exception as e:
            return OperationResult(
                success=False,
                message=f"整理操作失败: {str(e)}",
                details={"error": str(e)}
            )
    
    def _categorize_file(self, file_path: str) -> str:
        """文件分类"""
        file_ext = Path(file_path).suffix.lower()
        
        for category, config in self.file_categories.items():
            if file_ext in config["extensions"]:
                return category
        
        return "others"
    
    def _calculate_importance_score(self, file_path: str, file_info: Dict, metadata: Any) -> float:
        """计算文件重要性分数"""
        score = 0.5  # 基础分数
        
        file_name = Path(file_path).name.lower()
        
        # 基于文件名判断重要性
        for indicator in self.important_indicators:
            if indicator in file_name:
                score += 0.2
        
        # 基于文件大小（大文件可能更重要）
        if file_info.get("size", 0) > 10 * 1024 * 1024:  # 10MB
            score += 0.1
        
        # 基于访问频率（如果有元数据）
        if metadata and hasattr(metadata, 'access_count'):
            if metadata.access_count > 10:
                score += 0.1
        
        # 基于修改时间（最近修改的可能更重要）
        if file_info.get("modified_time"):
            from datetime import datetime, timedelta
            recent_threshold = datetime.now() - timedelta(days=30)
            if file_info["modified_time"] > recent_threshold:
                score += 0.1
        
        return min(score, 1.0)
    
    async def _generate_file_tags(self, file_path: str, metadata: Any) -> List[str]:
        """生成文件标签"""
        try:
            tags = []
            
            # 基于文件路径的标签
            path_parts = Path(file_path).parts
            for part in path_parts[-3:]:  # 取路径的后3部分
                if part not in [".", "..", "/"]:
                    tags.append(part.lower())
            
            # 基于文件类型的标签
            file_category = self._categorize_file(file_path)
            tags.append(file_category)
            
            # 基于文件名的标签
            file_name = Path(file_path).stem.lower()
            # 简单的关键词提取
            name_words = file_name.replace("_", " ").replace("-", " ").split()
            tags.extend([word for word in name_words if len(word) > 2])
            
            # 基于元数据的标签（如果有）
            if metadata and hasattr(metadata, 'keywords'):
                tags.extend(metadata.keywords[:5])
            
            # 去重并限制数量
            unique_tags = list(set(tags))[:10]
            
            return unique_tags
            
        except Exception as e:
            logger.error(f"生成文件标签失败: {e}")
            return []
    
    def _suggest_file_location(self, file_path: str, file_type: str, tags: List[str]) -> str:
        """建议文件存放位置"""
        try:
            # 基于文件类型的基础建议
            if file_type in self.file_categories:
                base_dir = self.file_categories[file_type]["directory"]
            else:
                base_dir = "Others"
            
            # 基于标签的细分
            if "project" in tags or "项目" in tags:
                return f"{base_dir}/Projects"
            elif "work" in tags or "工作" in tags:
                return f"{base_dir}/Work"
            elif "personal" in tags or "个人" in tags:
                return f"{base_dir}/Personal"
            elif "backup" in tags or "备份" in tags:
                return f"{base_dir}/Backup"
            else:
                return base_dir
                
        except Exception as e:
            logger.error(f"建议文件位置失败: {e}")
            return "Others"
    
    async def _create_operations_from_strategy(self, file_analyses: List[FileAnalysis], 
                                             strategy: OrganizationStrategy) -> List[FileOperation]:
        """根据策略创建操作计划"""
        operations = []
        
        try:
            target_base = Path(strategy.target_directory)
            
            for analysis in file_analyses:
                source_path = analysis.file_path
                
                if strategy.strategy_type == "by_type":
                    # 按类型整理
                    target_dir = target_base / analysis.file_type
                    target_path = target_dir / Path(source_path).name
                    
                elif strategy.strategy_type == "by_date":
                    # 按日期整理
                    file_info = get_file_info(source_path)
                    if file_info.get("modified_time"):
                        date_str = file_info["modified_time"].strftime("%Y-%m")
                        target_dir = target_base / date_str
                        target_path = target_dir / Path(source_path).name
                    else:
                        target_path = target_base / "Unknown" / Path(source_path).name
                        
                elif strategy.strategy_type == "by_importance":
                    # 按重要性整理
                    if analysis.importance_score > 0.8:
                        importance_dir = "Important"
                    elif analysis.importance_score > 0.6:
                        importance_dir = "Normal"
                    else:
                        importance_dir = "Archive"
                    
                    target_dir = target_base / importance_dir
                    target_path = target_dir / Path(source_path).name
                    
                else:
                    # 使用建议位置
                    target_dir = target_base / analysis.suggested_location
                    target_path = target_dir / Path(source_path).name
                
                # 避免重复移动
                if str(target_path) != source_path:
                    operation = FileOperation(
                        operation_type="move",
                        source_path=source_path,
                        target_path=str(target_path),
                        priority=int(analysis.importance_score * 10),
                        description=f"整理文件到 {analysis.suggested_location}"
                    )
                    operations.append(operation)
            
            return operations
            
        except Exception as e:
            logger.error(f"创建操作计划失败: {e}")
            return []
    
    def _estimate_space_savings(self, operations: List[FileOperation]) -> int:
        """估算空间节省"""
        # 简化实现：假设每个移动操作平均节省1MB空间
        return len([op for op in operations if op.operation_type in ["move", "delete"]]) * 1024 * 1024
    
    async def _ensure_target_directories(self, operations: List[FileOperation]):
        """确保目标目录存在"""
        try:
            target_dirs = set()
            for operation in operations:
                if operation.target_path:
                    target_dir = Path(operation.target_path).parent
                    target_dirs.add(target_dir)
            
            for target_dir in target_dirs:
                target_dir.mkdir(parents=True, exist_ok=True)
                
        except Exception as e:
            logger.error(f"创建目标目录失败: {e}")

