/**
 * 配置文件加载器
 * 负责加载和解析 YAML 配置文件
 */

import * as fs from "fs";
import * as path from "path";
import * as yaml from "js-yaml";

export interface TimeWindowsConfig {
  order_to_delivery_min: number;
  order_to_delivery_max: number;
  delivery_to_eating_min: number;
  delivery_to_eating_max: number;
}

export interface DietTypeMapping {
  [key: string]: string;
}

export interface DeptMapping {
  [key: string]: string;
}

export interface AnomalyThresholds {
  execution_rate_warning: number;
  execution_rate_error: number;
  missed_delivery_warning: number;
  type_error_warning: number;
}

export interface OutputConfig {
  default_output_dir: string;
  html_template: string;
  color_output: boolean;
}

export interface AppConfig {
  time_windows: TimeWindowsConfig;
  diet_type_mapping: DietTypeMapping;
  dept_mapping: DeptMapping;
  dept_list: string[];
  diet_type_list: string[];
  anomaly_thresholds: AnomalyThresholds;
  output: OutputConfig;
}

/**
 * 默认配置
 */
const DEFAULT_CONFIG: AppConfig = {
  time_windows: {
    order_to_delivery_min: 0,
    order_to_delivery_max: 45,
    delivery_to_eating_min: 0,
    delivery_to_eating_max: 30,
  },
  diet_type_mapping: {
    standard: "标准饮食",
    soft: "软食",
    liquid: "流质",
    semi_liquid: "半流质",
    diabetic: "糖尿病饮食",
    low_salt: "低盐饮食",
    low_fat: "低脂饮食",
    low_protein: "低蛋白饮食",
    renal: "肾病患者饮食",
    npo: "禁食",
    custom: "自定义饮食",
  },
  dept_mapping: {
    endocrine: "内分泌科",
    cardiology: "心内科",
    nephrology: "肾内科",
    gastroenterology: "消化内科",
    oncology: "肿瘤科",
    neurology: "神经内科",
    respiratory: "呼吸内科",
    general_surgery: "普通外科",
  },
  dept_list: [
    "内分泌科",
    "心内科",
    "肾内科",
    "消化内科",
    "肿瘤科",
    "神经内科",
    "呼吸内科",
    "普通外科",
  ],
  diet_type_list: [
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
  anomaly_thresholds: {
    execution_rate_warning: 70,
    execution_rate_error: 50,
    missed_delivery_warning: 10,
    type_error_warning: 15,
  },
  output: {
    default_output_dir: "output",
    html_template: "templates/report.html",
    color_output: true,
  },
};

/**
 * 加载配置文件
 * @param configPath 配置文件路径（YAML格式）
 * @returns 解析后的配置对象
 */
export function loadConfig(configPath: string): AppConfig {
  if (!fs.existsSync(configPath)) {
    console.warn(`配置文件不存在: ${configPath}，使用默认配置`);
    return DEFAULT_CONFIG;
  }

  try {
    const fileContent = fs.readFileSync(configPath, "utf-8");
    const config = yaml.load(fileContent) as Partial<AppConfig>;

    // 深度合并配置，缺失部分使用默认值
    return deepMerge(DEFAULT_CONFIG, config);
  } catch (error) {
    console.error(`配置文件解析失败: ${configPath}`, error);
    console.warn("使用默认配置");
    return DEFAULT_CONFIG;
  }
}

/**
 * 深度合并两个对象
 */
function deepMerge(target: AppConfig, source: Partial<AppConfig>): AppConfig {
  const result = JSON.parse(JSON.stringify(target)) as AppConfig;

  if (source.time_windows) {
    result.time_windows = { ...target.time_windows, ...source.time_windows };
  }
  if (source.diet_type_mapping) {
    result.diet_type_mapping = { ...target.diet_type_mapping, ...source.diet_type_mapping };
  }
  if (source.dept_mapping) {
    result.dept_mapping = { ...target.dept_mapping, ...source.dept_mapping };
  }
  if (source.dept_list && source.dept_list.length > 0) {
    result.dept_list = source.dept_list;
  }
  if (source.diet_type_list && source.diet_type_list.length > 0) {
    result.diet_type_list = source.diet_type_list;
  }
  if (source.anomaly_thresholds) {
    result.anomaly_thresholds = { ...target.anomaly_thresholds, ...source.anomaly_thresholds };
  }
  if (source.output) {
    result.output = { ...target.output, ...source.output };
  }

  return result;
}

/**
 * 获取配置文件路径
 * 依次查找：指定路径 > 项目根目录/config.yaml > config.yaml.example
 */
export function resolveConfigPath(configPath?: string): string | null {
  const projectRoot = path.resolve(__dirname, "../..");

  if (configPath) {
    if (path.isAbsolute(configPath)) {
      return configPath;
    }
    return path.resolve(projectRoot, configPath);
  }

  // 依次查找
  const candidates = [
    path.join(projectRoot, "config.yaml"),
    path.join(projectRoot, "config.yaml.example"),
  ];

  for (const candidate of candidates) {
    if (fs.existsSync(candidate)) {
      return candidate;
    }
  }

  return null;
}

export default loadConfig;