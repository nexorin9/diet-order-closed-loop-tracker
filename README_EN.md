# Diet Order Closed-Loop Tracker and Execution Rate Quantification System

A closed-loop tracking system for hospital diet orders that integrates with HIS diet orders, nutrition department meal ordering system, and nursing records. It constructs a three-node closed-loop tracking of "Diet Order → Meal Delivery Confirmation → Actual Consumption", detects anomalies such as diet type errors, missed deliveries, and missing eating records, outputs department execution rate dashboards and rectification checklists, supporting CLI and HTML visualization dashboards.

## Project Overview

This system addresses three common issues in hospital diet order execution:

1. **Diet Type Error**: Patient receives food that doesn't match the order (e.g., diabetic patient receives regular diet)
2. **Missed Delivery**: Nutrition department fails to complete meal delivery within the required time
3. **Missing Eating Record**: Nursing staff fail to record patient's actual eating status

Through three-node data alignment analysis, the system automatically identifies anomalous records and generates department execution rate rankings with rectification suggestions.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    Diet Order Closed-Loop Tracking System                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐                   │
│  │   HIS Diet  │    │   Nutrition │    │   Nursing   │                   │
│  │    Order    │───▶│    Meal     │───▶│    Eating  │                   │
│  │ (DataSrc 1) │    │ (DataSrc 2) │    │ (DataSrc 3) │                   │
│  └─────────────┘    └─────────────┘    └─────────────┘                   │
│         │                  │                  │                           │
│         ▼                  ▼                  ▼                           │
│  ┌─────────────────────────────────────────────────────────────┐            │
│  │                     Three-Node Alignment Engine              │            │
│  │  ─────────────────────────────────────────────────────────  │            │
│  │  PatientID + Date → Align Three Nodes → Time Window Verify │            │
│  └─────────────────────────────────────────────────────────────┘            │
│                                │                                            │
│                                ▼                                            │
│  ┌─────────────────────────────────────────────────────────────┐            │
│  │                      Anomaly Detection Engine                │            │
│  │  ─────────────────────────────────────────────────────────  │            │
│  │  • Diet Type Error  • Missed Delivery  • Eating Omission    │            │
│  └─────────────────────────────────────────────────────────────┘            │
│                                │                                            │
│                                ▼                                            │
│  ┌─────────────────────────────────────────────────────────────┐            │
│  │                        Statistics Engine                     │            │
│  │  ─────────────────────────────────────────────────────────  │            │
│  │  Overall Rate │ By Dept │ Monthly Trend │ By Diet Type     │            │
│  └─────────────────────────────────────────────────────────────┘            │
│                                │                                            │
│                                ▼                                            │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐                   │
│  │ CLI Tool │  │ HTML Rpt │  │ CSV Exp  │  │HTTP API │                   │
│  │ analyze  │  │  report  │  │  export  │  │  serve   │                   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘                   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Architecture Description

| Layer | Module | Description |
|-------|--------|-------------|
| Data Source | HIS Diet Order | Patient ID, Department, Order Time, Diet Type |
| Data Source | Nutrition Meal System | Patient ID, Delivery Time, Diet Type, Meal Type |
| Data Source | Nursing Eating Record | Patient ID, Record Time, Whether Ate, Eating Ratio |
| Core Engine | alignment_engine | Three-node time window alignment |
| Core Engine | detection_engine | Anomaly rule detection |
| Core Engine | stats_engine | Execution rate statistics |
| Interface Layer | Python CLI | Command-line analysis tool |
| Interface Layer | TypeScript CLI | Wraps Python engine with friendly interface |
| Interface Layer | Flask API | HTTP REST interface |
| Visualization | HTML Report | Chart.js charts + KPI cards |

## Core Features

- Three-node closed-loop tracking (Diet Order → Meal Delivery → Actual Eating)
- Multi-dimensional execution rate statistics (by department/month/diet type)
- Anomaly detection rule engine
- CLI tools (analyze, report, export, API server)
- HTML visualization dashboard (Chart.js charts)
- Flask HTTP REST API
- CSV data export

## Tech Stack

- **Core Engine**: Python (Pydantic data validation + rule engine)
- **CLI & Visualization**: TypeScript/Node.js (Commander.js + Chart.js + Chalk)
- **HTTP API**: Python Flask
- **Data Format**: JSON/CSV
- **Configuration**: YAML

## Directory Structure

