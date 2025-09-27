"""
API接口层模块
"""

from .main import app
from .dependencies import get_services

__all__ = ["app", "get_services"]

