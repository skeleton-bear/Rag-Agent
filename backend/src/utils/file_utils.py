"""
文件操作工具函数 - ✅ 已完成
"""

import os
import hashlib
import mimetypes
import magic
from pathlib import Path
from typing import List, Set, Dict, Any, Optional, Tuple
from collections import defaultdict
import shutil
import stat
from datetime import datetime


def get_file_type(file_path: str) -> str:
    """获取文件类型 - ✅ 已完成
    
    Args:
        file_path: 文件路径
        
    Returns:
        str: 文件MIME类型
    """
    if not os.path.exists(file_path):
        return "unknown"
    
    try:
        # 首先尝试使用python-magic
        mime_type = magic.from_file(file_path, mime=True)
        if mime_type:
            return mime_type
    except:
        pass
    
    # 备用方案：使用mimetypes
    mime_type, _ = mimetypes.guess_type(file_path)
    return mime_type or "application/octet-stream"


def get_file_size(file_path: str) -> int:
    """获取文件大小 - ✅ 已完成
    
    Args:
        file_path: 文件路径
        
    Returns:
        int: 文件大小（字节）
    """
    try:
        return os.path.getsize(file_path)
    except (OSError, FileNotFoundError):
        return 0


def is_text_file(file_path: str) -> bool:
    """判断是否为文本文件 - ✅ 已完成
    
    Args:
        file_path: 文件路径
        
    Returns:
        bool: 是否为文本文件
    """
    if not os.path.exists(file_path):
        return False
    
    # 检查文件扩展名
    text_extensions = {
        '.txt', '.md', '.py', '.js', '.html', '.css', '.json', '.xml', 
        '.csv', '.yml', '.yaml', '.ini', '.cfg', '.conf', '.log',
        '.sh', '.bash', '.bat', '.ps1', '.sql', '.r', '.java', '.c', 
        '.cpp', '.h', '.hpp', '.cs', '.php', '.rb', '.go', '.rs'
    }
    
    ext = Path(file_path).suffix.lower()
    if ext in text_extensions:
        return True
    
    # 检查MIME类型
    mime_type = get_file_type(file_path)
    if mime_type.startswith('text/'):
        return True
    
    # 检查文件内容（读取前1024字节）
    try:
        with open(file_path, 'rb') as f:
            chunk = f.read(1024)
            if not chunk:
                return True  # 空文件视为文本文件
            
            # 检查是否包含空字节（二进制文件的特征）
            if b'\x00' in chunk:
                return False
            
            # 尝试解码为UTF-8
            try:
                chunk.decode('utf-8')
                return True
            except UnicodeDecodeError:
                pass
            
            # 尝试其他常见编码
            for encoding in ['gbk', 'latin-1', 'cp1252']:
                try:
                    chunk.decode(encoding)
                    return True
                except UnicodeDecodeError:
                    continue
                
    except (IOError, OSError):
        pass
    
    return False


def calculate_file_hash(file_path: str, algorithm: str = 'sha256') -> str:
    """计算文件哈希 - ✅ 已完成
    
    Args:
        file_path: 文件路径
        algorithm: 哈希算法（md5, sha1, sha256）
        
    Returns:
        str: 文件哈希值
    """
    if not os.path.exists(file_path):
        return ""
    
    try:
        hash_obj = hashlib.new(algorithm)
        with open(file_path, 'rb') as f:
            # 分块读取，避免大文件内存问题
            for chunk in iter(lambda: f.read(4096), b""):
                hash_obj.update(chunk)
        return hash_obj.hexdigest()
    except (IOError, OSError, ValueError):
        return ""


def find_duplicate_files(directory: str, hash_algorithm: str = 'sha256') -> Dict[str, List[str]]:
    """查找重复文件 - ✅ 已完成
    
    Args:
        directory: 目录路径
        hash_algorithm: 哈希算法
        
    Returns:
        Dict[str, List[str]]: 哈希值到文件路径列表的映射
    """
    hash_to_files = defaultdict(list)
    
    for root, dirs, files in os.walk(directory):
        for file in files:
            file_path = os.path.join(root, file)
            
            # 跳过符号链接和无法访问的文件
            if os.path.islink(file_path):
                continue
                
            try:
                # 首先比较文件大小（快速过滤）
                file_size = get_file_size(file_path)
                if file_size == 0:
                    continue
                
                # 计算哈希值
                file_hash = calculate_file_hash(file_path, hash_algorithm)
                if file_hash:
                    hash_to_files[file_hash].append(file_path)
                    
            except (OSError, IOError):
                continue
    
    # 只返回有重复的文件
    return {hash_val: files for hash_val, files in hash_to_files.items() if len(files) > 1}


