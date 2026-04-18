/**
 * 饮食医嘱闭环追踪系统 - TypeScript CLI 格式化输出模块
 *
 * 实现彩色格式化输出：KPI卡片、科室对比表、异常记录表、月度趋势。
 */

import chalk from "chalk";

// ============== 类型定义 ==============

export interface Anomaly {
  patient_id: string;
  dept: string;
  date: string;
  anomaly_type: string;
  severity: string;
  description: string;
  order_diet_type: string | null;
  delivered_diet_type: string | null;
  meal_type: string | null;
  reference: string | null;
}

export interface DeptStats {
  dept: string;
  total_orders: number;
  aligned_count: number;
  execution_rate: number;
  anomaly_count: number;
  type_mismatch_count: number;
  delivery_omission_count: number;
  eating_omission_count: number;
  rank: number | null;
}

export interface MonthlyStats {
  month: string;
  total_orders: number;
  execution_rate: number;
  anomaly_count: number;
}

export interface DetectionResult {
  total_records: number;
  anomaly_count: number;
  anomalies: Anomaly[];
  anomaly_by_type: Record<string, number>;
  anomaly_by_dept: Record<string, number>;
  aligned_count: number;
}

export interface AnalysisOutput {
  detection_result: DetectionResult;
  dept_stats: DeptStats[];
  monthly_stats: MonthlyStats[];
  overall_execution_rate: number;
  analysis_time: string;
  data_summary: {
    total_orders: number;
    total_deliveries: number;
    total_eating_records: number;
  };
}

// ============== 辅助函数 ==============

/**
 * 获取严重程度对应的颜色
 */
function severityColor(severity: string): typeof chalk.red {
  switch (severity.toLowerCase()) {
    case "error":
      return chalk.red;
    case "warning":
      return chalk.yellow;
    case "normal":
      return chalk.green;
    default:
      return chalk.white;
  }
}

/**
 * 获取异常类型的中文名称
 */
function anomalyTypeName(type: string): string {
  const typeMap: Record<string, string> = {
    type_mismatch: "饮食类型错误",
    delivery_omission: "遗漏送餐",
    eating_omission: "进食记录缺失",
    multi_delivery: "多送餐",
    delivery_time_abnormal: "送餐时间异常",
  };
  return typeMap[type] || type;
}

/**
 * 获取严重程度的中文名称
 */
function severityName(severity: string): string {
  const severityMap: Record<string, string> = {
    error: "严重",
    warning: "警告",
    normal: "正常",
  };
  return severityMap[severity.toLowerCase()] || severity;
}

/**
 * 格式化百分比
 */
function formatRate(rate: number): string {
  return (rate * 100).toFixed(2) + "%";
}

/**
 * 获取执行率对应的颜色（绿色系：高，黄色系：中，红色系：低）
 */
function rateColor(rate: number): typeof chalk.green {
  if (rate >= 0.9) return chalk.green;
  if (rate >= 0.7) return chalk.yellow;
  return chalk.red;
}

/**
 * 打印分隔线
 */
function printDivider(char: string = "─", width: number = 80): void {
  console.log(char.repeat(width));
}

/**
 * 打印空行
 */
function printBlank(): void {
  console.log("");
}

// ============== 格式化函数 ==============

/**
 * 格式化 KPI 卡片输出
 */
