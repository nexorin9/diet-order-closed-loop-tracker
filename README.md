# 饮食医嘱闭环追踪与执行率量化系统

饮食医嘱闭环追踪与执行率量化系统 —— 对接HIS饮食医嘱、营养科订餐系统和护理记录，构建「饮食医嘱→送餐确认→实际进食」三节点闭环追踪，检测饮食类型错误、遗漏送餐、进食记录缺失等异常，输出科室执行率仪表盘和整改清单，支持CLI和HTML可视化看板。

## 项目简介

本系统解决医院饮食医嘱执行过程中常见的三大问题：

1. **饮食类型错误**：患者收到的饮食与医嘱不符（如糖尿病患者收到普通饮食）
2. **遗漏送餐**：营养科未在规定时间内完成送餐
3. **进食记录缺失**：护理人员未记录患者实际进食情况

通过三节点数据对齐分析，系统可自动识别异常记录，生成科室执行率排名和整改建议。

## 系统架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           饮食医嘱闭环追踪系统                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐                   │
│  │   HIS 饮食   │    │  营养科订餐  │    │  护理进食   │                   │
│  │    医嘱      │───▶│    系统      │───▶│    记录      │                   │
│  │  (数据源1)   │    │  (数据源2)   │    │  (数据源3)   │                   │
│  └─────────────┘    └─────────────┘    └─────────────┘                   │
│         │                  │                  │                           │
│         ▼                  ▼                  ▼                           │
│  ┌─────────────────────────────────────────────────────────────┐            │
│  │                     三节点对齐引擎                           │            │
│  │  ─────────────────────────────────────────────────────────  │            │
│  │  患者ID + 日期 → 对齐三个节点 → 时间窗口验证 → 异常标记      │            │
│  └─────────────────────────────────────────────────────────────┘            │
│                                │                                            │
│                                ▼                                            │
│  ┌─────────────────────────────────────────────────────────────┐            │
│  │                     异常检测引擎                              │            │
│  │  ─────────────────────────────────────────────────────────  │            │
│  │  • 饮食类型错误检测  • 遗漏送餐检测  • 进食记录缺失检测       │            │
│  └─────────────────────────────────────────────────────────────┘            │
│                                │                                            │
│                                ▼                                            │
│  ┌─────────────────────────────────────────────────────────────┐            │
│  │                      统计引擎                                 │            │
│  │  ─────────────────────────────────────────────────────────  │            │
│  │  整体执行率 │ 按科室统计 │ 按月份趋势 │ 按饮食类型统计        │            │
│  └─────────────────────────────────────────────────────────────┘            │
│                                │                                            │
│                                ▼                                            │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐                   │
│  │  CLI 工具 │  │ HTML 报告 │  │ CSV 导出  │  │ HTTP API │                   │
│  │ analyze  │  │  report  │  │  export  │  │  serve   │                   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘                   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 架构说明

| 层级 | 模块 | 说明 |
|------|------|------|
| 数据源 | HIS饮食医嘱 | 患者ID、科室、医嘱时间、饮食类型 |
| 数据源 | 营养科订餐系统 | 患者ID、送餐时间、饮食类型、餐次 |
| 数据源 | 护理进食记录 | 患者ID、记录时间、是否进食、进食比例 |
| 核心引擎 | alignment_engine | 三节点时间窗口对齐 |
| 核心引擎 | detection_engine | 异常规则检测 |
| 核心引擎 | stats_engine | 执行率统计 |
| 接口层 | Python CLI | 命令行分析工具 |
| 接口层 | TypeScript CLI | 封装Python引擎，提供友好界面 |
| 接口层 | Flask API | HTTP REST接口 |
| 可视化 | HTML报告 | Chart.js图表 + KPI卡片 |

## 核心功能

- 三节点闭环追踪（饮食医嘱→送餐确认→实际进食）
- 多维度执行率统计（按科室/月份/饮食类型）
- 异常检测规则引擎
- CLI 工具（分析、报告、导出、API服务）
- HTML 可视化看板（Chart.js图表）
- Flask HTTP REST API
- CSV 数据导出

## 技术栈

