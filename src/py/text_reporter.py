"""饮食医嘱闭环追踪系统 - 文本报告生成器

使用 ANSI 转义码着色，输出格式化的科室对比表格和异常摘要。
"""

from datetime import datetime
from typing import List, Optional

from .models import AnalysisOutput, DeptStats, Anomaly, AnomalyType, Severity


# ANSI 转义码
class Colors:
    """ANSI 颜色代码"""
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"

    # 前景色
    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"

    # 亮色
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"


def color_text(text: str, color: str) -> str:
    """给文本添加颜色"""
    return f"{color}{text}{Colors.RESET}"


def color_severity(severity: str) -> str:
    """根据严重程度返回颜色"""
    if severity == Severity.ERROR.value or severity == "error":
        return Colors.BRIGHT_RED
    elif severity == Severity.WARNING.value or severity == "warning":
        return Colors.BRIGHT_YELLOW
    elif severity == Severity.NORMAL.value or severity == "normal":
        return Colors.BRIGHT_GREEN
    return Colors.RESET


def color_anomaly_type(anomaly_type: str) -> str:
    """根据异常类型返回颜色"""
    if anomaly_type == AnomalyType.TYPE_MISMATCH.value:
        return Colors.BRIGHT_RED
    elif anomaly_type == AnomalyType.DELIVERY_OMISSION.value:
        return Colors.BRIGHT_YELLOW
    elif anomaly_type == AnomalyType.EATING_OMISSION.value:
        return Colors.BRIGHT_MAGNETA if hasattr(Colors, 'BRIGHT_MAGENTA') else Colors.MAGENTA
    elif anomaly_type == AnomalyType.MULTI_DELIVERY.value:
        return Colors.BRIGHT_CYAN if hasattr(Colors, 'BRIGHT_CYAN') else Colors.CYAN
    elif anomaly_type == AnomalyType.DELIVERY_TIME_ABNORMAL.value:
        return Colors.BRIGHT_BLUE
    return Colors.RESET


def severity_label(severity: str) -> str:
    """获取严重程度标签"""
    if severity == Severity.ERROR.value or severity == "error":
        return "[错误]"
    elif severity == Severity.WARNING.value or severity == "warning":
        return "[警告]"
    return "[正常]"


def anomaly_type_label(anomaly_type: str) -> str:
    """获取异常类型中文标签"""
    labels = {
        AnomalyType.TYPE_MISMATCH.value: "类型错误",
        AnomalyType.DELIVERY_OMISSION.value: "遗漏送餐",
        AnomalyType.EATING_OMISSION.value: "进食缺失",
        AnomalyType.MULTI_DELIVERY.value: "多送餐",
        AnomalyType.DELIVERY_TIME_ABNORMAL.value: "送餐异常",
    }
    return labels.get(anomaly_type, anomaly_type)


def format_execution_rate(rate: float) -> str:
    """格式化执行率，带颜色"""
    rate_percent = rate * 100
    if rate >= 0.9:
        color = Colors.BRIGHT_GREEN
    elif rate >= 0.7:
        color = Colors.BRIGHT_YELLOW
    else:
        color = Colors.BRIGHT_RED
    return color_text(f"{rate_percent:6.2f}%", color)


def format_kpi_card(label: str, value: str, value_color: str = Colors.BRIGHT_GREEN) -> str:
    """格式化 KPI 卡片"""
    return f"{Colors.DIM}{label}{Colors.RESET}  {color_text(value, value_color)}"


def format_separator(char: str = "─", width: int = 80) -> str:
    """格式化分隔线"""
    return color_text(char * width, Colors.DIM)


def format_header(text: str) -> str:
    """格式化标题"""
    return f"\n{color_text(text, Colors.BOLD + Colors.CYAN)}\n"


def format_subheader(text: str) -> str:
    """格式化子标题"""
    return f"{color_text(text, Colors.BOLD)}"