```
diet-order-closed-loop-tracker/
├── src/
│   ├── py/                      # Python core modules
│   │   ├── __init__.py
│   │   ├── models.py            # Data models (Pydantic)
│   │   ├── data_loader.py       # Data loader (JSON/CSV)
│   │   ├── alignment_engine.py  # Three-node alignment engine
│   │   ├── detection_engine.py  # Anomaly detection engine
│   │   ├── stats_engine.py      # Statistics engine
│   │   ├── analyzer.py          # Analysis pipeline
│   │   ├── cli.py               # Python CLI entry
│   │   ├── server.py            # Flask HTTP API
│   │   ├── api.py               # API wrapper
│   │   ├── config_loader.py     # YAML config loader
│   │   ├── text_reporter.py     # Text report generator
│   │   └── mock_data_generator.py # Mock data generator
│   └── ts/                      # TypeScript CLI
│       ├── cli.ts               # Commander.js main program
│       ├── formatters.ts        # Colorful formatting output
│       ├── python_wrapper.ts    # Python process wrapper
│       ├── html_generator.ts    # HTML report generator
│       ├── export_csv.ts        # CSV export
│       ├── serve.ts             # API server wrapper
│       └── config_loader.ts     # Config loader
├── data/                        # Data directory
│   ├── mock_orders.json         # Mock order data
│   ├── mock_deliveries.json     # Mock delivery data
│   └── mock_eating_records.json # Mock eating records
├── templates/
│   └── report.html              # HTML report template
├── output/                      # Output directory
├── logs/                        # Log directory
├── config.yaml.example          # Config file example
├── requirements.txt              # Python dependencies
├── pyproject.toml               # Python project config
├── package.json                  # Node.js project config
├── tsconfig.json                 # TypeScript config
├── .gitignore
├── README.md
└── buymeacoffee.png
```

## Installation

### Requirements

- Python 3.9+
- Node.js 18+ (or 16+)
- npm 8+

### 1. Python Environment Setup

```bash
# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Verify installation
python -c "import pydantic; print('Pydantic OK')"
```

### 2. Node.js Environment Setup

```bash
# Install dependencies
npm install

# Compile TypeScript
npx tsc

# Verify CLI
node dist/cli.js --version
```

### 3. Global Installation (Optional)

```bash
# Python CLI global install
pip install -e .

# Node.js CLI global install
npm install -g
```

## Usage

### First, Generate Mock Data

```bash
# Using Python module
python -m src.py.mock_data_generator

# Or using compiled CLI (after global install)
diet-tracker generate-data
```

Mock data will be generated to `data/` directory:
- `data/mock_orders.json` - Diet orders
- `data/mock_deliveries.json` - Meal delivery records
- `data/mock_eating_records.json` - Eating records

### CLI Subcommands

#### analyze - Analyze Data

Analyze diet order closed-loop data and output JSON format statistics.

```bash
# Basic usage
diet-tracker analyze --input data/ --output output/result.json

# Specify config file
diet-tracker analyze --input data/ --output output/result.json --config config.yaml

# Filter by department
diet-tracker analyze --input data/ --output output/result.json --dept-filter 内分泌科

# Filter by month
diet-tracker analyze --input data/ --output output/result.json --month-filter 2024-01

# Combined filters
diet-tracker analyze --input data/ --output output/result.json --dept-filter 内分泌科 --month-filter 2024-01
```

**Output JSON Structure**:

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

#### report - Generate HTML Report

Generate visualized HTML dashboard with KPI cards, charts, and anomaly tables.

```bash
# Basic usage
diet-tracker report --input data/ --output output/report.html

# Specify config file
diet-tracker report --input data/ --output output/report.html --config config.yaml

# Filter by department
diet-tracker report --input data/ --output output/report.html --dept-filter 心内科
```

**HTML Report Contains**:
- KPI Cards: Total Orders, Overall Execution Rate, Missed Delivery Rate, Type Error Rate
- Department Comparison Bar Chart: Execution rate ranking by department
- Monthly Trend Line Chart: Monthly execution rate changes
- Anomaly Records Table: Sortable, filterable anomaly details

#### serve - Start API Server

Start Flask HTTP API server.

```bash
# Basic usage (default port 8080)
diet-tracker serve

# Specify port
diet-tracker serve --port 3000

# Specify config file
diet-tracker serve --port 3000 --config config.yaml
```

After server starts:
```
Diet Order API Server started on http://localhost:8080
Health check: http://localhost:8080/health
```

#### export - Export CSV

Export anomaly records and department summary data in CSV format.

```bash
# Basic usage
diet-tracker export --input data/ --output output/

# Specify export type
diet-tracker export --input data/ --output output/ --type anomalies
diet-tracker export --input data/ --output output/ --type dept-summary
diet-tracker export --input data/ --output output/ --type all

# Filter by department
diet-tracker export --input data/ --output output/ --dept-filter 肾内科
```

**Export Files**:
- `anomalies_YYYYMMDD_HHMMSS.csv` - Anomaly record details
- `dept_summary_YYYYMMDD_HHMMSS.csv` - Department summary

### Python CLI (Native)

You can also use Python CLI directly without Node.js:

