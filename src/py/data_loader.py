"""饮食医嘱闭环追踪系统 - 数据加载器

支持从 JSON/CSV 文件加载饮食医嘱、订餐记录和护理进食记录。
"""

import csv
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Union

from .models import (
    DietOrder,
    EatingRecord,
    MealDelivery,
    MealType,
)

logger = logging.getLogger(__name__)


def _parse_datetime(value: Union[str, datetime]) -> datetime:
    """解析 datetime 值，支持字符串和 datetime 对象。

    Args:
        value: 待解析的值（字符串或 datetime 对象）

    Returns:
        解析后的 datetime 对象

    Raises:
        ValueError: 字符串格式无法解析
        TypeError: 类型不支持
    """
    if value is None:
        raise ValueError("日期时间值不能为 None")

    if isinstance(value, datetime):
        return value

    if isinstance(value, str):
        # 去除首尾空白
        value = value.strip()
        if not value:
            raise ValueError("日期时间字符串不能为空")

        # 尝试多种格式
        formats = [
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%dT%H:%M:%S.%f",
            "%Y-%m-%d",
        ]
        for fmt in formats:
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                continue

        # 最后尝试 ISO 格式
        try:
            from dateutil import parser as dateutil_parser
            return dateutil_parser.parse(value)
        except Exception:
            pass

        raise ValueError(f"无法解析日期时间: {value}，请使用 YYYY-MM-DD 或 YYYY-MM-DDTHH:MM:SS 格式")
    raise TypeError(f"不支持的日期时间类型: {type(value)}，期望 str 或 datetime")


def _parse_meal_type(value: Union[str, MealType]) -> MealType:
    """解析餐次类型。"""
    if isinstance(value, MealType):
        return value
    if isinstance(value, str):
        value_lower = value.lower()
        for meal_type in MealType:
            if meal_type.value == value_lower or meal_type.name.lower() == value_lower:
                return meal_type
        raise ValueError(f"无效的餐次类型: {value}")
    raise TypeError(f"不支持的餐次类型: {type(value)}")


def load_json(file_path: str) -> List[dict]:
    """从 JSON 文件加载数据。"""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, list):
        return data
    elif isinstance(data, dict):
        # 支持 {"orders": [...]} 或类似结构
        for key in ["orders", "data", "records", "items"]:
            if key in data and isinstance(data[key], list):
                return data[key]
        # 返回单一记录
        return [data]
    else:
        raise ValueError(f"JSON 数据格式不支持: {type(data)}")


def load_csv(file_path: str) -> List[dict]:
    """从 CSV 文件加载数据。"""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")

    records = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(row)
    return records


