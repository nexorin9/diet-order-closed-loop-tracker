"""饮食医嘱闭环追踪系统 - 统计引擎

实现多维度执行率统计：
- 整体执行率 =（进食记录完整且类型正确的记录数）/ 总记录数
- 按科室统计
- 按月份统计
- 按饮食类型统计
"""

import logging
from collections import defaultdict
from typing import Dict, List, Optional

from .models import (
    AnomalyType,
    DeptStats,
    MonthlyStats,
    PatientDayRecord,
)

logger = logging.getLogger(__name__)


def calc_overall_rate(records: List[PatientDayRecord]) -> float:
    """计算整体执行率

    整体执行率 =（进食记录完整且类型正确的记录数，即 aligned 且无异常的记录）/ 总记录数

    Args:
        records: 对齐后的患者日记录列表

    Returns:
        整体执行率（0.0-1.0）
    """
    total = len(records)
    if total == 0:
        return 0.0

    # 执行率 = aligned 且无异常的记录 / 总记录
    # aligned 说明三节点全部对齐（医嘱→送餐→进食）
    # 但还需要排除类型错误（type_mismatch 异常）
    successful_count = 0
    for record in records:
        if not record.aligned:
            continue
        # 检查是否有 type_mismatch 异常（饮食类型错误是最严重的）
        has_type_error = any(
            a.anomaly_type == AnomalyType.TYPE_MISMATCH for a in record.anomalies
        )
        if not has_type_error:
            successful_count += 1

    rate = successful_count / total
    logger.info(f"整体执行率: {successful_count}/{total} = {rate:.2%}")
    return rate


def calc_rates_by_dept(records: List[PatientDayRecord]) -> List[DeptStats]:
    """按科室统计执行率

    Args:
        records: 对齐后的患者日记录列表

    Returns:
        科室统计列表
    """
    # 按科室分组
    dept_records: Dict[str, List[PatientDayRecord]] = defaultdict(list)
    for record in records:
        dept_records[record.dept].append(record)

    dept_stats_list: List[DeptStats] = []

    for dept, dept_records_list in dept_records.items():
        total = len(dept_records_list)
        aligned = sum(1 for r in dept_records_list if r.aligned)

        # 统计各类异常
        type_mismatch_count = 0
        delivery_omission_count = 0
        eating_omission_count = 0
        anomaly_count = 0

        for record in dept_records_list:
            for anomaly in record.anomalies:
                anomaly_count += 1
                if anomaly.anomaly_type == AnomalyType.TYPE_MISMATCH:
                    type_mismatch_count += 1
                elif anomaly.anomaly_type == AnomalyType.DELIVERY_OMISSION:
                    delivery_omission_count += 1
                elif anomaly.anomaly_type == AnomalyType.EATING_OMISSION:
                    eating_omission_count += 1

        # 计算执行率（aligned 且无 type_mismatch）
        successful = 0
        for record in dept_records_list:
            if not record.aligned:
                continue
            has_type_error = any(
                a.anomaly_type == AnomalyType.TYPE_MISMATCH for a in record.anomalies
            )
            if not has_type_error:
                successful += 1

        execution_rate = successful / total if total > 0 else 0.0

        dept_stats = DeptStats(
            dept=dept,
            total_orders=total,
            aligned_count=aligned,
            execution_rate=execution_rate,
            anomaly_count=anomaly_count,
            type_mismatch_count=type_mismatch_count,
            delivery_omission_count=delivery_omission_count,
            eating_omission_count=eating_omission_count,
        )
        dept_stats_list.append(dept_stats)

    # 按执行率升序排名（低执行率在前，便于发现问题科室）
    dept_stats_list.sort(key=lambda x: x.execution_rate)

    # 设置排名
    for i, stats in enumerate(dept_stats_list):
        stats.rank = i + 1

    logger.info(f"科室统计完成: 共 {len(dept_stats_list)} 个科室")
    for stats in dept_stats_list:
        logger.info(f"  {stats.dept}: 执行率={stats.execution_rate:.2%}, 排名={stats.rank}")

    return dept_stats_list


