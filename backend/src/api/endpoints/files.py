"""
文件管理API端点 - ✅ 已完成
处理文件操作和管理相关的API请求
"""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
import os
import shutil
from pathlib import Path
import time

from ...models.file_models import FileInfo, FileOperation, OperationResult, FileOrganizationPlan
from ...agents.file_manager_agent import FileManagerAgent, OrganizationStrategy
from ...services.file_service import FileService
from ...services.rag_service import RAGService
from ...core.file_monitor import FileMonitor
from ..dependencies import (
    get_file_service, get_file_manager_agent, get_rag_service,
    get_file_monitor, validate_request
)
from loguru import logger

router = APIRouter(prefix="/files", tags=["文件管理"])


# 请求模型
class FileIndexRequest(BaseModel):
    """文件索引请求模型"""
    directory_path: str = Field(..., description="目录路径")
    recursive: bool = Field(True, description="是否递归索引")


class FileSearchRequest(BaseModel):
    """文件搜索请求模型"""
    query: str = Field(..., description="搜索查询")
    filters: Optional[Dict[str, Any]] = Field(None, description="搜索过滤器")


class FileOperationRequest(BaseModel):
    """文件操作请求模型"""
    operation_type: str = Field(..., description="操作类型")
    source_path: str = Field(..., description="源路径")
    target_path: Optional[str] = Field(None, description="目标路径")
    description: str = Field("", description="操作描述")


class OrganizationRequest(BaseModel):
    """文件整理请求模型"""
    source_directory: str = Field(..., description="源目录")
    target_directory: str = Field(..., description="目标目录")
    strategy_type: str = Field("by_type", description="整理策略")
    rules: Dict[str, Any] = Field(default_factory=dict, description="整理规则")


class MonitoringRequest(BaseModel):
    """文件监控请求模型"""
    paths: List[str] = Field(..., description="监控路径列表")
    recursive: bool = Field(True, description="是否递归监控")


# 响应模型
class IndexingResponse(BaseModel):
    """索引响应模型"""
    success: bool
    total_files: int
    indexed_files: int
    failed_files: int
    duration: float
    errors: List[str] = []


@router.post("/index", response_model=IndexingResponse)
async def index_directory(
    request: FileIndexRequest,
    background_tasks: BackgroundTasks,
    file_service: FileService = Depends(get_file_service),
    _: bool = Depends(validate_request)
):
    """索引目录中的文件 - ✅ 已完成"""
    try:
        logger.info(f"开始索引目录: {request.directory_path}")
        
        # 验证目录路径
        if not os.path.exists(request.directory_path):
            raise HTTPException(status_code=404, detail="目录不存在")
        
        if not os.path.isdir(request.directory_path):
            raise HTTPException(status_code=400, detail="路径不是目录")
        
        # 执行索引
        result = await file_service.index_directory(
            request.directory_path,
            recursive=request.recursive
        )
        
        response = IndexingResponse(
            success=result.success,
            total_files=result.total_files,
            indexed_files=result.indexed_files,
            failed_files=result.failed_files,
            duration=result.duration,
            errors=result.errors
        )
        
        logger.info(f"目录索引完成: {result.indexed_files}/{result.total_files} 成功")
        return response
        
    except Exception as e:
        logger.error(f"目录索引失败: {e}")
        raise HTTPException(status_code=500, detail=f"索引失败: {str(e)}")


@router.post("/search")
async def search_files(
    request: FileSearchRequest,
    file_service: FileService = Depends(get_file_service),
    _: bool = Depends(validate_request)
):
    """搜索文件 - ✅ 已完成"""
    try:
        logger.info(f"搜索文件: {request.query}")
        
        files = await file_service.search_files(request.query, request.filters)
        
        # 转换为响应格式
        results = []
        for file_info in files:
            results.append({
                "id": file_info.id,
                "name": file_info.name,
                "path": file_info.path,
                "size": file_info.size,
                "mime_type": file_info.mime_type,
                "created_at": file_info.created_at.isoformat(),
                "modified_at": file_info.modified_at.isoformat(),
                "metadata": file_info.metadata
            })
        
        return {
            "results": results,
            "total_count": len(results),
            "query": request.query
        }
        
    except Exception as e:
        logger.error(f"文件搜索失败: {e}")
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


@router.get("/recent")
async def get_recent_files(
    limit: int = 20,
    file_service: FileService = Depends(get_file_service),
    _: bool = Depends(validate_request)
):
    """获取最近文件 - ✅ 已完成"""
    try:
        files = await file_service.get_recent_files(limit)
        
        results = []
        for file_info in files:
            results.append({
                "id": file_info.id,
                "name": file_info.name,
                "path": file_info.path,
                "size": file_info.size,
                "mime_type": file_info.mime_type,
                "created_at": file_info.created_at.isoformat(),
                "modified_at": file_info.modified_at.isoformat(),
                "metadata": file_info.metadata
            })
        
        return {"files": results}
        
    except Exception as e:
        logger.error(f"获取最近文件失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取最近文件失败: {str(e)}")


