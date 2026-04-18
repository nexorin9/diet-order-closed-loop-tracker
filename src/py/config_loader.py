"""饮食医嘱闭环追踪系统 - 配置文件加载器

加载 YAML 配置文件，支持默认配置和配置合并。
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

logger = logging.getLogger(__name__)


class TimeWindowsConfig:
    """时间窗口配置"""

    def __init__(
        self,
        order_to_delivery_min: int = 0,
        order_to_delivery_max: int = 45,
        delivery_to_eating_min: int = 0,
        delivery_to_eating_max: int = 30,
    ):
        self.order_to_delivery_min = order_to_delivery_min
        self.order_to_delivery_max = order_to_delivery_max
        self.delivery_to_eating_min = delivery_to_eating_min
        self.delivery_to_eating_max = delivery_to_eating_max


class AnomalyThresholds:
    """异常阈值配置"""

    def __init__(
        self,
        execution_rate_warning: float = 70.0,
        execution_rate_error: float = 50.0,
        missed_delivery_warning: float = 10.0,
        type_error_warning: float = 15.0,
    ):
        self.execution_rate_warning = execution_rate_warning
        self.execution_rate_error = execution_rate_error
        self.missed_delivery_warning = missed_delivery_warning
        self.type_error_warning = type_error_warning


class AppConfig:
    """应用程序配置"""

    def __init__(
        self,
        time_windows: Optional[TimeWindowsConfig] = None,
        diet_type_mapping: Optional[Dict[str, str]] = None,
        dept_mapping: Optional[Dict[str, str]] = None,
        dept_list: Optional[List[str]] = None,
        diet_type_list: Optional[List[str]] = None,
        anomaly_thresholds: Optional[AnomalyThresholds] = None,
    ):
        self.time_windows = time_windows or TimeWindowsConfig()
        self.diet_type_mapping = diet_type_mapping or {}
        self.dept_mapping = dept_mapping or {}
        self.dept_list = dept_list or []
        self.diet_type_list = diet_type_list or []
        self.anomaly_thresholds = anomaly_thresholds or AnomalyThresholds()


# 默认配置
DEFAULT_CONFIG = AppConfig(
    time_windows=TimeWindowsConfig(),
    diet_type_mapping={
        "standard": "标准饮食",
        "soft": "软食",
        "liquid": "流质",
        "semi_liquid": "半流质",
        "diabetic": "糖尿病饮食",
        "low_salt": "低盐饮食",
        "low_fat": "低脂饮食",
        "low_protein": "低蛋白饮食",
        "renal": "肾病患者饮食",
        "npo": "禁食",
        "custom": "自定义饮食",
    },
    dept_mapping={
        "endocrine": "内分泌科",
        "cardiology": "心内科",
        "nephrology": "肾内科",
        "gastroenterology": "消化内科",
        "oncology": "肿瘤科",
        "neurology": "神经内科",
        "respiratory": "呼吸内科",
        "general_surgery": "普通外科",
    },
    dept_list=[
        "内分泌科",
        "心内科",
        "肾内科",
        "消化内科",
        "肿瘤科",
        "神经内科",
        "呼吸内科",
        "普通外科",
    ],
    diet_type_list=[
        "标准饮食",
        "软食",
        "流质",
        "半流质",
        "糖尿病饮食",
        "低盐饮食",
        "低脂饮食",
        "低蛋白饮食",
        "肾病患者饮食",
        "禁食",
        "自定义饮食",
    ],
    anomaly_thresholds=AnomalyThresholds(),
)


def load_config(config_path: str) -> AppConfig:
    """加载配置文件

    Args:
        config_path: 配置文件路径（YAML格式）

    Returns:
        解析后的配置对象
    """
    if not Path(config_path).exists():
        logger.warning(f"配置文件不存在: {config_path}，使用默认配置")
        return DEFAULT_CONFIG

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        # 解析时间窗口配置
        time_windows_data = data.get("time_windows", {})
        time_windows = TimeWindowsConfig(
            order_to_delivery_min=time_windows_data.get("order_to_delivery_min", 0),
            order_to_delivery_max=time_windows_data.get("order_to_delivery_max", 45),
            delivery_to_eating_min=time_windows_data.get("delivery_to_eating_min", 0),
            delivery_to_eating_max=time_windows_data.get("delivery_to_eating_max", 30),
        )

        # 解析异常阈值配置
        thresholds_data = data.get("anomaly_thresholds", {})
        anomaly_thresholds = AnomalyThresholds(
            execution_rate_warning=thresholds_data.get("execution_rate_warning", 70.0),
            execution_rate_error=thresholds_data.get("execution_rate_error", 50.0),
            missed_delivery_warning=thresholds_data.get("missed_delivery_warning", 10.0),
            type_error_warning=thresholds_data.get("type_error_warning", 15.0),
        )

        config = AppConfig(
            time_windows=time_windows,
            diet_type_mapping=data.get("diet_type_mapping", {}),
            dept_mapping=data.get("dept_mapping", {}),
            dept_list=data.get("dept_list", []),
            diet_type_list=data.get("diet_type_list", []),
            anomaly_thresholds=anomaly_thresholds,
        )

        logger.info(f"配置文件已加载: {config_path}")
        return config

    except yaml.YAMLError as e:
        logger.error(f"YAML 解析错误: {e}")
        logger.warning("使用默认配置")
        return DEFAULT_CONFIG
    except Exception as e:
        logger.error(f"配置文件加载失败: {e}")
        logger.warning("使用默认配置")
        return DEFAULT_CONFIG


def resolve_config_path(config_path: Optional[str] = None) -> Optional[str]:
    """获取配置文件路径

    依次查找：指定路径 > 项目根目录/config.yaml > config.yaml.example

    Args:
        config_path: 指定的配置文件路径

    Returns:
        配置文件路径，若不存在返回 None
    """
    if config_path:
        if Path(config_path).is_absolute():
            return config_path if Path(config_path).exists() else None
        # 相对路径，假设相对于当前工作目录
        return config_path if Path(config_path).exists() else None

    # 依次查找默认位置
    candidates = [
        Path("config.yaml"),
        Path("config.yaml.example"),
    ]

    for candidate in candidates:
        if candidate.exists():
            return str(candidate)

    return None