def calc_rates_by_month(records: List[PatientDayRecord]) -> List[MonthlyStats]:
    """按月份统计执行率

    Args:
        records: 对齐后的患者日记录列表

    Returns:
        月度统计列表
    """
    # 按月份分组
    month_records: Dict[str, List[PatientDayRecord]] = defaultdict(list)
    for record in records:
        # 从 date 字段提取月份（YYYY-MM-DD -> YYYY-MM）
        month = record.date[:7]  # 取前7个字符 "YYYY-MM"
        month_records[month].append(record)

    monthly_stats_list: List[MonthlyStats] = []

    for month, month_records_list in sorted(month_records.items()):
        total = len(month_records_list)
        aligned = sum(1 for r in month_records_list if r.aligned)

        # 计算执行率
        successful = 0
        for record in month_records_list:
            if not record.aligned:
                continue
            has_type_error = any(
                a.anomaly_type == AnomalyType.TYPE_MISMATCH for a in record.anomalies
            )
            if not has_type_error:
                successful += 1

        execution_rate = successful / total if total > 0 else 0.0

        # 统计异常数
        anomaly_count = sum(len(record.anomalies) for record in month_records_list)

        monthly_stats = MonthlyStats(
            month=month,
            total_orders=total,
            execution_rate=execution_rate,
            anomaly_count=anomaly_count,
        )
        monthly_stats_list.append(monthly_stats)

    logger.info(f"月度统计完成: 共 {len(monthly_stats_list)} 个月份")
    for stats in monthly_stats_list:
        logger.info(f"  {stats.month}: 执行率={stats.execution_rate:.2%}, 异常={stats.anomaly_count}")

    return monthly_stats_list


def calc_rates_by_diet_type(records: List[PatientDayRecord]) -> Dict[str, dict]:
    """按饮食类型统计执行率

    Args:
        records: 对齐后的患者日记录列表

    Returns:
        饮食类型统计字典 {diet_type: {total, execution_rate, anomaly_count, ...}}
    """
    # 按饮食类型分组（使用医嘱中的饮食类型）
    diet_type_records: Dict[str, List[PatientDayRecord]] = defaultdict(list)
    for record in records:
        if record.order and record.order.diet_type:
            diet_type = record.order.diet_type
            diet_type_records[diet_type].append(record)

    diet_type_stats: Dict[str, dict] = {}

    for diet_type, type_records_list in diet_type_records.items():
        total = len(type_records_list)
        aligned = sum(1 for r in type_records_list if r.aligned)

        # 计算执行率
        successful = 0
        for record in type_records_list:
            if not record.aligned:
                continue
            has_type_error = any(
                a.anomaly_type == AnomalyType.TYPE_MISMATCH for a in record.anomalies
            )
            if not has_type_error:
                successful += 1

        execution_rate = successful / total if total > 0 else 0.0

        # 统计各类异常
        type_mismatch_count = sum(
            1 for r in type_records_list
            for a in r.anomalies if a.anomaly_type == AnomalyType.TYPE_MISMATCH
        )
        delivery_omission_count = sum(
            1 for r in type_records_list
            for a in r.anomalies if a.anomaly_type == AnomalyType.DELIVERY_OMISSION
        )
        eating_omission_count = sum(
            1 for r in type_records_list
            for a in r.anomalies if a.anomaly_type == AnomalyType.EATING_OMISSION
        )
        anomaly_count = sum(len(r.anomalies) for r in type_records_list)

        diet_type_stats[diet_type] = {
            "total": total,
            "aligned": aligned,
            "execution_rate": execution_rate,
            "anomaly_count": anomaly_count,
            "type_mismatch_count": type_mismatch_count,
            "delivery_omission_count": delivery_omission_count,
            "eating_omission_count": eating_omission_count,
        }

    logger.info(f"饮食类型统计完成: 共 {len(diet_type_stats)} 种饮食类型")
    for diet_type, stats in diet_type_stats.items():
        logger.info(f"  {diet_type}: 执行率={stats['execution_rate']:.2%}")

    return diet_type_stats


