#!/usr/bin/env node
/**
 * 饮食医嘱闭环追踪系统 - TypeScript CLI 入口
 *
 * 使用 Commander.js 实现命令行接口，调用 Python 核心引擎。
 */

import { Command } from "commander";
import { spawn } from "child_process";
import * as path from "path";
import * as fs from "fs";
import { run_python_analyzer_json } from "./python_wrapper";
import { generateHTMLReport } from "./html_generator";
import { exportAllCSV } from "./export_csv";
import { startServer, stopServer, ServeResult } from "./serve";

const VERSION = "0.1.0";

// 获取项目根目录（相对于 dist/，compiled files are in dist/ not dist/ts/）
function getProjectRoot(): string {
  return path.resolve(__dirname, "..");
}

// 调用 Python CLI
function runPythonCli(args: string[]): Promise<string> {
  return new Promise((resolve, reject) => {
    const projectRoot = getProjectRoot();
    const pythonExe = process.platform === "win32" ? "python" : "python3";

    const proc = spawn(pythonExe, ["-m", "src.py.cli", ...args], {
      cwd: projectRoot,
      shell: true,
      stdio: ["pipe", "pipe", "pipe"],
    });

    let stdout = "";
    let stderr = "";

    proc.stdout?.on("data", (data: Buffer) => {
      stdout += data.toString();
    });

    proc.stderr?.on("data", (data: Buffer) => {
      stderr += data.toString();
    });

    proc.on("close", (code: number | null) => {
      if (code === 0 || code === null) {
        resolve(stdout);
      } else {
        reject(new Error(`Python CLI exited with code ${code}: ${stderr}`));
      }
    });

    proc.on("error", (err: Error) => {
      reject(err);
    });

    // 超时控制：120秒
    setTimeout(() => {
      proc.kill();
      reject(new Error("Python CLI 执行超时（120秒）"));
    }, 120000);
  });
}

// 创建临时 JSON 文件并返回路径
function createTempJsonFile(data: Record<string, unknown>): string {
  const tmpDir = getProjectRoot();
  const tmpFile = path.join(tmpDir, "tmp_analysis.json");
  fs.writeFileSync(tmpFile, JSON.stringify(data, null, 2), "utf-8");
  return tmpFile;
}