def load_diet_orders(file_path: str) -> List[DietOrder]:
    """加载饮食医嘱数据。

    Args:
        file_path: JSON 或 CSV 文件路径

    Returns:
        DietOrder 列表

    Raises:
        FileNotFoundError: 文件不存在
        ValueError: 数据格式错误
    """
    logger.info(f"加载饮食医嘱数据: {file_path}")
    path = Path(file_path)

    try:
        if path.suffix.lower() == ".json":
            raw_data = load_json(file_path)
        elif path.suffix.lower() == ".csv":
            raw_data = load_csv(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {path.suffix}，仅支持 .json 和 .csv")

        orders = []
        errors = []

        for idx, item in enumerate(raw_data):
            try:
                # CSV 格式处理
                if path.suffix.lower() == ".csv":
                    order_time = _parse_datetime(item["order_time"])
                    meal_type = _parse_meal_type(item["meal_type"])
                    order = DietOrder(
                        patient_id=str(item["patient_id"]),
                        dept=str(item["dept"]),
                        order_time=order_time,
                        diet_type=str(item["diet_type"]),
                        meal_type=meal_type,
                        record_id=item.get("record_id"),
                    )
                else:
                    # JSON 格式处理
                    order_time = _parse_datetime(item["order_time"])
                    meal_type = _parse_meal_type(item["meal_type"])
                    order = DietOrder(
                        patient_id=str(item["patient_id"]),
                        dept=str(item["dept"]),
                        order_time=order_time,
                        diet_type=str(item["diet_type"]),
                        meal_type=meal_type,
                        record_id=item.get("record_id"),
                    )
                orders.append(order)
            except Exception as e:
                errors.append(f"第 {idx + 1} 行解析失败: {e}")
                logger.warning(f"第 {idx + 1} 行解析失败: {e}")

        if errors:
            logger.warning(f"饮食医嘱加载完成，但有 {len(errors)} 条解析错误")

        logger.info(f"成功加载 {len(orders)} 条饮食医嘱")
        return orders

    except FileNotFoundError:
        raise
    except Exception as e:
        logger.error(f"加载饮食医嘱失败: {e}")
        raise ValueError(f"加载饮食医嘱失败: {e}")


def load_meal_deliveries(file_path: str) -> List[MealDelivery]:
    """加载送餐记录数据。

    Args:
        file_path: JSON 或 CSV 文件路径

    Returns:
        MealDelivery 列表

    Raises:
        FileNotFoundError: 文件不存在
        ValueError: 数据格式错误
    """
    logger.info(f"加载送餐记录数据: {file_path}")
    path = Path(file_path)

    try:
        if path.suffix.lower() == ".json":
            raw_data = load_json(file_path)
        elif path.suffix.lower() == ".csv":
            raw_data = load_csv(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {path.suffix}，仅支持 .json 和 .csv")

        deliveries = []
        errors = []

        for idx, item in enumerate(raw_data):
            try:
                delivery_time = _parse_datetime(item["delivery_time"])
                meal_type = _parse_meal_type(item["meal_type"])
                delivery = MealDelivery(
                    patient_id=str(item["patient_id"]),
                    delivery_time=delivery_time,
                    diet_type=str(item["diet_type"]),
                    meal_type=meal_type,
                    delivery_id=item.get("delivery_id"),
                    dept=item.get("dept"),
                )
                deliveries.append(delivery)
            except Exception as e:
                errors.append(f"第 {idx + 1} 行解析失败: {e}")
                logger.warning(f"第 {idx + 1} 行解析失败: {e}")

        if errors:
            logger.warning(f"送餐记录加载完成，但有 {len(errors)} 条解析错误")

        logger.info(f"成功加载 {len(deliveries)} 条送餐记录")
        return deliveries

    except FileNotFoundError:
        raise
    except Exception as e:
        logger.error(f"加载送餐记录失败: {e}")
        raise ValueError(f"加载送餐记录失败: {e}")


def load_eating_records(file_path: str) -> List[EatingRecord]:
    """加载护理进食记录数据。

    Args:
        file_path: JSON 或 CSV 文件路径

    Returns:
        EatingRecord 列表

    Raises:
        FileNotFoundError: 文件不存在
        ValueError: 数据格式错误
    """
    logger.info(f"加载护理进食记录数据: {file_path}")
    path = Path(file_path)

    try:
        if path.suffix.lower() == ".json":
            raw_data = load_json(file_path)
        elif path.suffix.lower() == ".csv":
            raw_data = load_csv(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {path.suffix}，仅支持 .json 和 .csv")

        records = []
        errors = []

        for idx, item in enumerate(raw_data):
            try:
                record_time = _parse_datetime(item["record_time"])
                meal_type = _parse_meal_type(item["meal_type"])

                # 处理 ate 字段（可能是字符串 "true"/"false" 或布尔值）
                ate_value = item.get("ate", True)
                if isinstance(ate_value, str):
                    ate = ate_value.lower() in ("true", "1", "yes", "是")
                else:
                    ate = bool(ate_value)

                # 处理 eating_ratio 字段
                eating_ratio = 1.0
                if "eating_ratio" in item and item["eating_ratio"]:
                    eating_ratio = float(item["eating_ratio"])

                record = EatingRecord(
                    patient_id=str(item["patient_id"]),
                    record_time=record_time,
                    ate=ate,
                    eating_ratio=eating_ratio,
                    meal_type=meal_type,
                    record_id=item.get("record_id"),
                )
                records.append(record)
            except Exception as e:
                errors.append(f"第 {idx + 1} 行解析失败: {e}")
                logger.warning(f"第 {idx + 1} 行解析失败: {e}")

        if errors:
            logger.warning(f"进食记录加载完成，但有 {len(errors)} 条解析错误")

        logger.info(f"成功加载 {len(records)} 条进食记录")
        return records

    except FileNotFoundError:
        raise
    except Exception as e:
        logger.error(f"加载进食记录失败: {e}")
        raise ValueError(f"加载进食记录失败: {e}")


def load_from_directory(
    dir_path: str,
    orders_file: Optional[str] = None,
    deliveries_file: Optional[str] = None,
    eating_file: Optional[str] = None,
) -> tuple[List[DietOrder], List[MealDelivery], List[EatingRecord]]:
    """从目录批量加载数据。

    自动探测目录下的数据文件：
    - 饮食医嘱：orders.json, orders.csv, diet_orders.json, diet_orders.csv
    - 送餐记录：deliveries.json, deliveries.csv, meal_deliveries.csv
    - 进食记录：eating.json, eating.csv, eating_records.json

    Args:
        dir_path: 数据目录路径
        orders_file: 显式指定的医嘱文件（相对于 dir_path）
        deliveries_file: 显式指定的送餐文件（相对于 dir_path）
        eating_file: 显式指定的进食文件（相对于 dir_path）

    Returns:
        (DietOrder列表, MealDelivery列表, EatingRecord列表)

    Raises:
        FileNotFoundError: 目录或必需文件不存在
    """
    dir_path_obj = Path(dir_path)
    if not dir_path_obj.exists():
        raise FileNotFoundError(f"数据目录不存在: {dir_path}")

    if not dir_path_obj.is_dir():
        raise NotADirectoryError(f"路径不是目录: {dir_path}")

    orders = []
    deliveries = []
    eating_records = []

    # 加载饮食医嘱
    if orders_file:
        orders_path = dir_path_obj / orders_file
        orders = load_diet_orders(str(orders_path))
    else:
        # 自动探测
        candidates = [
            "orders.json", "orders.csv",
            "diet_orders.json", "diet_orders.csv",
            "mock_orders.json",
        ]
        for candidate in candidates:
            try:
                orders = load_diet_orders(str(dir_path_obj / candidate))
                logger.info(f"自动发现饮食医嘱文件: {candidate}")
                break
            except FileNotFoundError:
                continue

    # 加载送餐记录
    if deliveries_file:
        deliveries_path = dir_path_obj / deliveries_file
        deliveries = load_meal_deliveries(str(deliveries_path))
    else:
        candidates = [
            "deliveries.json", "deliveries.csv",
            "meal_deliveries.json", "meal_deliveries.csv",
            "mock_deliveries.json",
        ]
        for candidate in candidates:
            try:
                deliveries = load_meal_deliveries(str(dir_path_obj / candidate))
                logger.info(f"自动发现送餐记录文件: {candidate}")
                break
            except FileNotFoundError:
                continue

    # 加载进食记录
    if eating_file:
        eating_path = dir_path_obj / eating_file
        eating_records = load_eating_records(str(eating_path))
    else:
        candidates = [
            "eating.json", "eating.csv",
            "eating_records.json", "eating_records.csv",
            "mock_eating_records.json",
        ]
        for candidate in candidates:
            try:
                eating_records = load_eating_records(str(dir_path_obj / candidate))
                logger.info(f"自动发现进食记录文件: {candidate}")
                break
            except FileNotFoundError:
                continue

    logger.info(
        f"目录数据加载完成: 医嘱={len(orders)}条, "
        f"送餐={len(deliveries)}条, 进食={len(eating_records)}条"
    )

    return orders, deliveries, eating_records