def format_dept_table(dept_stats: List[DeptStats]) -> str:
    """格式化科室对比表格"""
    if not dept_stats:
        return color_text("无科室统计数据", Colors.DIM)

    lines = []

    # 表头
    header = (
        f"{'科室':<12} "
        f"{'总医嘱':>8} "
        f"{'执行率':>10} "
        f"{'排名':>6} "
        f"{'类型错误':>10} "
        f"{'遗漏送餐':>10} "
        f"{'进食缺失':>10}"
    )
    lines.append(color_text(header, Colors.BOLD + Colors.CYAN))
    lines.append(format_separator("─", 76))

    # 按执行率排序（升序，低的在前）
    sorted_stats = sorted(dept_stats, key=lambda x: x.execution_rate)

    for stats in sorted_stats:
        rate_str = format_execution_rate(stats.execution_rate)
        rank_str = color_text(f"#{stats.rank}", Colors.DIM) if stats.rank else color_text("-", Colors.DIM)

        type_mismatch = color_text(f"{stats.type_mismatch_count:>8}", Colors.BRIGHT_RED if stats.type_mismatch_count > 0 else Colors.DIM)
        delivery_omission = color_text(f"{stats.delivery_omission_count:>8}", Colors.BRIGHT_YELLOW if stats.delivery_omission_count > 0 else Colors.DIM)
        eating_omission = color_text(f"{stats.eating_omission_count:>8}", Colors.MAGENTA if stats.eating_omission_count > 0 else Colors.DIM)

        line = (
            f"{stats.dept:<12} "
            f"{stats.total_orders:>8} "
            f"{rate_str} "
            f"{rank_str} "
            f"{type_mismatch} "
            f"{delivery_omission} "
            f"{eating_omission}"
        )
        lines.append(line)

    lines.append(format_separator("─", 76))

    return "\n".join(lines)


def format_anomaly_summary(anomalies: List[Anomaly], limit: int = 20) -> str:
    """格式化异常摘要"""
    if not anomalies:
        return color_text("未检测到异常", Colors.BRIGHT_GREEN)

    lines = []
    lines.append(format_separator("─", 76))

    # 按严重程度分组统计
    error_count = sum(1 for a in anomalies if a.severity == Severity.ERROR.value or a.severity == "error")
    warning_count = sum(1 for a in anomalies if a.severity == Severity.WARNING.value or a.severity == "warning")

    # 异常统计摘要
    summary_parts = []
    if error_count > 0:
        summary_parts.append(color_text(f"{error_count} 个错误", Colors.BRIGHT_RED))
    if warning_count > 0:
        summary_parts.append(color_text(f"{warning_count} 个警告", Colors.BRIGHT_YELLOW))

    if summary_parts:
        lines.append(f"异常摘要: {' | '.join(summary_parts)}")
        lines.append(format_separator("─", 76))

    # 显示部分异常记录
    display_anomalies = anomalies[:limit]
    for anomaly in display_anomalies:
        severity_color = color_severity(anomaly.severity)
        severity_str = color_text(severity_label(anomaly.severity), severity_color)
        type_str = color_text(f"[{anomaly_type_label(anomaly.anomaly_type)}]", color_anomaly_type(anomaly.anomaly_type))

        # 异常描述
        desc = color_text(anomaly.description, Colors.RESET)

        # 引用信息
        ref = f"{Colors.DIM}→ {anomaly.patient_id} {anomaly.dept} {anomaly.date}{Colors.RESET}"

        lines.append(f"{severity_str} {type_str} {desc}")
        lines.append(f"  {ref}")

    if len(anomalies) > limit:
        remaining = len(anomalies) - limit
        lines.append(color_text(f"\n... 还有 {remaining} 条异常记录（使用 --output 输出完整 JSON 查看）", Colors.DIM))

    lines.append(format_separator("─", 76))

    return "\n".join(lines)


def format_monthly_trend(monthly_stats: List) -> str:
    """格式化月度趋势"""
    if not monthly_stats:
        return color_text("无月度统计数据", Colors.DIM)

    lines = []

    # 表头
    header = (
        f"{'月份':<10} "
        f"{'总医嘱':>10} "
        f"{'执行率':>12} "
        f"{'异常数':>10}"
    )
    lines.append(color_text(header, Colors.BOLD + Colors.CYAN))
    lines.append(format_separator("─", 50))

    # 按月份排序
    sorted_stats = sorted(monthly_stats, key=lambda x: x.month)

    for stats in sorted_stats:
        rate_str = format_execution_rate(stats.execution_rate)

        line = (
            f"{stats.month:<10} "
            f"{stats.total_orders:>10} "
            f"{rate_str} "
            f"{color_text(str(stats.anomaly_count), Colors.BRIGHT_RED if stats.anomaly_count > 0 else Colors.DIM):>10}"
        )
        lines.append(line)

    lines.append(format_separator("─", 50))

    return "\n".join(lines)