- **核心引擎**：Python（Pydantic 数据验证 + 规则引擎）
- **CLI 与可视化**：TypeScript/Node.js（Commander.js + Chart.js + Chalk）
- **HTTP API**：Python Flask
- **数据格式**：JSON/CSV
- **配置管理**：YAML

## 目录结构

```
diet-order-closed-loop-tracker/
├── src/
│   ├── py/                      # Python 核心模块
│   │   ├── __init__.py
│   │   ├── models.py            # 数据模型（Pydantic）
│   │   ├── data_loader.py       # 数据加载器（JSON/CSV）
│   │   ├── alignment_engine.py  # 三节点对齐引擎
│   │   ├── detection_engine.py  # 异常检测引擎
│   │   ├── stats_engine.py      # 统计引擎
│   │   ├── analyzer.py          # 分析主管道
│   │   ├── cli.py               # Python CLI 入口
│   │   ├── server.py            # Flask HTTP API
│   │   ├── api.py               # API 封装
│   │   ├── config_loader.py     # YAML 配置加载
│   │   ├── text_reporter.py     # 文本报告生成器
│   │   └── mock_data_generator.py # 模拟数据生成器
│   └── ts/                      # TypeScript CLI
│       ├── cli.ts               # Commander.js 主程序
│       ├── formatters.ts        # 彩色格式化输出
│       ├── python_wrapper.ts    # Python 进程封装
│       ├── html_generator.ts    # HTML 报告生成
│       ├── export_csv.ts        # CSV 导出
│       ├── serve.ts             # API 服务封装
│       └── config_loader.ts     # 配置加载
├── data/                        # 数据目录
│   ├── mock_orders.json         # 模拟医嘱数据
│   ├── mock_deliveries.json     # 模拟送餐数据
│   └── mock_eating_records.json # 模拟进食记录
├── templates/
│   └── report.html              # HTML 报告模板
├── output/                      # 输出目录
├── logs/                        # 日志目录
├── config.yaml.example          # 配置文件示例
├── requirements.txt              # Python 依赖
├── pyproject.toml               # Python 项目配置
├── package.json                  # Node.js 项目配置
├── tsconfig.json                 # TypeScript 配置
├── .gitignore
├── README.md
└── buymeacoffee.png
```

## 安装

### 环境要求

- Python 3.9+
- Node.js 18+ (或 16+)
- npm 8+

### 1. Python 环境安装

```bash
# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 验证安装
python -c "import pydantic; print('Pydantic OK')"
```

### 2. Node.js 环境安装

```bash
# 安装依赖
npm install

# 编译 TypeScript
npx tsc

# 验证 CLI
node dist/cli.js --version
```

### 3. 全局安装（可选）

```bash
# Python CLI 全局安装
pip install -e .

# Node.js CLI 全局安装
npm install -g
```

## 使用方法

### 首先生成模拟数据

```bash
# 使用 Python 内模块方式运行
python -m src.py.mock_data_generator

# 或使用已编译的 CLI（全局安装后）
diet-tracker generate-data
```

模拟数据将生成到 `data/` 目录：
- `data/mock_orders.json` - 饮食医嘱
- `data/mock_deliveries.json` - 送餐记录
- `data/mock_eating_records.json` - 进食记录

### CLI 子命令详解

#### analyze - 分析数据

分析饮食医嘱闭环数据，输出 JSON 格式的统计结果。

```bash
# 基本用法
diet-tracker analyze --input data/ --output output/result.json

# 指定配置文件
diet-tracker analyze --input data/ --output output/result.json --config config.yaml

# 按科室过滤
diet-tracker analyze --input data/ --output output/result.json --dept-filter 内分泌科

# 按月份过滤
diet-tracker analyze --input data/ --output output/result.json --month-filter 2024-01

# 组合过滤
diet-tracker analyze --input data/ --output output/result.json --dept-filter 内分泌科 --month-filter 2024-01
```

**输出 JSON 结构**：

