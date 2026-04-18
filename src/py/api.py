"""饮食医嘱闭环追踪系统 - API 封装模块

提供 Python API 接口，封装 Flask 服务器启动逻辑。
可通过 python -m src.py.api 或 from src.py.api import run_server 启动。
"""

from .server import app, run_server

__all__ = ["app", "run_server"]