"""饮食医嘱闭环追踪系统 - Flask HTTP API服务器

提供轻量 HTTP API 接口：
- POST /analyze - 提交分析任务，返回 JSON 结果
- GET /report/{dept} - 获取科室 HTML 报告路径
- GET /health - 健康检查
"""

import logging
import os
import sys
from pathlib import Path
from typing import Optional

from flask import Flask, jsonify, request, send_file

# 添加 src/py 到路径以便导入 analyzer
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.py.analyzer import analyze_pipeline
from src.py.config_loader import load_config, resolve_config_path

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# 创建 Flask 应用
app = Flask(__name__)

# 默认配置
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8080
DEFAULT_INPUT_DIR = "./data"
DEFAULT_OUTPUT_DIR = "./output"


@app.route("/health", methods=["GET"])
def health_check():
    """健康检查端点

    Returns:
        JSON: {"status": "ok", "service": "diet-order-tracker-api"}
    """
    return jsonify({
        "status": "ok",
        "service": "diet-order-tracker-api",
        "version": "1.0.0",
    })


@app.route("/analyze", methods=["POST"])
def analyze():
    """分析端点

    接收 JSON 请求体：
    {
        "input_dir": "./data",        # 数据目录（可选，默认 ./data）
        "dept_filter": ["内分泌科"],  # 科室过滤（可选）
        "month_filter": ["2026-01"],  # 月份过滤（可选）
        "config_path": "./config.yaml" # 配置文件路径（可选）
    }

    Returns:
        JSON: 分析结果（AnalysisOutput 格式）
    """
    try:
        data = request.get_json() or {}

        input_dir = data.get("input_dir", DEFAULT_INPUT_DIR)
        dept_filter = data.get("dept_filter")
        month_filter = data.get("month_filter")
        config_path = data.get("config_path")

        # 验证输入目录
        input_path = Path(input_dir)
        if not input_path.exists():
            return jsonify({
                "error": f"输入目录不存在: {input_dir}"
            }), 400

        # 加载配置
        config = None
        if config_path:
            config = load_config(config_path)
        else:
            default_config_path = resolve_config_path()
            if default_config_path:
                config = load_config(default_config_path)

        logger.info(f"收到分析请求: input_dir={input_dir}, dept_filter={dept_filter}, month_filter={month_filter}")

        # 执行分析管道
        output = analyze_pipeline(
            input_dir=input_dir,
            dept_filter=dept_filter,
            month_filter=month_filter,
            config=config,
        )

        # 返回 JSON 结果
        return jsonify(output.model_dump(mode="json"))

    except FileNotFoundError as e:
        logger.error(f"文件未找到: {e}")
        return jsonify({"error": f"文件未找到: {e}"}), 400
    except ValueError as e:
        logger.error(f"数据格式错误: {e}")
        return jsonify({"error": f"数据格式错误: {e}"}), 400
    except Exception as e:
        logger.exception(f"分析失败: {e}")
        return jsonify({"error": f"分析失败: {str(e)}"}), 500


@app.route("/report/<dept>", methods=["GET"])
def get_dept_report(dept: str):
    """获取科室 HTML 报告路径端点

    Args:
        dept: 科室名称（URL 参数）

    Query Parameters:
        input_dir: 数据目录（可选，默认 ./data）

    Returns:
        JSON: {"report_path": "...", "html_url": "..."}
    """
    try:
        input_dir = request.args.get("input_dir", DEFAULT_INPUT_DIR)

        # 验证输入目录
        input_path = Path(input_dir)
        if not input_path.exists():
            return jsonify({
                "error": f"输入目录不存在: {input_dir}"
            }), 400

        # 生成报告文件路径
        # 注意：这里返回的是报告路径，实际生成需要调用 /analyze 后再生成 HTML
        # 此端点用于查询报告位置
        output_dir = Path(DEFAULT_OUTPUT_DIR)
        report_file = output_dir / f"report_{dept}.html"

        if report_file.exists():
            return jsonify({
                "report_path": str(report_file.absolute()),
                "html_url": f"/output/report_{dept}.html",
                "exists": True,
            })
        else:
            return jsonify({
                "report_path": str(report_file.absolute()),
                "html_url": f"/output/report_{dept}.html",
                "exists": False,
                "message": "报告尚未生成，请先调用 /analyze 端点"
            })

    except Exception as e:
        logger.exception(f"获取科室报告失败: {e}")
        return jsonify({"error": f"获取科室报告失败: {str(e)}"}), 500


@app.route("/reports", methods=["GET"])
def list_reports():
    """列出所有已生成的报告

    Query Parameters:
        output_dir: 输出目录（可选，默认 ./output）

    Returns:
        JSON: {"reports": [{"dept": "...", "path": "...", "exists": bool}, ...]}
    """
    try:
        output_dir = Path(request.args.get("output_dir", DEFAULT_OUTPUT_DIR))

        if not output_dir.exists():
            return jsonify({"reports": []})

        reports = []
        for f in output_dir.glob("report_*.html"):
            dept = f.stem.replace("report_", "")
            reports.append({
                "dept": dept,
                "path": str(f.absolute()),
                "html_url": f"/output/{f.name}",
                "exists": True,
            })

        return jsonify({"reports": reports})

    except Exception as e:
        logger.exception(f"列出报告失败: {e}")
        return jsonify({"error": f"列出报告失败: {str(e)}"}), 500


@app.route("/output/<path:filename>", methods=["GET"])
def serve_output_file(filename: str):
    """提供输出文件的访问

    Args:
        filename: 文件名（包含路径）

    Returns:
        文件内容
    """
    output_dir = Path(DEFAULT_OUTPUT_DIR)
    file_path = output_dir / filename

    if not file_path.exists():
        return jsonify({"error": f"文件不存在: {filename}"}), 404

    return send_file(file_path)


def run_server(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, debug: bool = False):
    """运行 Flask 服务器

    Args:
        host: 主机地址
        port: 端口号
        debug: 调试模式
    """
    logger.info(f"启动饮食医嘱追踪 API 服务器: http://{host}:{port}")
    logger.info(f"可用端点:")
    logger.info(f"  GET  /health              - 健康检查")
    logger.info(f"  POST /analyze             - 执行分析")
    logger.info(f"  GET  /report/<dept>       - 获取科室报告路径")
    logger.info(f"  GET  /reports             - 列出所有报告")
    logger.info(f"  GET  /output/<filename>   - 访问输出文件")

    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="饮食医嘱闭环追踪系统 - API 服务器")
    parser.add_argument("--host", type=str, default=DEFAULT_HOST, help="主机地址")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="端口号")
    parser.add_argument("--debug", action="store_true", help="启用调试模式")

    args = parser.parse_args()
    run_server(host=args.host, port=args.port, debug=args.debug)