def dept_comparison_report(dept_stats: List[DeptStats]) -> str:
    """生成科室对比报告

    Args:
        dept_stats: 科室统计列表

    Returns:
        格式化的科室对比报告字符串
    """
    lines = []
    lines.append("=" * 60)
    lines.append("科室执行率对比报告")
    lines.append("=" * 60)
    lines.append("")
    lines.append(f"{'排名':<4} {'科室':<15} {'执行率':<10} {'总医嘱':<8} {'类型错误':<8} {'遗漏送餐':<8} {'进食缺失':<8}")
    lines.append("-" * 60)

    for stats in dept_stats:
        rate_str = f"{stats.execution_rate:.2%}"
        lines.append(
            f"{stats.rank:<4} {stats.dept:<15} {rate_str:<10} "
            f"{stats.total_orders:<8} {stats.type_mismatch_count:<8} "
            f"{stats.delivery_omission_count:<8} {stats.eating_omission_count:<8}"
        )

    lines.append("")
    lines.append("说明：执行率 = (三节点对齐且无类型错误的记录数) / 总记录数")
    lines.append("")

    return "\n".join(lines)


def monthly_trend(monthly_stats: List[MonthlyStats]) -> str:
    """生成月度趋势分析

    Args:
        monthly_stats: 月度统计列表

    Returns:
        格式化的月度趋势分析字符串
    """
    lines = []
    lines.append("=" * 60)
    lines.append("月度执行率趋势")
    lines.append("=" * 60)
    lines.append("")
    lines.append(f"{'月份':<10} {'执行率':<10} {'总医嘱':<8} {'异常数':<8}")
    lines.append("-" * 40)

    for stats in monthly_stats:
        rate_str = f"{stats.execution_rate:.2%}"
        lines.append(f"{stats.month:<10} {rate_str:<10} {stats.total_orders:<8} {stats.anomaly_count:<8}")

    lines.append("")

    # 计算趋势（与上个月相比）
    if len(monthly_stats) >= 2:
        lines.append("趋势分析：")
        for i in range(1, len(monthly_stats)):
            prev = monthly_stats[i - 1]
            curr = monthly_stats[i]
            diff = curr.execution_rate - prev.execution_rate
            if diff > 0:
                trend = f"↑ +{diff:.2%}"
            elif diff < 0:
                trend = f"↓ {diff:.2%}"
            else:
                trend = "→ 持平"
            lines.append(f"  {prev.month} → {curr.month}: {trend}")

    lines.append("")

    return "\n".join(lines)


def generate_full_stats(records: List[PatientDayRecord]) -> dict:
    """生成完整统计数据（供 CLI 输出使用）

    Args:
        records: 对齐后的患者日记录列表

    Returns:
        包含所有统计数据的字典
    """
    overall_rate = calc_overall_rate(records)
    dept_stats = calc_rates_by_dept(records)
    monthly_stats = calc_rates_by_month(records)
    diet_type_stats = calc_rates_by_diet_type(records)

    # 转换为可序列化格式
    dept_stats_dict = [
        {
            "dept": s.dept,
            "total_orders": s.total_orders,
            "aligned_count": s.aligned_count,
            "execution_rate": round(s.execution_rate, 4),
            "anomaly_count": s.anomaly_count,
            "type_mismatch_count": s.type_mismatch_count,
            "delivery_omission_count": s.delivery_omission_count,
            "eating_omission_count": s.eating_omission_count,
            "rank": s.rank,
        }
        for s in dept_stats
    ]

    monthly_stats_dict = [
        {
            "month": s.month,
            "total_orders": s.total_orders,
            "execution_rate": round(s.execution_rate, 4),
            "anomaly_count": s.anomaly_count,
        }
        for s in monthly_stats
    ]

    result = {
        "overall_execution_rate": round(overall_rate, 4),
        "dept_stats": dept_stats_dict,
        "monthly_stats": monthly_stats_dict,
        "diet_type_stats": diet_type_stats,
    }

    logger.info(f"完整统计生成完成: 整体执行率={overall_rate:.2%}")
    return result
