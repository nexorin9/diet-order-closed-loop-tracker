"""饮食医嘱闭环追踪系统 - 三节点对齐引擎

以患者ID+日期为key，对齐「饮食医嘱→送餐确认→实际进食」三个节点，
处理多送餐（同一患者同餐多次送餐）和缺失记录情况。

时间窗口矩阵：
- 送餐须在医嘱后 0-45 分钟内
- 进食记录须在送餐后 0-30 分钟内
"""

import logging
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from .models import (
    Anomaly,
    AnomalyType,
    DietOrder,
    EatingRecord,
    MealDelivery,
    MealType,
    PatientDayRecord,
    Severity,
)

logger = logging.getLogger(__name__)

# 时间窗口配置（分钟）
ORDER_TO_DELIVERY_WINDOW_MIN = 0   # 送餐最早可在医嘱后0分钟
ORDER_TO_DELIVERY_WINDOW_MAX = 45  # 送餐最晚可在医嘱后45分钟
DELIVERY_TO_EATING_WINDOW_MIN = 0  # 进食记录最早可在送餐后0分钟
DELIVERY_TO_EATING_WINDOW_MAX = 30  # 进食记录最晚可在送餐后30分钟


def _make_date_key(dt: datetime) -> str:
    """生成日期字符串 key（YYYY-MM-DD）"""
    return dt.strftime("%Y-%m-%d")


def _make_patient_day_key(patient_id: str, date: str, meal_type: MealType) -> str:
    """生成患者日餐次复合key"""
    return f"{patient_id}_{date}_{meal_type.value}"


def _get_delivery_within_window(
    order: DietOrder,
    deliveries: List[MealDelivery],
    window_min: int,
    window_max: int,
) -> Optional[MealDelivery]:
    """从候选送餐列表中找到时间窗口内最近的一次送餐

    Args:
        order: 饮食医嘱
        deliveries: 候选送餐记录列表
        window_min: 时间窗口下限（分钟）
        window_max: 时间窗口上限（分钟）

    Returns:
        时间窗口内最近的送餐记录，若无则返回 None
    """
    order_time = order.order_time
    best_delivery: Optional[MealDelivery] = None
    best_diff: Optional[timedelta] = None

    for delivery in deliveries:
        # 必须是同一餐次
        if delivery.meal_type != order.meal_type:
            continue

        diff = delivery.delivery_time - order_time

        # 送餐时间必须在医嘱后 window_min 到 window_max 分钟之间
        if diff < timedelta(minutes=window_min):
            continue
        if diff > timedelta(minutes=window_max):
            continue

        # 取最近的一次
        if best_diff is None or abs(diff) < abs(best_diff):
            best_diff = diff
            best_delivery = delivery

    return best_delivery


def _get_eating_within_window(
    delivery: MealDelivery,
    eating_records: List[EatingRecord],
    window_min: int,
    window_max: int,
) -> Optional[EatingRecord]:
    """从候选进食记录列表中找到时间窗口内的一次进食记录

    Args:
        delivery: 送餐记录
        eating_records: 候选进食记录列表
        window_min: 时间窗口下限（分钟）
        window_max: 时间窗口上限（分钟）

    Returns:
        时间窗口内的进食记录，若无则返回 None
    """
    delivery_time = delivery.delivery_time

    for record in eating_records:
        # 必须是同一餐次
        if record.meal_type != delivery.meal_type:
            continue

        diff = record.record_time - delivery_time

        # 进食记录时间必须在送餐后 window_min 到 window_max 分钟之间
        if diff < timedelta(minutes=window_min):
            continue
        if diff > timedelta(minutes=window_max):
            continue

        return record

    return None