def format_data_summary(data_summary: dict) -> str:
    """格式化数据摘要"""
    lines = []

    total_orders = data_summary.get("total_orders", 0)
    total_deliveries = data_summary.get("total_deliveries", 0)
    total_eating_records = data_summary.get("total_eating_records", 0)
    date_range = data_summary.get("date_range", "N/A")
    dept_count = data_summary.get("dept_count", 0)

    lines.append(format_separator("─", 50))
    lines.append(color_text("数据摘要", Colors.BOLD))
    lines.append(format_separator("─", 50))
    lines.append(f"  饮食医嘱:  {color_text(str(total_orders), Colors.CYAN)} 条")
    lines.append(f"  送餐记录:  {color_text(str(total_deliveries), Colors.CYAN)} 条")
    lines.append(f"  进食记录:  {color_text(str(total_eating_records), Colors.CYAN)} 条")
    lines.append(f"  日期范围:  {color_text(date_range, Colors.CYAN)}")
    lines.append(f"  涉及科室:  {color_text(str(dept_count), Colors.CYAN)} 个")
    lines.append(format_separator("─", 50))

    return "\n".join(lines)


def generate_text_report(output: AnalysisOutput) -> str:
    """生成完整的文本报告

    Args:
        output: 分析输出结果

    Returns:
        格式化的文本报告
    """
    lines = []

    # 标题
    lines.append("")
    lines.append(color_text("╔" + "═" * 78 + "╗", Colors.BOLD + Colors.CYAN))
    lines.append(color_text("║" + "饮食医嘱闭环追踪与执行率量化报告".center(78) + "║", Colors.BOLD + Colors.CYAN))
    lines.append(color_text("║" + "═" * 78 + "╝", Colors.BOLD + Colors.CYAN))

    # 分析时间
    analysis_time = output.analysis_time
    lines.append(f"\n{Colors.DIM}分析时间: {analysis_time}{Colors.RESET}")

    # KPI 卡片行
    overall_rate = output.overall_execution_rate
    total_records = output.detection_result.total_records
    anomaly_count = output.detection_result.anomaly_count
    aligned_count = output.detection_result.aligned_count

    lines.append("")
    lines.append(format_subheader("【核心指标】"))
    lines.append(f"  {format_kpi_card('整体执行率', f'{overall_rate * 100:.2f}%', Colors.BRIGHT_GREEN if overall_rate >= 0.9 else Colors.BRIGHT_YELLOW if overall_rate >= 0.7 else Colors.BRIGHT_RED)}")
    lines.append(f"  {format_kpi_card('总记录数', str(total_records), Colors.CYAN)}")
    lines.append(f"  {format_kpi_card('异常记录', str(anomaly_count), Colors.BRIGHT_RED if anomaly_count > 0 else Colors.BRIGHT_GREEN)}")
    lines.append(f"  {format_kpi_card('三节点对齐', str(aligned_count), Colors.CYAN)}")

    # 数据摘要
    if output.data_summary:
        lines.append("")
        lines.append(format_data_summary(output.data_summary))

    # 科室对比表格
    lines.append(format_header("【科室执行率排名】"))
    lines.append(format_dept_table(output.dept_stats))

    # 月度趋势
    if output.monthly_stats and len(output.monthly_stats) > 1:
        lines.append(format_header("【月度趋势】"))
        lines.append(format_monthly_trend(output.monthly_stats))

    # 异常摘要
    lines.append(format_header("【异常记录摘要】"))
    lines.append(format_anomaly_summary(output.detection_result.anomalies, limit=20))

    # 页脚
    lines.append("")
    lines.append(color_text(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", Colors.DIM))
    lines.append("")

    return "\n".join(lines)


def output_text_report(output: AnalysisOutput, output_path: Optional[str] = None) -> None:
    """输出文本报告到文件或标准输出

    Args:
        output: 分析输出结果
        output_path: 输出文件路径，如果为 None 则输出到标准输出
    """
    report = generate_text_report(output)

    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(report)
    else:
        print(report)
