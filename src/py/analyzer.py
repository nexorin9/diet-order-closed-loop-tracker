"""饮食医嘱闭环追踪系统 - 分析主管道

加载模拟数据→对齐引擎→检测引擎→统计引擎→输出结果。
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .alignment_engine import align_patient_day_records
from .config_loader import AppConfig
from .data_loader import load_from_directory
from .detection_engine import detect_anomalies, generate_detection_summary
from .models import (
    Anomaly,
    AnalysisOutput,
    DeptStats,
    DetectionResult,
    MonthlyStats,
    PatientDayRecord,
)
from .stats_engine import (
    calc_rates_by_dept,
    calc_rates_by_month,
    calc_rates_by_diet_type,
    calc_overall_rate,
    dept_comparison_report,
    monthly_trend,
)
from .text_reporter import generate_text_report, output_text_report

logger = logging.getLogger(__name__)


def load_and_align(
    input_dir: str,
    dept_filter: Optional[List[str]] = None,
    month_filter: Optional[List[str]] = None,
    config: Optional[AppConfig] = None,
) -> Tuple[List[PatientDayRecord], Dict[str, int]]:
    """加载数据并执行三节点对齐

    Args:
        input_dir: 数据目录路径
        dept_filter: 科室过滤列表（可选）
        month_filter: 月份过滤列表（可选）
        config: 配置对象（可选）

    Returns:
        (对齐后的患者日记录列表, 数据摘要字典)
    """
    # 加载数据
    orders, deliveries, eating_records = load_from_directory(input_dir)

    # 记录原始数据量
    data_summary = {
        "total_orders": len(orders),
        "total_deliveries": len(deliveries),
        "total_eating_records": len(eating_records),
    }

    # 对齐（使用配置中的时间窗口参数）
    if config and config.time_windows:
        aligned_records = align_patient_day_records(
            orders,
            deliveries,
            eating_records,
            order_to_delivery_max=config.time_windows.order_to_delivery_max,
            delivery_to_eating_max=config.time_windows.delivery_to_eating_max,
        )
    else:
        aligned_records = align_patient_day_records(orders, deliveries, eating_records)

    # 应用过滤器
    if dept_filter:
        aligned_records = [r for r in aligned_records if r.dept in dept_filter]
        logger.info(f"科室过滤后: {len(aligned_records)} 条记录")

    if month_filter:
        filtered = []
        for r in aligned_records:
            record_month = r.date[:7]  # YYYY-MM
            if record_month in month_filter:
                filtered.append(r)
        aligned_records = filtered
        logger.info(f"月份过滤后: {len(aligned_records)} 条记录")

    return aligned_records, data_summary


def run_detection(records: List[PatientDayRecord]) -> Tuple[List[PatientDayRecord], DetectionResult]:
    """执行异常检测

    Args:
        records: 对齐后的患者日记录列表

    Returns:
        (更新后的记录列表（含异常）, 检测结果)
    """
    # 检测异常
    anomalies = detect_anomalies(records)

    # 生成检测摘要
    detection_result = generate_detection_summary(records, anomalies)

    return records, detection_result


def run_stats(records: List[PatientDayRecord]) -> Tuple[float, List[DeptStats], List[MonthlyStats], Dict]:
    """执行统计分析

    Args:
        records: 对齐后的患者日记录列表

    Returns:
        (整体执行率, 科室统计, 月度统计, 饮食类型统计)
    """
    overall_rate = calc_overall_rate(records)
    dept_stats = calc_rates_by_dept(records)
    monthly_stats = calc_rates_by_month(records)
    diet_type_stats = calc_rates_by_diet_type(records)

    return overall_rate, dept_stats, monthly_stats, diet_type_stats


def analyze_pipeline(
    input_dir: str,
    output_path: Optional[str] = None,
    output_format: str = "json",
    dept_filter: Optional[List[str]] = None,
    month_filter: Optional[List[str]] = None,
    config: Optional[AppConfig] = None,
) -> AnalysisOutput:
    """主管道：加载数据→对齐→检测→统计→输出

    Args:
        input_dir: 数据目录路径
        output_path: 输出文件路径（可选）
        output_format: 输出格式（json/text），默认 json
        dept_filter: 科室过滤列表（可选）
        month_filter: 月份过滤列表（可选）
        config: 配置对象（可选）

    Returns:
        分析输出模型

    Raises:
        FileNotFoundError: 数据目录不存在
        ValueError: 数据格式错误
        RuntimeError: 分析管道执行失败
    """
    try:
        logger.info("=" * 60)
        logger.info("饮食医嘱闭环追踪分析管道开始")
        logger.info("=" * 60)

        # Step 1: 加载数据并对齐
        logger.info("Step 1: 加载数据并执行三节点对齐...")
        records, data_summary = load_and_align(input_dir, dept_filter, month_filter, config)
        logger.info(f"  对齐完成: 共 {len(records)} 条记录")

        # Step 2: 异常检测
        logger.info("Step 2: 执行异常检测...")
        records, detection_result = run_detection(records)
        logger.info(f"  检测完成: 共 {detection_result.anomaly_count} 条异常")

        # Step 3: 统计分析
        logger.info("Step 3: 执行统计分析...")
        overall_rate, dept_stats, monthly_stats, diet_type_stats = run_stats(records)
        logger.info(f"  统计完成: 整体执行率 = {overall_rate:.2%}")

        # Step 4: 构建输出
        analysis_time = datetime.now().isoformat()

        output = AnalysisOutput(
            detection_result=detection_result,
            dept_stats=dept_stats,
            monthly_stats=monthly_stats,
            overall_execution_rate=overall_rate,
            analysis_time=analysis_time,
            data_summary=data_summary,
        )

        # Step 5: 输出结果
        if output_path:
            logger.info(f"Step 4: 输出结果到 {output_path}...")
            output_to_file(output, output_path, output_format)

        logger.info("=" * 60)
        logger.info("分析管道完成")
        logger.info("=" * 60)

        return output

    except FileNotFoundError as e:
        logger.error(f"数据文件未找到: {e}")
        raise
    except ValueError as e:
        logger.error(f"数据格式错误: {e}")
        raise
    except Exception as e:
        logger.exception(f"分析管道执行失败: {e}")
        raise RuntimeError(f"分析管道执行失败: {e}") from e


def output_to_file(output: AnalysisOutput, output_path: str, output_format: str = "json") -> None:
    """将分析结果输出到文件

    Args:
        output: 分析输出模型
        output_path: 输出文件路径
        output_format: 输出格式（json/text）
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    if output_format == "json":
        # JSON 格式输出
        with open(path, "w", encoding="utf-8") as f:
            # 使用自定义序列化
            json.dump(
                output.model_dump(mode="json"),
                f,
                ensure_ascii=False,
                indent=2,
            )
        logger.info(f"JSON 结果已保存到: {output_path}")
    elif output_format == "text":
        # 文本格式输出（使用带 ANSI 颜色的文本报告器）
        output_text_report(output, str(path))
        logger.info(f"文本报告已保存到: {output_path}")
    else:
        raise ValueError(f"不支持的输出格式: {output_format}")


def get_anomalies_list(output: AnalysisOutput) -> List[Anomaly]:
    """从分析输出中获取异常列表

    Args:
        output: 分析输出模型

    Returns:
        异常列表
    """
    return output.detection_result.anomalies