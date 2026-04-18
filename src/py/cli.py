"""饮食医嘱闭环追踪系统 - Python CLI入口

使用 argparse 实现命令行接口。
"""

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Optional

from .analyzer import analyze_pipeline, output_to_file
from .text_reporter import generate_text_report
from .config_loader import load_config, resolve_config_path
from . import __version__

def setup_logging(verbose: bool = False) -> None:
    """配置日志系统，同时输出到控制台和文件

    Args:
        verbose: 是否显示 DEBUG 级别日志
    """
    # 创建 logs 目录（如果不存在）
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)

    # 日志文件路径
    log_file = log_dir / "analyzer.log"

    # 获取根日志记录器
    root_logger = logging.getLogger()

    # 设置日志级别
    level = logging.DEBUG if verbose else logging.INFO
    root_logger.setLevel(level)

    # 清除现有处理器
    root_logger.handlers.clear()

    # 控制台处理器（使用 stderr 避免污染 JSON stdout 输出）
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(level)
    console_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)

    # 文件处理器
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)  # 文件记录 DEBUG 及以上
    file_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(file_formatter)
    root_logger.addHandler(file_handler)

    root_logger.info(f"日志系统已初始化，日志文件: {log_file.absolute()}")


# 配置日志（默认）
setup_logging()
logger = logging.getLogger(__name__)


def create_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        prog="diet-tracker",
        description="饮食医嘱闭环追踪与执行率量化系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s analyze --input-dir ./data
  %(prog)s analyze --input-dir ./data --output result.json --format json
  %(prog)s analyze --input-dir ./data --dept-filter 内分泌科 --dept-filter 心内科
  %(prog)s analyze --input-dir ./data --month-filter 2026-01 --month-filter 2026-02
  %(prog)s --version
        """,
    )

    # 版本信息
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    # 子命令
    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # analyze 子命令
    analyze_parser = subparsers.add_parser(
        "analyze",
        help="执行饮食医嘱闭环分析",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    analyze_parser.add_argument(
        "--input-dir",
        type=str,
        required=True,
        help="数据目录路径（包含 orders.json, deliveries.json, eating_records.json）",
    )

    analyze_parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="输出文件路径（默认为标准输出）",
    )

    analyze_parser.add_argument(
        "--format",
        type=str,
        choices=["json", "text"],
        default="json",
        help="输出格式：json 或 text（默认: json）",
    )

    analyze_parser.add_argument(
        "--dept-filter",
        type=str,
        action="append",
        default=None,
        help="科室过滤（可指定多个）",
    )

    analyze_parser.add_argument(
        "--month-filter",
        type=str,
        action="append",
        default=None,
        help="月份过滤，格式 YYYY-MM（可指定多个）",
    )

    # 详细输出选项
    analyze_parser.add_argument(
        "--verbose",
        action="store_true",
        help="显示详细日志",
    )

    # 配置文件选项
    analyze_parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="配置文件路径（YAML格式）",
    )

    return parser


def main() -> int:
    """主入口函数"""
    parser = create_parser()
    args = parser.parse_args()

    # 如果没有子命令，显示帮助
    if not args.command:
        parser.print_help()
        return 0

    # 处理 analyze 子命令
    if args.command == "analyze":
        try:
            # 设置日志级别
            if args.verbose:
                setup_logging(verbose=True)

            # 加载配置文件
            config = None
            if args.config:
                config = load_config(args.config)
                logger.info(f"已加载配置文件: {args.config}")
            else:
                config_path = resolve_config_path()
                if config_path:
                    config = load_config(config_path)
                    logger.info(f"已加载配置文件: {config_path}")

            logger.info(f"开始分析: 输入目录={args.input_dir}")

            # 检查输入目录是否存在
            input_path = Path(args.input_dir)
            if not input_path.exists():
                logger.error(f"输入目录不存在: {args.input_dir}")
                return 1

            if not input_path.is_dir():
                logger.error(f"输入路径不是目录: {args.input_dir}")
                return 1

            # 执行分析管道
            output = analyze_pipeline(
                input_dir=args.input_dir,
                output_path=args.output,
                output_format=args.format,
                dept_filter=args.dept_filter,
                month_filter=args.month_filter,
                config=config,
            )

            # 如果没有指定输出文件，输出到标准输出
            if not args.output:
                if args.format == "json":
                    print(json.dumps(output.model_dump(mode="json"), ensure_ascii=False, indent=2))
                else:
                    # 文本格式：输出带 ANSI 颜色的报告到 stdout
                    print(generate_text_report(output))

            logger.info("分析完成")
            return 0

        except FileNotFoundError as e:
            logger.error(f"文件未找到: {e}")
            return 1
        except ValueError as e:
            logger.error(f"数据格式错误: {e}")
            return 1
        except Exception as e:
            logger.exception(f"分析失败: {e}")
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())