```json
{
  "summary": {
    "total_records": 1000,
    "overall_execution_rate": 78.5,
    "anomaly_count": 215,
    "type_error_count": 102,
    "missed_delivery_count": 56,
    "eating_omission_count": 57
  },
  "dept_stats": [...],
  "monthly_trend": [...],
  "anomaly_records": [...]
}
```

#### report - 生成 HTML 报告

生成可视化 HTML 看板，包含 KPI 卡片、图表和异常表格。

```bash
# 基本用法
diet-tracker report --input data/ --output output/report.html

# 指定配置文件
diet-tracker report --input data/ --output output/report.html --config config.yaml

# 按科室过滤
diet-tracker report --input data/ --output output/report.html --dept-filter 心内科
```

**HTML 报告包含**：
- KPI 卡片：总订单数、整体执行率、遗漏送餐率、类型错误率
- 科室对比柱状图：各科室执行率排名
- 月度趋势折线图：执行率月度变化
- 异常记录表格：可排序、可筛选的异常明细

#### serve - 启动 API 服务器

启动 Flask HTTP API 服务器。

```bash
# 基本用法（默认端口 8080）
diet-tracker serve

# 指定端口
diet-tracker serve --port 3000

# 指定配置文件
diet-tracker serve --port 3000 --config config.yaml
```

服务器启动后输出：
```
Diet Order API Server started on http://localhost:8080
Health check: http://localhost:8080/health
```

#### export - 导出 CSV

导出异常记录和科室汇总数据为 CSV 格式。

```bash
# 基本用法
diet-tracker export --input data/ --output output/

# 指定导出类型
diet-tracker export --input data/ --output output/ --type anomalies
diet-tracker export --input data/ --output output/ --type dept-summary
diet-tracker export --input data/ --output output/ --type all

# 按科室过滤
diet-tracker export --input data/ --output output/ --dept-filter 肾内科
```

**导出文件**：
- `anomalies_YYYYMMDD_HHMMSS.csv` - 异常记录明细
- `dept_summary_YYYYMMDD_HHMMSS.csv` - 科室汇总

### Python CLI（原生）

也可以直接使用 Python CLI，无需 Node.js：

```bash
# 分析数据
python -m src.py.cli analyze --input data/ --output output/result.json

# 生成文本报告
python -m src.py.cli analyze --input data/ --output output/result.json --format text

# 启动 API
python -m src.py.server --port 8080
```

## 配置文件说明

复制 `config.yaml.example` 为 `config.yaml` 并修改：

```bash
cp config.yaml.example config.yaml
```

### 配置项详解

#### time_windows - 时间窗口配置

| 参数 | 说明 | 默认值 |
|------|------|--------|
| order_to_delivery_min | 送餐最早时间（医嘱后分钟数） | 0 |
| order_to_delivery_max | 送餐最晚时间（医嘱后分钟数） | 45 |
| delivery_to_eating_min | 进食记录最早时间（送餐后分钟数） | 0 |
| delivery_to_eating_max | 进食记录最晚时间（送餐后分钟数） | 30 |

**调整建议**：
- 如果医院送餐较慢，可增大 `order_to_delivery_max`
- 如果护理记录不及时，可增大 `delivery_to_eating_max`

#### diet_type_mapping - 饮食类型映射

将系统中的饮食类型编码映射为中文显示名称：

```yaml
diabetic: "糖尿病饮食"
low_salt: "低盐饮食"
```

#### dept_mapping - 科室名称映射

将系统中的科室编码映射为标准名称：

```yaml
endocrine: "内分泌科"
cardiology: "心内科"
```

#### anomaly_thresholds - 异常阈值

| 参数 | 说明 | 默认值 |
|------|------|--------|
| execution_rate_warning | 执行率警告阈值（%） | 70 |
| execution_rate_error | 执行率错误阈值（%） | 50 |
| missed_delivery_warning | 遗漏送餐率警告阈值（%） | 10 |
| type_error_warning | 饮食类型错误率警告阈值（%） | 15 |

## API 文档

启动 API 服务器后，可通过 HTTP 请求访问：

```bash
# 启动服务器
diet-tracker serve --port 8080
```

### 端点列表

#### 健康检查

```
GET /health
```