export function formatKPI(data: AnalysisOutput): void {
  const dr = data.detection_result;
  const rate = data.overall_execution_rate;

  printBlank();
  printDivider("═");
  console.log(chalk.cyan.bold("  饮 食 医 嘱 闭 环 追 踪 仪 表 盘 仪  "));
  printDivider("═");
  printBlank();

  // KPI 卡片行
  const kpiLine = [
    { label: "总医嘱数", value: dr.total_records.toString(), color: chalk.white },
    { label: "整体执行率", value: formatRate(rate), color: rateColor(rate) },
    { label: "异常记录", value: dr.anomaly_count.toString(), color: dr.anomaly_count > 0 ? chalk.red : chalk.green },
    { label: "三节点对齐", value: dr.aligned_count.toString(), color: chalk.cyan },
  ];

  // 第一行 KPI
  const cardWidth = 18;
  for (let i = 0; i < kpiLine.length; i++) {
    const kpi = kpiLine[i];
    const labelLine = kpi.label.padStart(cardWidth - 1, " ");
    const valueLine = kpi.value.padStart(cardWidth - 1, " ");
    process.stdout.write(chalk.dim("┌") + "─".repeat(cardWidth));
    if (i === kpiLine.length - 1) process.stdout.write(chalk.dim("┐\n"));
  }
  for (let i = 0; i < kpiLine.length; i++) {
    const kpi = kpiLine[i];
    const labelLine = kpi.label.padStart(cardWidth - 1, " ");
    process.stdout.write(chalk.dim("│") + labelLine);
    if (i === kpiLine.length - 1) process.stdout.write(chalk.dim("│\n"));
  }
  for (let i = 0; i < kpiLine.length; i++) {
    const kpi = kpiLine[i];
    const valueLine = kpi.value.padStart(cardWidth - 1, " ");
    process.stdout.write(chalk.dim("│") + kpi.color.bold(valueLine));
    if (i === kpiLine.length - 1) process.stdout.write(chalk.dim("│\n"));
  }
  for (let i = 0; i < kpiLine.length; i++) {
    const kpi = kpiLine[i];
    process.stdout.write(chalk.dim("└") + "─".repeat(cardWidth));
    if (i === kpiLine.length - 1) process.stdout.write(chalk.dim("┘\n"));
  }

  printBlank();

  // 异常类型统计
  console.log(chalk.cyan.bold("【异常类型统计】"));
  printDivider("─", 60);
  const typeNames: Record<string, string> = {
    type_mismatch: "饮食类型错误",
    delivery_omission: "遗漏送餐",
    eating_omission: "进食记录缺失",
    multi_delivery: "多送餐",
    delivery_time_abnormal: "送餐时间异常",
  };
  for (const [type, count] of Object.entries(dr.anomaly_by_type)) {
    const name = typeNames[type] || type;
    const prefix = count > 0 ? chalk.red("✗") : chalk.green("✓");
    console.log(`  ${prefix} ${name}: ${chalk.white(count.toString())} 条`);
  }

  printBlank();
}

/**
 * 格式化科室对比表
 */
export function formatDeptTable(deptStats: DeptStats[]): void {
  if (!deptStats || deptStats.length === 0) {
    console.log(chalk.yellow("  暂无科室统计数据"));
    return;
  }

  // 按执行率升序排列（低的在前面）
  const sortedDepts = [...deptStats].sort((a, b) => a.execution_rate - b.execution_rate);

  printBlank();
  console.log(chalk.cyan.bold("【科室执行率排名】（执行率低→高）"));
  printDivider("─", 80);

  // 表头
  const headers = ["排名", "科室", "总医嘱", "执行率", "异常数", "类型错误", "漏送餐", "缺进食"];
  const colWidths = [6, 12, 8, 10, 8, 10, 10, 10];

  // 打印表头
  let headerLine = "";
  for (let i = 0; i < headers.length; i++) {
    headerLine += chalk.dim(headers[i].padStart(colWidths[i], " ")) + " ";
  }
  console.log(headerLine);
  printDivider("─", 80);

  // 打印数据行
  for (const dept of sortedDepts) {
    const rank = dept.rank ?? "-";
    const rateStr = formatRate(dept.execution_rate);
    const row = [
      rank.toString().padStart(colWidths[0], " "),
      dept.dept.substring(0, 10).padStart(colWidths[1], " "),
      dept.total_orders.toString().padStart(colWidths[2], " "),
      rateStr.padStart(colWidths[3], " "),
      dept.anomaly_count.toString().padStart(colWidths[4], " "),
      dept.type_mismatch_count.toString().padStart(colWidths[5], " "),
      dept.delivery_omission_count.toString().padStart(colWidths[6], " "),
      dept.eating_omission_count.toString().padStart(colWidths[7], " "),
    ];

    // 根据执行率着色
    const rateColIndex = 3;
    const coloredRow = row.map((cell, idx) => {
      if (idx === rateColIndex) {
        return rateColor(dept.execution_rate)(cell);
      }
      return chalk.white(cell);
    });

    console.log(coloredRow.join(" "));
  }

  printBlank();
}

/**
 * 格式化异常记录表
 */
