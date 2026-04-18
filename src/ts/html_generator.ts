/**
 * 饮食医嘱闭环追踪系统 - HTML 报告生成器
 *
 * 读取 Python JSON 输出，填充 HTML 模板，生成完整可视化报告。
 */

import * as fs from "fs";
import * as path from "path";

export interface AnalysisResult {
  detection_result: {
    total_records: number;
    anomaly_count: number;
    anomalies: AnomalyRecord[];
    anomaly_by_type: Record<string, number>;
    anomaly_by_dept: Record<string, number>;
    aligned_count: number;
  };
  dept_stats: DeptStat[];
  monthly_stats: MonthlyStat[];
  overall_execution_rate: number;
  analysis_time: string;
  data_summary: {
    total_orders: number;
    total_deliveries: number;
    total_eating_records: number;
  };
}

export interface AnomalyRecord {
  patient_id: string;
  dept: string;
  date: string;
  anomaly_type: string;
  severity: string;
  description: string;
  order_diet_type?: string;
  delivered_diet_type?: string;
  meal_type?: string;
  reference?: string;
}

export interface DeptStat {
  dept: string;
  total_orders: number;
  aligned_count: number;
  execution_rate: number;
  anomaly_count: number;
  type_mismatch_count: number;
  delivery_omission_count: number;
  eating_omission_count: number;
  rank?: number;
}

export interface MonthlyStat {
  month: string;
  total_orders: number;
  execution_rate: number;
  anomaly_count: number;
}

/**
 * 加载 HTML 模板文件
 */
export function loadTemplate(templatePath: string): string {
  if (!fs.existsSync(templatePath)) {
    throw new Error(`HTML 模板文件不存在: ${templatePath}`);
  }
  return fs.readFileSync(templatePath, "utf-8");
}

/**
 * 生成 Chart.js 图表配置数据
 */
export function generateChartConfig(result: AnalysisResult): ChartData {
  // 科室对比图数据
  const deptLabels = result.dept_stats.map((d) => d.dept);
  const deptRates = result.dept_stats.map((d) => Math.round(d.execution_rate * 100));

  // 月度趋势图数据
  const sortedMonthly = [...result.monthly_stats].sort((a, b) =>
    a.month.localeCompare(b.month)
  );
  const monthLabels = sortedMonthly.map((m) => m.month);
  const monthRates = sortedMonthly.map((m) => Math.round(m.execution_rate * 100));

  return {
    deptLabels,
    deptRates,
    monthLabels,
    monthRates,
  };
}

export interface ChartData {
  deptLabels: string[];
  deptRates: number[];
  monthLabels: string[];
  monthRates: number[];
}

/**
 * 生成 KPI 卡片数据
 */
export function generateKPIData(result: AnalysisResult): KPIData {
  const total = result.detection_result.total_records;
  const anomalyCount = result.detection_result.anomaly_count;
  const typeMismatchCount = Object.values(result.detection_result.anomaly_by_type)
    .reduce((sum, val) => sum + (val || 0), 0);

  // 计算遗漏送餐率（有饮食医嘱但无送餐记录的）
  const missedDeliveryCount =
    result.detection_result.anomaly_by_type["delivery_omission"] || 0;

  const executionRate = result.overall_execution_rate * 100;
  const missedDeliveryRate = total > 0 ? (missedDeliveryCount / total) * 100 : 0;
  const typeErrorRate =
    total > 0 ? (typeMismatchCount / total) * 100 : 0;

  // 日期范围
  const months = result.monthly_stats.map((m) => m.month).sort();
  const dateRange =
    months.length > 0
      ? `${months[0]} ~ ${months[months.length - 1]}`
      : "全部";

  return {
    total,
    executionRate: Math.round(executionRate * 10) / 10,
    missedDeliveryRate: Math.round(missedDeliveryRate * 10) / 10,
    typeErrorRate: Math.round(typeErrorRate * 10) / 10,
    dateRange,
  };
}

export interface KPIData {
  total: number;
  executionRate: number;
  missedDeliveryRate: number;
  typeErrorRate: number;
  dateRange: string;
}

/**
 * 生成异常记录表格数据
 */
export function generateAnomalyTableData(
  result: AnalysisResult
): AnomalyRecord[] {
  return result.detection_result.anomalies.map((a) => ({
    patient_id: a.patient_id,
    dept: a.dept,
    date: a.date,
    anomaly_type: a.anomaly_type,
    severity: a.severity,
    description: a.description,
    order_diet_type: a.order_diet_type,
    delivered_diet_type: a.delivered_diet_type,
    meal_type: a.meal_type,
    reference: a.reference,
  }));
}

/**
 * 填充 HTML 模板，生成完整报告
 */
export function populateHTML(
  template: string,
  kpiData: KPIData,
  chartData: ChartData,
  anomalyData: AnomalyRecord[]
): string {
  let html = template;

  // 替换 KPI 数据
  const kpiJson = JSON.stringify({
    total: kpiData.total,
    executionRate: kpiData.executionRate,
    missedDeliveryRate: kpiData.missedDeliveryRate,
    typeErrorRate: kpiData.typeErrorRate,
    dateRange: kpiData.dateRange,
  });
  html = html.replace(
    /<script id="kpi-data" type="application\/json">[\s\S]*?<\/script>/,
    `<script id="kpi-data" type="application/json">\n${kpiJson}\n  </script>`
  );

  // 替换图表数据
  const chartJson = JSON.stringify({
    deptLabels: chartData.deptLabels,
    deptRates: chartData.deptRates,
    monthLabels: chartData.monthLabels,
    monthRates: chartData.monthRates,
  });
  html = html.replace(
    /<script id="chart-data" type="application\/json">[\s\S]*?<\/script>/,
    `<script id="chart-data" type="application/json">\n${chartJson}\n  </script>`
  );

  // 替换异常数据
  const anomalyJson = JSON.stringify(anomalyData);
  html = html.replace(
    /<script id="anomaly-data" type="application\/json">[\s\S]*?<\/script>/,
    `<script id="anomaly-data" type="application/json">\n${anomalyJson}\n  </script>`
  );

  return html;
}

/**
 * 保存 HTML 文件
 */
export function saveHTML(html: string, outputPath: string): void {
  const outputDir = path.dirname(outputPath);
  if (!fs.existsSync(outputDir)) {
    fs.mkdirSync(outputDir, { recursive: true });
  }
  fs.writeFileSync(outputPath, html, "utf-8");
  console.log(`HTML 报告已生成: ${outputPath}`);
}

/**
 * 主函数：从 JSON 文件生成 HTML 报告
 */
export function generateHTMLReport(
  jsonInputPath: string,
  templatePath: string,
  outputPath: string
): void {
  console.log(`读取分析结果: ${jsonInputPath}`);

  // 读取并解析 JSON
  const jsonContent = fs.readFileSync(jsonInputPath, "utf-8");
  const result: AnalysisResult = JSON.parse(jsonContent);

  // 加载模板
  console.log(`加载 HTML 模板: ${templatePath}`);
  const template = loadTemplate(templatePath);

  // 生成各部分数据
  const kpiData = generateKPIData(result);
  const chartData = generateChartConfig(result);
  const anomalyData = generateAnomalyTableData(result);

  // 填充 HTML
  const html = populateHTML(template, kpiData, chartData, anomalyData);

  // 保存
  saveHTML(html, outputPath);
}