**响应**：
```json
{
  "status": "ok",
  "timestamp": "2024-01-15T10:30:00"
}
```

#### 分析数据

```
POST /analyze
Content-Type: application/json

{
  "input_dir": "data/",
  "dept_filter": "内分泌科",
  "month_filter": "2024-01"
}
```

**响应**：
```json
{
  "summary": {
    "total_records": 1000,
    "overall_execution_rate": 78.5,
    "anomaly_count": 215
  },
  "dept_stats": [...],
  "monthly_trend": [...],
  "anomaly_records": [...]
}
```

#### 获取科室报告

```
GET /report/{dept_name}
```

**响应**：
```json
{
  "dept": "内分泌科",
  "execution_rate": 82.3,
  "report_path": "output/reports/endocrinology_20240115.html"
}
```

### Python API 客户端示例

```python
import requests

# 健康检查
resp = requests.get("http://localhost:8080/health")
print(resp.json())

# 分析数据
resp = requests.post("http://localhost:8080/analyze", json={
    "input_dir": "data/",
    "dept_filter": "内分泌科"
})
result = resp.json()
print(f"执行率: {result['summary']['overall_execution_rate']}%")
```

## 输出说明

### JSON 结果

```json
{
  "summary": {
    "total_records": 1000,
    "overall_execution_rate": 78.5,
    "anomaly_count": 215,
    "type_error_count": 102,
    "missed_delivery_count": 56,
    "eating_omission_count": 57
  },
  "dept_stats": [
    {
      "dept": "内分泌科",
      "total": 150,
      "execution_rate": 82.3,
      "anomaly_count": 27,
      "type_error_count": 12,
      "missed_delivery_count": 8,
      "eating_omission_count": 7
    }
  ],
  "monthly_trend": [
    {
      "month": "2024-01",
      "total": 300,
      "execution_rate": 76.2
    }
  ],
  "anomaly_records": [
    {
      "patient_id": "P001",
      "dept": "内分泌科",
      "date": "2024-01-15",
      "anomaly_types": ["type_error", "eating_omission"],
      "severity": "high",
      "details": {
        "ordered_diet": "糖尿病饮食",
        "delivered_diet": "标准饮食",
        "eating_recorded": false
      }
    }
  ]
}
```

### HTML 报告预览

打开生成的 HTML 文件，可看到：

1. **KPI 卡片行**
   - 总订单数：`1,000`
   - 整体执行率：`78.5%`（绿色正常/红色警告）
   - 遗漏送餐率：`5.6%`
   - 类型错误率：`10.2%`

2. **科室对比柱状图**
   - X 轴：科室名称
   - Y 轴：执行率（%）
   - 颜色：执行率≥70%绿色，50-70%黄色，<50%红色

3. **月度趋势折线图**
   - X 轴：月份
   - Y 轴：执行率（%）

4. **异常记录表格**
   - 列：患者ID、科室、日期、异常类型、严重程度
   - 支持排序和筛选

### CSV 导出格式

**异常记录明细** (`anomalies_*.csv`)：

| patient_id | dept | date | anomaly_type | severity | ordered_diet | delivered_diet | eating_recorded |
|------------|------|------|--------------|----------|-------------|---------------|----------------|

**科室汇总** (`dept_summary_*.csv`)：

| dept | total | execution_rate | anomaly_count | type_error | missed_delivery | eating_omission |
|------|-------|-----------------|---------------|------------|----------------|-----------------|

## 常见问题

### Q: 运行时出现 "Module not found" 错误

确保已安装所有依赖：
```bash
pip install -r requirements.txt
npm install
```

### Q: HTML 报告图表不显示

检查浏览器控制台是否有错误，确保网络正常（Chart.js 通过 CDN 加载）。

### Q: API 服务器启动失败

检查端口是否被占用：
```bash
diet-tracker serve --port 3000  # 使用其他端口
```

### Q: 如何处理自定义饮食类型？

在 `config.yaml` 的 `diet_type_mapping` 中添加映射。

### Q: 时间窗口如何调整？

修改 `config.yaml` 的 `time_windows` 部分，根据医院实际流程调整分钟数。

## 许可证

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