def get_file_encoding(file_path: str) -> str:
    """检测文件编码 - ✅ 已完成
    
    Args:
        file_path: 文件路径
        
    Returns:
        str: 文件编码
    """
    if not os.path.exists(file_path) or not is_text_file(file_path):
        return "unknown"
    
    # 常见编码列表
    encodings = ['utf-8', 'gbk', 'gb2312', 'utf-16', 'latin-1', 'cp1252']
    
    try:
        with open(file_path, 'rb') as f:
            raw_data = f.read(10240)  # 读取前10KB
            
        for encoding in encodings:
            try:
                raw_data.decode(encoding)
                return encoding
            except UnicodeDecodeError:
                continue
                
    except (IOError, OSError):
        pass
    
    return "unknown"


def safe_file_move(source: str, destination: str, overwrite: bool = False) -> bool:
    """安全移动文件 - ✅ 已完成
    
    Args:
        source: 源文件路径
        destination: 目标文件路径
        overwrite: 是否覆盖已存在的文件
        
    Returns:
        bool: 操作是否成功
    """
    try:
        source_path = Path(source)
        dest_path = Path(destination)
        
        # 检查源文件是否存在
        if not source_path.exists():
            return False
        
        # 检查目标文件是否已存在
        if dest_path.exists() and not overwrite:
            return False
        
        # 确保目标目录存在
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 移动文件
        shutil.move(str(source_path), str(dest_path))
        return True
        
    except (OSError, IOError, shutil.Error):
        return False


def safe_file_copy(source: str, destination: str, overwrite: bool = False) -> bool:
    """安全复制文件 - ✅ 已完成
    
    Args:
        source: 源文件路径
        destination: 目标文件路径
        overwrite: 是否覆盖已存在的文件
        
    Returns:
        bool: 操作是否成功
    """
    try:
        source_path = Path(source)
        dest_path = Path(destination)
        
        # 检查源文件是否存在
        if not source_path.exists():
            return False
        
        # 检查目标文件是否已存在
        if dest_path.exists() and not overwrite:
            return False
        
        # 确保目标目录存在
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 复制文件
        shutil.copy2(str(source_path), str(dest_path))
        return True
        
    except (OSError, IOError, shutil.Error):
        return False


def safe_file_delete(file_path: str) -> bool:
    """安全删除文件 - ✅ 已完成
    
    Args:
        file_path: 文件路径
        
    Returns:
        bool: 删除是否成功
    """
    try:
        path = Path(file_path)
        if path.exists():
            if path.is_file():
                path.unlink()
            elif path.is_dir():
                shutil.rmtree(str(path))
            return True
        return False
    except (OSError, IOError, shutil.Error):
        return False


def get_file_permissions(file_path: str) -> Dict[str, bool]:
    """获取文件权限 - ✅ 已完成
    
    Args:
        file_path: 文件路径
        
    Returns:
        Dict[str, bool]: 权限信息
    """
    permissions = {
        'readable': False,
        'writable': False,
        'executable': False
    }
    
    try:
        permissions['readable'] = os.access(file_path, os.R_OK)
        permissions['writable'] = os.access(file_path, os.W_OK)
        permissions['executable'] = os.access(file_path, os.X_OK)
    except (OSError, IOError):
        pass
    
    return permissions


def get_directory_size(directory: str) -> int:
    """计算目录总大小 - ✅ 已完成
    
    Args:
        directory: 目录路径
        
    Returns:
        int: 目录大小（字节）
    """
    total_size = 0
    
    try:
        for root, dirs, files in os.walk(directory):
            for file in files:
                file_path = os.path.join(root, file)
                try:
                    total_size += os.path.getsize(file_path)
                except (OSError, IOError):
                    continue
    except (OSError, IOError):
        pass
    
    return total_size


