"""饮食医嘱闭环追踪系统 - 规则检测引擎

实现三类异常检测规则：
1）饮食类型错误：delivered_diet_type != ordered_diet_type
2）遗漏送餐：有医嘱但在时间窗口内无送餐记录
3）进食记录缺失：已送餐但在时间窗口内无进食记录

输出每条记录的异常列表和严重程度。
"""

import logging
from typing import Dict, List

from .models import (
    Anomaly,
    AnomalyType,
    DetectionResult,
    PatientDayRecord,
    Severity,
)

logger = logging.getLogger(__name__)


def check_type_consistency(record: PatientDayRecord) -> List[Anomaly]:
    """检查饮食类型一致性

    规则：delivered_diet_type != ordered_diet_type 为类型错误

    Args:
        record: 患者日记录

    Returns:
        异常列表（可能为空）
    """
    anomalies = []

    # 有医嘱且有送餐，才检查类型一致性
    if not record.has_order or not record.has_delivery:
        return anomalies

    ordered_diet = record.order.diet_type
    delivered_diet = record.delivery.diet_type

    if ordered_diet != delivered_diet:
        anomaly = Anomaly(
            patient_id=record.patient_id,
            dept=record.dept,
            date=record.date,
            anomaly_type=AnomalyType.TYPE_MISMATCH,
            severity=Severity.ERROR,  # 饮食类型错误为严重异常
            description=f"饮食类型不匹配：医嘱为「{ordered_diet}」，实际送餐为「{delivered_diet}」",
            order_diet_type=ordered_diet,
            delivered_diet_type=delivered_diet,
            meal_type=record.order.meal_type,
            reference=f"order_id={record.order.record_id}, delivery_id={record.delivery.delivery_id}",
        )
        anomalies.append(anomaly)

    return anomalies


def check_delivery_omission(record: PatientDayRecord) -> List[Anomaly]:
    """检查遗漏送餐

    规则：有医嘱但在时间窗口内无送餐记录

    Args:
        record: 患者日记录

    Returns:
        异常列表（可能为空）
    """
    anomalies = []

    # 有医嘱但无送餐记录
    if record.has_order and not record.has_delivery:
        anomaly = Anomaly(
            patient_id=record.patient_id,
            dept=record.dept,
            date=record.date,
            anomaly_type=AnomalyType.DELIVERY_OMISSION,
            severity=Severity.ERROR,  # 遗漏送餐为严重异常
            description=f"遗漏送餐：患者有饮食医嘱「{record.order.diet_type}」，但时间窗口内无送餐记录",
            order_diet_type=record.order.diet_type if record.order else None,
            delivered_diet_type=None,
            meal_type=record.order.meal_type if record.order else None,
            reference=f"order_id={record.order.record_id if record.order else None}",
        )
        anomalies.append(anomaly)

    return anomalies


def check_eating_omission(record: PatientDayRecord) -> List[Anomaly]:
    """检查进食记录缺失

    规则：已送餐但在时间窗口内无进食记录

    Args:
        record: 患者日记录

    Returns:
        异常列表（可能为空）
    """
    anomalies = []

    # 有送餐但无进食记录
    if record.has_delivery and not record.has_eating:
        anomaly = Anomaly(
            patient_id=record.patient_id,
            dept=record.dept,
            date=record.date,
            anomaly_type=AnomalyType.EATING_OMISSION,
            severity=Severity.WARNING,  # 进食记录缺失为警告级别
            description=f"进食记录缺失：已送餐「{record.delivery.diet_type}」，但时间窗口内无进食记录",
            order_diet_type=record.order.diet_type if record.order else None,
            delivered_diet_type=record.delivery.diet_type if record.delivery else None,
            meal_type=record.delivery.meal_type if record.delivery else None,
            reference=f"delivery_id={record.delivery.delivery_id if record.delivery else None}",
        )
        anomalies.append(anomaly)

    return anomalies


def check_multi_delivery(record: PatientDayRecord) -> List[Anomaly]:
    """检查多送餐

    规则：同一患者同一餐次多次送餐

    Args:
        record: 患者日记录

    Returns:
        异常列表（可能为空）
    """
    anomalies = []

    if record.delivery_count > 1:
        anomaly = Anomaly(
            patient_id=record.patient_id,
            dept=record.dept,
            date=record.date,
            anomaly_type=AnomalyType.MULTI_DELIVERY,
            severity=Severity.WARNING,  # 多送餐为警告级别
            description=f"多送餐：同一患者同一餐次送餐 {record.delivery_count} 次",
            order_diet_type=record.order.diet_type if record.order else None,
            delivered_diet_type=record.delivery.diet_type if record.delivery else None,
            meal_type=record.order.meal_type if record.order else None,
            reference=f"delivery_count={record.delivery_count}",
        )
        anomalies.append(anomaly)

    return anomalies


def detect_anomalies(records: List[PatientDayRecord]) -> List[Anomaly]:
    """检测所有异常

    遍历所有患者日期记录，应用所有检测规则。

    Args:
        records: 对齐后的患者日记录列表

    Returns:
        所有检测到的异常列表
    """
    all_anomalies: List[Anomaly] = []

    for record in records:
        # 1. 检查饮食类型一致性
        type_anomalies = check_type_consistency(record)
        all_anomalies.extend(type_anomalies)

        # 2. 检查遗漏送餐
        delivery_anomalies = check_delivery_omission(record)
        all_anomalies.extend(delivery_anomalies)

        # 3. 检查进食记录缺失
        eating_anomalies = check_eating_omission(record)
        all_anomalies.extend(eating_anomalies)

        # 4. 检查多送餐
        multi_delivery_anomalies = check_multi_delivery(record)
        all_anomalies.extend(multi_delivery_anomalies)

        # 更新记录的异常列表
        record.anomalies = type_anomalies + delivery_anomalies + eating_anomalies + multi_delivery_anomalies

    logger.info(f"异常检测完成: 共检测到 {len(all_anomalies)} 条异常记录")
    return all_anomalies


def generate_detection_summary(
    records: List[PatientDayRecord],
    anomalies: List[Anomaly],
) -> DetectionResult:
    """生成检测结果统计摘要

    Args:
        records: 对齐后的患者日记录列表
        anomalies: 检测到的异常列表

    Returns:
        检测结果模型
    """
    total_records = len(records)
    anomaly_count = len(anomalies)

    # 按类型统计
    anomaly_by_type: Dict[str, int] = {}
    for anomaly in anomalies:
        type_key = anomaly.anomaly_type.value
        anomaly_by_type[type_key] = anomaly_by_type.get(type_key, 0) + 1

    # 按科室统计
    anomaly_by_dept: Dict[str, int] = {}
    for anomaly in anomalies:
        anomaly_by_dept[anomaly.dept] = anomaly_by_dept.get(anomaly.dept, 0) + 1

    # 三节点对齐数
    aligned_count = sum(1 for r in records if r.aligned)

    result = DetectionResult(
        total_records=total_records,
        anomaly_count=anomaly_count,
        anomalies=anomalies,
        anomaly_by_type=anomaly_by_type,
        anomaly_by_dept=anomaly_by_dept,
        aligned_count=aligned_count,
    )

    logger.info(f"检测摘要: 总记录={total_records}, 异常={anomaly_count}, 对齐={aligned_count}")
    logger.info(f"按类型统计: {anomaly_by_type}")
    logger.info(f"按科室统计: {anomaly_by_dept}")

    return result