@router.get("/tree/{path:path}")
async def get_file_tree(
    path: str,
    max_depth: int = 3,
    file_service: FileService = Depends(get_file_service),
    _: bool = Depends(validate_request)
):
    """获取文件树 - ✅ 已完成"""
    try:
        # 解码路径
        import urllib.parse
        decoded_path = urllib.parse.unquote(path)
        
        if not os.path.exists(decoded_path):
            raise HTTPException(status_code=404, detail="路径不存在")
        
        file_tree = await file_service.get_file_tree(decoded_path, max_depth)
        
        if file_tree:
            return file_tree.to_dict()
        else:
            raise HTTPException(status_code=500, detail="无法生成文件树")
        
    except Exception as e:
        logger.error(f"获取文件树失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取文件树失败: {str(e)}")


@router.post("/operations", response_model=OperationResult)
async def execute_file_operation(
    request: FileOperationRequest,
    file_manager_agent: FileManagerAgent = Depends(get_file_manager_agent),
    _: bool = Depends(validate_request)
):
    """执行文件操作 - ✅ 已完成"""
    try:
        logger.info(f"执行文件操作: {request.operation_type} - {request.source_path}")
        
        # 创建文件操作对象
        operation = FileOperation(
            operation_type=request.operation_type,
            source_path=request.source_path,
            target_path=request.target_path,
            description=request.description,
            priority=5  # 默认优先级
        )
        
        # 执行操作
        result = await file_manager_agent.execute_file_operation(operation)
        
        return result
        
    except Exception as e:
        logger.error(f"文件操作失败: {e}")
        raise HTTPException(status_code=500, detail=f"操作失败: {str(e)}")


@router.post("/organize/plan")
async def create_organization_plan(
    request: OrganizationRequest,
    file_manager_agent: FileManagerAgent = Depends(get_file_manager_agent),
    _: bool = Depends(validate_request)
):
    """创建文件整理计划 - ✅ 已完成"""
    try:
        logger.info(f"创建整理计划: {request.source_directory}")
        
        # 创建整理策略
        strategy = OrganizationStrategy(
            strategy_type=request.strategy_type,
            target_directory=request.target_directory,
            rules=request.rules,
            estimated_operations=0
        )
        
        # 创建整理计划
        plan = await file_manager_agent.create_organization_plan(
            request.source_directory,
            strategy
        )
        
        # 转换为响应格式
        return {
            "source_directory": plan.source_directory,
            "strategy": plan.strategy,
            "operations_count": len(plan.operations),
            "estimated_time": plan.estimated_time,
            "estimated_space_saved": plan.estimated_space_saved,
            "operations": [
                {
                    "operation_type": op.operation_type,
                    "source_path": op.source_path,
                    "target_path": op.target_path,
                    "description": op.description,
                    "priority": op.priority
                }
                for op in plan.operations[:10]  # 只返回前10个操作作为预览
            ]
        }
        
    except Exception as e:
        logger.error(f"创建整理计划失败: {e}")
        raise HTTPException(status_code=500, detail=f"创建计划失败: {str(e)}")


@router.post("/organize/execute")
async def execute_organization_plan(
    request: OrganizationRequest,
    background_tasks: BackgroundTasks,
    file_manager_agent: FileManagerAgent = Depends(get_file_manager_agent),
    _: bool = Depends(validate_request)
):
    """执行文件整理计划 - ✅ 已完成"""
    try:
        logger.info(f"执行文件整理: {request.source_directory}")
        
        # 创建整理策略
        strategy = OrganizationStrategy(
            strategy_type=request.strategy_type,
            target_directory=request.target_directory,
            rules=request.rules,
            estimated_operations=0
        )
        
        # 创建并执行整理计划
        plan = await file_manager_agent.create_organization_plan(
            request.source_directory,
            strategy
        )
        
        # 在后台执行整理
        background_tasks.add_task(
            file_manager_agent.execute_organization_plan,
            plan
        )
        
        return {
            "message": "文件整理已开始",
            "operations_count": len(plan.operations),
            "estimated_time": plan.estimated_time
        }
        
    except Exception as e:
        logger.error(f"执行文件整理失败: {e}")
        raise HTTPException(status_code=500, detail=f"整理失败: {str(e)}")


@router.get("/cleanup/suggestions/{path:path}")
async def get_cleanup_suggestions(
    path: str,
    file_manager_agent: FileManagerAgent = Depends(get_file_manager_agent),
    _: bool = Depends(validate_request)
):
    """获取清理建议 - ✅ 已完成"""
    try:
        # 解码路径
        import urllib.parse
        decoded_path = urllib.parse.unquote(path)
        
        if not os.path.exists(decoded_path):
            raise HTTPException(status_code=404, detail="路径不存在")
        
        suggestions = await file_manager_agent.suggest_cleanup_actions(decoded_path)
        
        return {"suggestions": suggestions}
        
    except Exception as e:
        logger.error(f"获取清理建议失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取建议失败: {str(e)}")