```bash
# Analyze data
python -m src.py.cli analyze --input data/ --output output/result.json

# Generate text report
python -m src.py.cli analyze --input data/ --output output/result.json --format text

# Start API
python -m src.py.server --port 8080
```

## Configuration

Copy `config.yaml.example` to `config.yaml` and modify:

```bash
cp config.yaml.example config.yaml
```

### Configuration Details

#### time_windows - Time Window Configuration

| Parameter | Description | Default |
|-----------|-------------|---------|
| order_to_delivery_min | Earliest delivery time (minutes after order) | 0 |
| order_to_delivery_max | Latest delivery time (minutes after order) | 45 |
| delivery_to_eating_min | Earliest eating record time (minutes after delivery) | 0 |
| delivery_to_eating_max | Latest eating record time (minutes after delivery) | 30 |

**Adjustment Suggestions**:
- If hospital meal delivery is slow, increase `order_to_delivery_max`
- If nursing records are delayed, increase `delivery_to_eating_max`

#### diet_type_mapping - Diet Type Mapping

Map diet type codes in the system to Chinese display names:

```yaml
diabetic: "糖尿病饮食"
low_salt: "低盐饮食"
```

#### dept_mapping - Department Name Mapping

Map department codes in the system to standard names:

```yaml
endocrine: "内分泌科"
cardiology: "心内科"
```

#### anomaly_thresholds - Anomaly Thresholds

| Parameter | Description | Default |
|-----------|-------------|---------|
| execution_rate_warning | Execution rate warning threshold (%) | 70 |
| execution_rate_error | Execution rate error threshold (%) | 50 |
| missed_delivery_warning | Missed delivery rate warning threshold (%) | 10 |
| type_error_warning | Diet type error rate warning threshold (%) | 15 |

## API Documentation

After starting the API server, access via HTTP requests:

```bash
# Start server
diet-tracker serve --port 8080
```

### Endpoints

#### Health Check

```
GET /health
```

**Response**:
```json
{
  "status": "ok",
  "timestamp": "2024-01-15T10:30:00"
}
```

#### Analyze Data

```
POST /analyze
Content-Type: application/json

{
  "input_dir": "data/",
  "dept_filter": "内分泌科",
  "month_filter": "2024-01"
}
```

**Response**:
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

#### Get Department Report

```
GET /report/{dept_name}
```

**Response**:
```json
{
  "dept": "内分泌科",
  "execution_rate": 82.3,
  "report_path": "output/reports/endocrinology_20240115.html"
}
```

### Python API Client Example

```python
import requests

# Health check
resp = requests.get("http://localhost:8080/health")
print(resp.json())

# Analyze data
resp = requests.post("http://localhost:8080/analyze", json={
    "input_dir": "data/",
    "dept_filter": "内分泌科"
})
result = resp.json()
print(f"Execution Rate: {result['summary']['overall_execution_rate']}%")
```

## Output Description

### JSON Result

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

### HTML Report Preview

Open the generated HTML file to see:

1. **KPI Cards Row**
   - Total Orders: `1,000`
   - Overall Execution Rate: `78.5%` (green=normal / red=warning)
   - Missed Delivery Rate: `5.6%`
   - Type Error Rate: `10.2%`

2. **Department Comparison Bar Chart**
   - X-axis: Department name
   - Y-axis: Execution rate (%)
   - Colors: ≥70% green, 50-70% yellow, <50% red

3. **Monthly Trend Line Chart**
   - X-axis: Month
   - Y-axis: Execution rate (%)

4. **Anomaly Records Table**
   - Columns: Patient ID, Department, Date, Anomaly Type, Severity
   - Supports sorting and filtering

### CSV Export Format

**Anomaly Record Details** (`anomalies_*.csv`):

| patient_id | dept | date | anomaly_type | severity | ordered_diet | delivered_diet | eating_recorded |
|------------|------|------|--------------|----------|-------------|---------------|----------------|

**Department Summary** (`dept_summary_*.csv`):

| dept | total | execution_rate | anomaly_count | type_error | missed_delivery | eating_omission |
|------|-------|-----------------|---------------|------------|----------------|-----------------|

## FAQ

### Q: "Module not found" error on runtime

Ensure all dependencies are installed:
```bash
pip install -r requirements.txt
npm install
```

### Q: HTML report charts not displaying

Check browser console for errors, ensure network is working (Chart.js loads via CDN).

### Q: API server fails to start

Check if port is already in use:
```bash
diet-tracker serve --port 3000  # Use different port
```

### Q: How to handle custom diet types?

Add mapping in `diet_type_mapping` section of `config.yaml`.

### Q: How to adjust time windows?

Modify `time_windows` section of `config.yaml`, adjust minutes based on actual hospital workflow.

## License

MIT License