def clean_temp_files(directory: str, max_age_days: int = 7) -> List[str]:
    """清理临时文件 - ✅ 已完成
    
    Args:
        directory: 目录路径
        max_age_days: 最大保留天数
        
    Returns:
        List[str]: 已删除的文件列表
    """
    deleted_files = []
    current_time = datetime.now().timestamp()
    max_age_seconds = max_age_days * 24 * 3600
    
    # 临时文件模式
    temp_patterns = {
        '.tmp', '.temp', '.cache', '.bak', '.backup', 
        '~', '.swp', '.swo', '.lock', '.log'
    }
    
    try:
        for root, dirs, files in os.walk(directory):
            for file in files:
                file_path = os.path.join(root, file)
                
                try:
                    # 检查文件年龄
                    file_stat = os.stat(file_path)
                    file_age = current_time - file_stat.st_mtime
                    
                    if file_age > max_age_seconds:
                        # 检查是否为临时文件
                        file_lower = file.lower()
                        is_temp = any(file_lower.endswith(pattern) for pattern in temp_patterns)
                        is_temp = is_temp or file.startswith('.')
                        
                        if is_temp and safe_file_delete(file_path):
                            deleted_files.append(file_path)
                            
                except (OSError, IOError):
                    continue
                    
    except (OSError, IOError):
        pass
    
    return deleted_files


def format_file_size(size_bytes: int) -> str:
    """格式化文件大小显示 - ✅ 已完成
    
    Args:
        size_bytes: 字节数
        
    Returns:
        str: 格式化的文件大小
    """
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    import math
    i = int(math.floor(math.log(size_bytes, 1024)))
    p = math.pow(1024, i)
    s = round(size_bytes / p, 2)
    
    return f"{s} {size_names[i]}"


def ensure_directory_exists(directory: str) -> bool:
    """确保目录存在 - ✅ 已完成
    
    Args:
        directory: 目录路径
        
    Returns:
        bool: 操作是否成功
    """
    try:
        Path(directory).mkdir(parents=True, exist_ok=True)
        return True
    except (OSError, IOError):
        return False


def get_file_info(file_path: str) -> Dict[str, Any]:
    """获取完整的文件信息 - ✅ 已完成
    
    Args:
        file_path: 文件路径
        
    Returns:
        Dict[str, Any]: 文件信息字典
    """
    info = {
        'path': file_path,
        'exists': False,
        'name': '',
        'extension': '',
        'size': 0,
        'size_formatted': '0 B',
        'mime_type': 'unknown',
        'encoding': 'unknown',
        'is_text': False,
        'permissions': {'readable': False, 'writable': False, 'executable': False},
        'created_time': None,
        'modified_time': None,
        'accessed_time': None,
        'hash_sha256': ''
    }
    
    try:
        path = Path(file_path)
        
        if not path.exists():
            return info
        
        info['exists'] = True
        info['name'] = path.name
        info['extension'] = path.suffix.lower()
        
        # 文件大小
        if path.is_file():
            info['size'] = get_file_size(file_path)
            info['size_formatted'] = format_file_size(info['size'])
        
        # MIME类型和编码
        info['mime_type'] = get_file_type(file_path)
        info['is_text'] = is_text_file(file_path)
        
        if info['is_text']:
            info['encoding'] = get_file_encoding(file_path)
        
        # 权限
        info['permissions'] = get_file_permissions(file_path)
        
        # 时间信息
        stat_info = path.stat()
        info['created_time'] = datetime.fromtimestamp(stat_info.st_ctime)
        info['modified_time'] = datetime.fromtimestamp(stat_info.st_mtime)
        info['accessed_time'] = datetime.fromtimestamp(stat_info.st_atime)
        
        # 文件哈希（仅对小文件计算）
        if path.is_file() and info['size'] < 10 * 1024 * 1024:  # 小于10MB
            info['hash_sha256'] = calculate_file_hash(file_path, 'sha256')
            
    except (OSError, IOError, PermissionError):
        pass
    
    return info