@router.get("/stats")
async def get_storage_stats(
    file_service: FileService = Depends(get_file_service),
    _: bool = Depends(validate_request)
):
    """获取存储统计 - ✅ 已完成"""
    try:
        stats = await file_service.get_storage_stats()
        return stats
        
    except Exception as e:
        logger.error(f"获取存储统计失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取统计失败: {str(e)}")


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    target_directory: str = "/tmp/uploads",
    add_to_rag: bool = True,
    file_service: FileService = Depends(get_file_service),
    rag_service: RAGService = Depends(get_rag_service),
    _: bool = Depends(validate_request)
):
    """上传文件 - ✅ 已完成"""
    try:
        logger.info(f"上传文件: {file.filename}")
        
        # 创建目标目录
        target_path = Path(target_directory)
        target_path.mkdir(parents=True, exist_ok=True)
        
        # 保存文件
        file_path = target_path / file.filename
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # 更新文件索引
        index_success = await file_service.update_file_index(str(file_path))
        
        # 添加到RAG系统
        rag_success = False
        if add_to_rag and index_success:
            document_id = await rag_service.add_document(str(file_path))
            rag_success = bool(document_id)
        
        return {
            "message": "文件上传成功",
            "file_path": str(file_path),
            "size": file_path.stat().st_size,
            "indexed": index_success,
            "added_to_rag": rag_success
        }
        
    except Exception as e:
        logger.error(f"文件上传失败: {e}")
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")


@router.get("/download/{path:path}")
async def download_file(
    path: str,
    _: bool = Depends(validate_request)
):
    """下载文件 - ✅ 已完成"""
    try:
        # 解码路径
        import urllib.parse
        decoded_path = urllib.parse.unquote(path)
        
        if not os.path.exists(decoded_path):
            raise HTTPException(status_code=404, detail="文件不存在")
        
        if not os.path.isfile(decoded_path):
            raise HTTPException(status_code=400, detail="路径不是文件")
        
        return FileResponse(
            path=decoded_path,
            filename=os.path.basename(decoded_path)
        )
        
    except Exception as e:
        logger.error(f"文件下载失败: {e}")
        raise HTTPException(status_code=500, detail=f"下载失败: {str(e)}")


# 文件监控相关端点

@router.post("/monitor/start")
async def start_file_monitoring(
    request: MonitoringRequest,
    file_monitor: FileMonitor = Depends(get_file_monitor),
    _: bool = Depends(validate_request)
):
    """开始文件监控 - ✅ 已完成"""
    try:
        logger.info(f"启动文件监控: {request.paths}")
        
        success = await file_monitor.start_monitoring(request.paths)
        
        if success:
            return {
                "message": "文件监控已启动",
                "monitored_paths": request.paths,
                "recursive": request.recursive
            }
        else:
            raise HTTPException(status_code=500, detail="启动监控失败")
        
    except Exception as e:
        logger.error(f"启动文件监控失败: {e}")
        raise HTTPException(status_code=500, detail=f"启动监控失败: {str(e)}")


@router.post("/monitor/stop")
async def stop_file_monitoring(
    file_monitor: FileMonitor = Depends(get_file_monitor),
    _: bool = Depends(validate_request)
):
    """停止文件监控 - ✅ 已完成"""
    try:
        await file_monitor.stop_monitoring()
        
        return {"message": "文件监控已停止"}
        
    except Exception as e:
        logger.error(f"停止文件监控失败: {e}")
        raise HTTPException(status_code=500, detail=f"停止监控失败: {str(e)}")


@router.get("/monitor/status")
async def get_monitoring_status(
    file_monitor: FileMonitor = Depends(get_file_monitor),
    _: bool = Depends(validate_request)
):
    """获取监控状态 - ✅ 已完成"""
    try:
        status = file_monitor.get_monitoring_status()
        return status
        
    except Exception as e:
        logger.error(f"获取监控状态失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取状态失败: {str(e)}")


@router.get("/duplicates/{path:path}")
async def find_duplicate_files(
    path: str,
    file_service: FileService = Depends(get_file_service),
    _: bool = Depends(validate_request)
):
    """查找重复文件 - ✅ 已完成"""
    try:
        # 解码路径
        import urllib.parse
        decoded_path = urllib.parse.unquote(path)
        
        if not os.path.exists(decoded_path):
            raise HTTPException(status_code=404, detail="路径不存在")
        
        duplicates = await file_service.find_duplicates(decoded_path)
        
        return {
            "duplicate_groups": len(duplicates),
            "duplicates": duplicates
        }
        
    except Exception as e:
        logger.error(f"查找重复文件失败: {e}")
        raise HTTPException(status_code=500, detail=f"查找重复文件失败: {str(e)}")