export function formatAnomalyTable(anomalies: Anomaly[], limit: number = 20): void {
  if (!anomalies || anomalies.length === 0) {
    console.log(chalk.green("  ✓ 暂无异常记录"));
    return;
  }

  printBlank();
  console.log(chalk.cyan.bold(`【异常记录明细】（显示前 ${Math.min(limit, anomalies.length)} 条）`));
  printDivider("─", 80);

  // 表头
  const headers = ["患者ID", "科室", "日期", "异常类型", "严重程度", "描述"];
  const colWidths = [12, 10, 12, 14, 8, 24];

  let headerLine = "";
  for (let i = 0; i < headers.length; i++) {
    headerLine += chalk.dim(headers[i].padStart(colWidths[i], " ").substring(0, colWidths[i])) + " ";
  }
  console.log(headerLine);
  printDivider("─", 80);

  // 打印数据行
  const displayAnomalies = anomalies.slice(0, limit);
  for (const anomaly of displayAnomalies) {
    const typeName = anomalyTypeName(anomaly.anomaly_type);
    const sevName = severityName(anomaly.severity);

    const row = [
      anomaly.patient_id.substring(0, 10).padStart(colWidths[0], " "),
      anomaly.dept.substring(0, 8).padStart(colWidths[1], " "),
      anomaly.date.padStart(colWidths[2], " "),
      typeName.substring(0, 12).padStart(colWidths[3], " "),
      sevName.padStart(colWidths[4], " "),
      anomaly.description.substring(0, 20).padEnd(colWidths[5], " "),
    ];

    // 根据严重程度着色
    const sevColIndex = 4;
    const coloredRow = row.map((cell, idx) => {
      if (idx === sevColIndex) {
        return severityColor(anomaly.severity)(cell);
      }
      return chalk.white(cell);
    });

    console.log(coloredRow.join(" "));
  }

  if (anomalies.length > limit) {
    console.log(chalk.dim(`  ... 还有 ${anomalies.length - limit} 条异常记录未显示`));
  }

  printBlank();
}

/**
 * 格式化月度趋势
 */
export function formatTrend(monthlyStats: MonthlyStats[]): void {
  if (!monthlyStats || monthlyStats.length === 0) {
    console.log(chalk.yellow("  暂无月度趋势数据"));
    return;
  }

  // 按月份升序排列
  const sortedMonths = [...monthlyStats].sort((a, b) => a.month.localeCompare(b.month));

  printBlank();
  console.log(chalk.cyan.bold("【月度执行率趋势】"));
  printDivider("─", 60);

  // 打印月份数据
  for (const month of sortedMonths) {
    const rateStr = formatRate(month.execution_rate);
    const barLength = Math.round(month.execution_rate * 30);
    const bar = "█".repeat(barLength) + "░".repeat(30 - barLength);
    const rateColored = rateColor(month.execution_rate)(rateStr);

    console.log(
      `  ${chalk.white(month.month)} ${rateColored} ${rateColor(month.execution_rate)(bar)} ` +
      `(异常: ${month.anomaly_count})`
    );
  }

  // 趋势线（简单可视化）
  printBlank();
  const minRate = Math.min(...sortedMonths.map((m) => m.execution_rate));
  const maxRate = Math.max(...sortedMonths.map((m) => m.execution_rate));
  console.log(chalk.dim(`  执行率范围: ${formatRate(minRate)} ~ ${formatRate(maxRate)}`));

  printBlank();
}

/**
 * 完整格式化分析结果（供 CLI 使用）
 */
export function formatAnalysisOutput(data: AnalysisOutput): void {
  // 数据概览
  printBlank();
  printDivider("═");
  console.log(chalk.cyan.bold("  数 据 概 览  "));
  printDivider("═");
  console.log(`  总医嘱数:     ${chalk.white(data.data_summary.total_orders.toString())}`);
  console.log(`  总送餐记录:   ${chalk.white(data.data_summary.total_deliveries.toString())}`);
  console.log(`  总进食记录:   ${chalk.white(data.data_summary.total_eating_records.toString())}`);
  console.log(`  分析时间:     ${chalk.dim(data.analysis_time)}`);

  // KPI 卡片
  formatKPI(data);

  // 科室对比表
  formatDeptTable(data.dept_stats);

  // 月度趋势
  formatTrend(data.monthly_stats);

  // 异常记录明细
  formatAnomalyTable(data.detection_result.anomalies, 20);
}

/**
 * 简化版输出（紧凑格式）
 */
export function formatCompact(data: AnalysisOutput): void {
  const rate = data.overall_execution_rate;
  const rateStr = formatRate(rate);

  console.log(chalk.cyan("【饮食医嘱闭环追踪】"));
  console.log(
    `  执行率: ${rateColor(rate)(rateStr)} | ` +
    `总医嘱: ${data.detection_result.total_records} | ` +
    `异常: ${data.detection_result.anomaly_count}`
  );

  if (data.dept_stats.length > 0) {
    const worst = [...data.dept_stats].sort((a, b) => a.execution_rate - b.execution_rate)[0];
    console.log(
      `  执行率最低: ${worst.dept} ${formatRate(worst.execution_rate)}`
    );
  }
}
