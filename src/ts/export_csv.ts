/**
 * CSV 导出模块
 *
 * 将分析结果导出为 CSV 格式：
 * 1. 异常记录明细表
 * 2. 科室汇总表
 */

import * as fs from "fs";
import * as path from "path";

/**
 * 异常记录类型
 */
export interface AnomalyRecord {
  patient_id: string;
  dept: string;
  date: string;
  anomaly_type: string;
  severity: string;
  description: string;
  order_diet_type: string | null;
  delivered_diet_type: string | null;
  meal_type: string;
  reference: string;
}

/**
 * 科室汇总记录类型
 */
export interface DeptSummaryRecord {
  dept: string;
  total_orders: number;
  aligned_count: number;
  execution_rate: number;
  anomaly_count: number;
  type_mismatch_count: number;
  delivery_omission_count: number;
  eating_omission_count: number;
  rank: number;
}

/**
 * 月度统计记录类型
 */
export interface MonthlyStatsRecord {
  month: string;
  total_orders: number;
  execution_rate: number;
  anomaly_count: number;
}

/**
 * 导出异常记录明细到 CSV 文件
 * @param anomalies 异常记录数组
 * @param outputPath 输出文件路径
 */
export function export_anomalies_csv(
  anomalies: AnomalyRecord[],
  outputPath: string
): void {
  // CSV 表头
  const headers = [
    "患者ID",
    "科室",
    "日期",
    "异常类型",
    "严重程度",
    "描述",
    "医嘱饮食类型",
    "实际送餐类型",
    "餐次",
    "原始数据引用",
  ];

  // 将异常记录转换为 CSV 行
  const rows = anomalies.map((anomaly) => [
    escapeCSV(anomaly.patient_id),
    escapeCSV(anomaly.dept),
    escapeCSV(anomaly.date),
    escapeCSV(anomaly.anomaly_type),
    escapeCSV(anomaly.severity),
    escapeCSV(anomaly.description),
    escapeCSV(anomaly.order_diet_type ?? ""),
    escapeCSV(anomaly.delivered_diet_type ?? ""),
    escapeCSV(anomaly.meal_type),
    escapeCSV(anomaly.reference),
  ]);

  // 构建 CSV 内容
  const csvContent = [headers.join(",")].concat(rows.map((row) => row.join(","))).join("\n");

  // 确保输出目录存在
  const outputDir = path.dirname(outputPath);
  if (!fs.existsSync(outputDir)) {
    fs.mkdirSync(outputDir, { recursive: true });
  }

  // 写入文件
  fs.writeFileSync(outputPath, "\ufeff" + csvContent, "utf-8"); // \ufeff 是 BOM，用于 Excel 正确识别 UTF-8
}

/**
 * 导出科室汇总表到 CSV 文件
 * @param deptStats 科室汇总数组
 * @param outputPath 输出文件路径
 */
export function export_dept_summary_csv(
  deptStats: DeptSummaryRecord[],
  outputPath: string
): void {
  // CSV 表头
  const headers = [
    "科室",
    "总医嘱数",
    "对齐记录数",
    "执行率",
    "异常总数",
    "类型错误数",
    "遗漏送餐数",
    "进食记录缺失数",
    "排名",
  ];

  // 将科室记录转换为 CSV 行
  const rows = deptStats.map((dept) => [
    escapeCSV(dept.dept),
    dept.total_orders.toString(),
    dept.aligned_count.toString(),
    (dept.execution_rate * 100).toFixed(2) + "%",
    dept.anomaly_count.toString(),
    dept.type_mismatch_count.toString(),
    dept.delivery_omission_count.toString(),
    dept.eating_omission_count.toString(),
    dept.rank.toString(),
  ]);

  // 构建 CSV 内容
  const csvContent = [headers.join(",")].concat(rows.map((row) => row.join(","))).join("\n");

  // 确保输出目录存在
  const outputDir = path.dirname(outputPath);
  if (!fs.existsSync(outputDir)) {
    fs.mkdirSync(outputDir, { recursive: true });
  }

  // 写入文件
  fs.writeFileSync(outputPath, "\ufeff" + csvContent, "utf-8");
}

/**
 * 导出月度统计表到 CSV 文件
 * @param monthlyStats 月度统计数组
 * @param outputPath 输出文件路径
 */
export function export_monthly_stats_csv(
  monthlyStats: MonthlyStatsRecord[],
  outputPath: string
): void {
  // CSV 表头
  const headers = [
    "月份",
    "总医嘱数",
    "执行率",
    "异常总数",
  ];

  // 将月度记录转换为 CSV 行
  const rows = monthlyStats.map((month) => [
    escapeCSV(month.month),
    month.total_orders.toString(),
    (month.execution_rate * 100).toFixed(2) + "%",
    month.anomaly_count.toString(),
  ]);

  // 构建 CSV 内容
  const csvContent = [headers.join(",")].concat(rows.map((row) => row.join(","))).join("\n");

  // 确保输出目录存在
  const outputDir = path.dirname(outputPath);
  if (!fs.existsSync(outputDir)) {
    fs.mkdirSync(outputDir, { recursive: true });
  }

  // 写入文件
  fs.writeFileSync(outputPath, "\ufeff" + csvContent, "utf-8");
}

/**
 * 转义 CSV 特殊字符
 * 如果字段包含逗号、引号或换行符，需要用双引号包裹
 */
function escapeCSV(field: string): string {
  const fieldStr = String(field);
  // 如果字段包含逗号、引号或换行符，用双引号包裹并转义内部引号
  if (fieldStr.includes(",") || fieldStr.includes('"') || fieldStr.includes("\n")) {
    return '"' + fieldStr.replace(/"/g, '""') + '"';
  }
  return fieldStr;
}

/**
 * 从分析结果 JSON 导出所有 CSV 文件
 * @param analysisResult 分析结果 JSON 对象
 * @param outputDir 输出目录路径
 */
export function exportAllCSV(
  analysisResult: Record<string, any>,
  outputDir: string
): { anomalies: string; deptSummary: string; monthlyStats: string } {
  const detectionResult = analysisResult.detection_result || {};

  // 1. 导出异常记录明细
  const anomaliesFile = path.join(outputDir, "anomalies.csv");
  export_anomalies_csv(detectionResult.anomalies || [], anomaliesFile);

  // 2. 导出科室汇总表（dept_stats 在顶层）
  const deptSummaryFile = path.join(outputDir, "dept_summary.csv");
  export_dept_summary_csv((analysisResult.dept_stats || []) as DeptSummaryRecord[], deptSummaryFile);

  // 3. 导出月度统计表（monthly_stats 在顶层）
  const monthlyStatsFile = path.join(outputDir, "monthly_stats.csv");
  export_monthly_stats_csv((analysisResult.monthly_stats || []) as MonthlyStatsRecord[], monthlyStatsFile);

  return {
    anomalies: anomaliesFile,
    deptSummary: deptSummaryFile,
    monthlyStats: monthlyStatsFile,
  };
}