// 创建主命令
function createCommand(): Command {
  const program = new Command();

  program
    .name("diet-tracker")
    .description("饮食医嘱闭环追踪与执行率量化系统")
    .version(VERSION)
    .option("-c, --config <path>", "配置文件路径（YAML格式）");

  // analyze 子命令
  program
    .command("analyze")
    .description("执行饮食医嘱闭环分析")
    .requiredOption("--input-dir <path>", "数据目录路径")
    .option("-o, --output <path>", "输出文件路径")
    .option("-f, --format <format>", "输出格式: json 或 text", "json")
    .option("--dept-filter <dept>", "科室过滤（可指定多个）", (value, prev: string[]) => [...prev, value], [])
    .option("--month-filter <month>", "月份过滤（YYYY-MM格式，可指定多个）", (value, prev: string[]) => [...prev, value], [])
    .option("-v, --verbose", "显示详细日志")
    .option("--json-output", "输出原始 JSON（机器可读格式）")
    .action(async (options) => {
      try {
        // 获取全局 config 选项
        const globalOpts = program.opts();
        const configPath = globalOpts.config;

        const args: string[] = ["analyze", "--input-dir", options.inputDir];

        if (configPath) {
          args.push("--config", configPath);
        }

        if (options.output) {
          args.push("--output", options.output);
        }

        if (options.format) {
          args.push("--format", options.format);
        }

        if (options.deptFilter && options.deptFilter.length > 0) {
          for (const dept of options.deptFilter) {
            args.push("--dept-filter", dept);
          }
        }

        if (options.monthFilter && options.monthFilter.length > 0) {
          for (const month of options.monthFilter) {
            args.push("--month-filter", month);
          }
        }

        if (options.verbose) {
          args.push("--verbose");
        }

        const output = await runPythonCli(args);

        if (options.jsonOutput) {
          console.log(output);
        } else {
          // 格式化输出给人类查看
          try {
            const json = JSON.parse(output);
            console.log(JSON.stringify(json, null, 2));
          } catch {
            console.log(output);
          }
        }
      } catch (error) {
        console.error("分析失败:", (error as Error).message);
        process.exit(1);
      }
    });

  // report 子命令（生成 HTML 报告）
  program
    .command("report")
    .description("生成 HTML 可视化报告")
    .requiredOption("--input-dir <path>", "数据目录路径")
    .option("-o, --output <path>", "输出 HTML 文件路径", "output/report.html")
    .option("--dept-filter <dept>", "科室过滤（可指定多个）", (value, prev: string[]) => [...prev, value], [])
    .option("--month-filter <month>", "月份过滤（YYYY-MM格式，可指定多个）", (value, prev: string[]) => [...prev, value], [])
    .action(async (options) => {
      try {
        console.log("正在执行分析...");

        // 获取全局 config 选项
        const globalOpts = program.opts();
        const configPath = globalOpts.config;

        // 构建分析参数
        const analyzeArgs: string[] = [
          "analyze",
          "--input-dir", options.inputDir,
          "--format", "json",
        ];

        if (configPath) {
          analyzeArgs.push("--config", configPath);
        }

        if (options.deptFilter && options.deptFilter.length > 0) {
          for (const dept of options.deptFilter) {
            analyzeArgs.push("--dept-filter", dept);
          }
        }

        if (options.monthFilter && options.monthFilter.length > 0) {
          for (const month of options.monthFilter) {
            analyzeArgs.push("--month-filter", month);
          }
        }

        // 调用 Python 分析管道，获取 JSON 结果
        const analysisResult = await run_python_analyzer_json(analyzeArgs, { timeout: 120000 });

        console.log(`分析完成。整体执行率: ${(analysisResult.overall_execution_rate * 100).toFixed(2)}%`);

        // 确定输出路径
        const outputPath = path.resolve(options.output);
        const outputDir = path.dirname(outputPath);
        if (!fs.existsSync(outputDir)) {
          fs.mkdirSync(outputDir, { recursive: true });
        }

        // 模板路径
        const templatePath = path.join(getProjectRoot(), "templates", "report.html");

        // 生成 HTML 报告
        generateHTMLReport(
          // 由于 run_python_analyzer_json 已返回解析后的 JSON，
          // 我们需要创建一个临时 JSON 文件供 html_generator 读取
          createTempJsonFile(analysisResult),
          templatePath,
          outputPath
        );

        console.log(`HTML 报告已生成: ${outputPath}`);
      } catch (error) {
        console.error("报告生成失败:", (error as Error).message);
        process.exit(1);
      }
    });

  // serve 子命令（启动 API 服务器）
  program
    .command("serve")
    .description("启动 HTTP API 服务器")
    .option("-p, --port <port>", "端口号", "8080")
    .option("--host <host>", "主机地址", "localhost")
    .option("-v, --verbose", "显示详细日志")
    .action(async (options) => {
      let serverResult: ServeResult | null = null;

      // 捕获 Ctrl+C 信号，优雅关闭服务器
      const shutdown = () => {
        if (serverResult) {
          stopServer(serverResult.process);
        }
        process.exit(0);
      };

      process.on("SIGINT", shutdown);
      process.on("SIGTERM", shutdown);

      try {
        const port = parseInt(options.port, 10);
        if (isNaN(port) || port < 1 || port > 65535) {
          throw new Error(`无效的端口号: ${options.port}`);
        }

        serverResult = await startServer({
          host: options.host,
          port,
          verbose: options.verbose,
        });

        // 保持进程运行，直到收到退出信号
        await new Promise(() => {
          // 空 Promise，进程持续运行
        });
      } catch (error) {
        console.error("服务器启动失败:", (error as Error).message);
        process.exit(1);
      }
    });

  // export 子命令（导出 CSV 文件）
  program
    .command("export")
    .description("将分析结果导出为 CSV 文件")
    .requiredOption("--input-dir <path>", "数据目录路径")
    .option("-o, --output-dir <path>", "输出目录路径", "output/csv")
    .option("--dept-filter <dept>", "科室过滤（可指定多个）", (value, prev: string[]) => [...prev, value], [])
    .option("--month-filter <month>", "月份过滤（YYYY-MM格式，可指定多个）", (value, prev: string[]) => [...prev, value], [])
    .action(async (options) => {
      try {
        console.log("正在执行分析并导出 CSV...");

        // 获取全局 config 选项
        const globalOpts = program.opts();
        const configPath = globalOpts.config;

        // 构建分析参数
        const analyzeArgs: string[] = [
          "analyze",
          "--input-dir", options.inputDir,
          "--format", "json",
        ];

        if (configPath) {
          analyzeArgs.push("--config", configPath);
        }

        if (options.deptFilter && options.deptFilter.length > 0) {
          for (const dept of options.deptFilter) {
            analyzeArgs.push("--dept-filter", dept);
          }
        }

        if (options.monthFilter && options.monthFilter.length > 0) {
          for (const month of options.monthFilter) {
            analyzeArgs.push("--month-filter", month);
          }
        }

        // 调用 Python 分析管道，获取 JSON 结果
        const analysisResult = await run_python_analyzer_json(analyzeArgs, { timeout: 120000 });

        console.log(`分析完成。整体执行率: ${(analysisResult.overall_execution_rate * 100).toFixed(2)}%`);

        // 确定输出目录
        const outputDir = path.resolve(options.outputDir);
        if (!fs.existsSync(outputDir)) {
          fs.mkdirSync(outputDir, { recursive: true });
        }

        // 导出所有 CSV 文件
        const exportedFiles = exportAllCSV(analysisResult, outputDir);

        console.log("CSV 文件已导出:");
        console.log(`  - 异常记录明细: ${exportedFiles.anomalies}`);
        console.log(`  - 科室汇总表: ${exportedFiles.deptSummary}`);
        console.log(`  - 月度统计表: ${exportedFiles.monthlyStats}`);
      } catch (error) {
        console.error("CSV 导出失败:", (error as Error).message);
        process.exit(1);
      }
    });

  return program;
}

// 主入口
function main(): void {
  const program = createCommand();
  program.parse(process.argv);
}

// 导出供测试使用
export { createCommand, runPythonCli, getProjectRoot };

// 直接运行
main();