def align_patient_day_records(
    orders: List[DietOrder],
    deliveries: List[MealDelivery],
    eating_records: List[EatingRecord],
    order_to_delivery_max: int = ORDER_TO_DELIVERY_WINDOW_MAX,
    delivery_to_eating_max: int = DELIVERY_TO_EATING_WINDOW_MAX,
) -> List[PatientDayRecord]:
    """对齐患者日记录（饮食医嘱→送餐确认→实际进食）

    Args:
        orders: 饮食医嘱列表
        deliveries: 送餐记录列表
        eating_records: 进食记录列表
        order_to_delivery_max: 送餐最晚在医嘱后多少分钟内（默认45）
        delivery_to_eating_max: 进食记录最晚在送餐后多少分钟内（默认30）

    Returns:
        对齐后的患者日记录列表
    """
    logger.info(
        f"开始对齐: 医嘱={len(orders)}条, 送餐={len(deliveries)}条, "
        f"进食记录={len(eating_records)}条"
    )

    # 按 patient_id + date + meal_type 建立索引
    orders_index: Dict[str, List[DietOrder]] = defaultdict(list)
    for order in orders:
        date_key = _make_date_key(order.order_time)
        key = _make_patient_day_key(order.patient_id, date_key, order.meal_type)
        orders_index[key].append(order)

    deliveries_index: Dict[str, List[MealDelivery]] = defaultdict(list)
    for delivery in deliveries:
        date_key = _make_date_key(delivery.delivery_time)
        key = _make_patient_day_key(delivery.patient_id, date_key, delivery.meal_type)
        deliveries_index[key].append(delivery)

    eating_index: Dict[str, List[EatingRecord]] = defaultdict(list)
    for record in eating_records:
        date_key = _make_date_key(record.record_time)
        key = _make_patient_day_key(record.patient_id, date_key, record.meal_type)
        eating_index[key].append(record)

    # 收集所有出现过的 key（以医嘱为主）
    all_keys = set(orders_index.keys())

    # 也加入只有送餐或进食记录的key（处理只有部分数据的情况）
    all_keys.update(deliveries_index.keys())
    all_keys.update(eating_index.keys())

    results: List[PatientDayRecord] = []

    for key in all_keys:
        parts = key.rsplit("_", 2)
        if len(parts) != 3:
            logger.warning(f"无法解析key: {key}")
            continue

        patient_id, date, meal_type_str = parts
        try:
            meal_type = MealType(meal_type_str)
        except ValueError:
            logger.warning(f"无效的餐次类型: {meal_type_str}，跳过记录: {key}")
            continue

        # 验证日期格式
        try:
            from datetime import datetime
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            logger.warning(f"无效的日期格式: {date}，跳过记录: {key}")
            continue

        # 获取该key对应的医嘱列表
        order_list = orders_index.get(key, [])

        # 获取该key对应的送餐列表
        delivery_list = deliveries_index.get(key, [])

        # 获取该key对应的进食记录列表
        eating_list = eating_index.get(key, [])

        # 统计送餐次数（用于检测多送餐）
        delivery_count = len(delivery_list)

        if not order_list:
            # 没有医嘱但有送餐或进食记录——跳过（数据不一致）
            logger.debug(f"无医嘱记录，跳过: {key}")
            continue

        # 取第一条医嘱（正常情况下每个key应该只有一条医嘱）
        order = order_list[0]

        # 查找时间窗口内的送餐记录
        matched_delivery = _get_delivery_within_window(
            order, delivery_list,
            ORDER_TO_DELIVERY_WINDOW_MIN, order_to_delivery_max
        )

        # 查找时间窗口内的进食记录
        matched_eating: Optional[EatingRecord] = None
        if matched_delivery:
            matched_eating = _get_eating_within_window(
                matched_delivery, eating_list,
                DELIVERY_TO_EATING_WINDOW_MIN, delivery_to_eating_max
            )

        # 构建患者日记录
        patient_record = PatientDayRecord(
            patient_id=patient_id,
            dept=order.dept,
            date=date,
            order=order,
            has_order=True,
            delivery=matched_delivery,
            has_delivery=matched_delivery is not None,
            delivery_count=delivery_count,
            eating=matched_eating,
            has_eating=matched_eating is not None,
            aligned=False,
            anomalies=[],
        )

        # 判断三节点是否全部对齐
        if patient_record.has_order and patient_record.has_delivery and patient_record.has_eating:
            patient_record.aligned = True

        results.append(patient_record)

    logger.info(f"对齐完成: 共 {len(results)} 条患者日记录")

    # 统计信息
    aligned_count = sum(1 for r in results if r.aligned)
    logger.info(f"三节点完全对齐: {aligned_count}/{len(results)}")

    return results


def get_unaligned_records(
    records: List[PatientDayRecord],
) -> List[PatientDayRecord]:
    """获取未对齐的记录

    Args:
        records: 对齐后的患者日记录列表

    Returns:
        未对齐的记录列表
    """
    return [r for r in records if not r.aligned]


def get_multi_delivery_records(
    records: List[PatientDayRecord],
) -> List[PatientDayRecord]:
    """获取多送餐记录

    Args:
        records: 对齐后的患者日记录列表

    Returns:
        送餐次数 > 1 的记录列表
    """
    return [r for r in records if r.delivery_count > 1]


def summarize_alignment(records: List[PatientDayRecord]) -> dict:
    """生成对齐摘要

    Args:
        records: 对齐后的患者日记录列表

    Returns:
        包含对齐统计信息的字典
    """
    total = len(records)
    if total == 0:
        return {
            "total": 0,
            "aligned": 0,
            "unaligned": 0,
            "alignment_rate": 0.0,
            "multi_delivery_count": 0,
        }

    aligned = sum(1 for r in records if r.aligned)
    multi_delivery = sum(1 for r in records if r.delivery_count > 1)

    return {
        "total": total,
        "aligned": aligned,
        "unaligned": total - aligned,
        "alignment_rate": aligned / total if total > 0 else 0.0,
        "multi_delivery_count": multi_delivery,
    }
