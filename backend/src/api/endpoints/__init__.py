"""
API端点模块
"""

from .chat import router as chat_router
from .files import router as files_router
from .search import router as search_router
from .admin import router as admin_router

__all__ = ["chat_router", "files_router", "search_router", "admin_router"]

