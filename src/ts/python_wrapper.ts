/**
 * Python CLI 封装器
 *
 * 封装调用 Python 核心分析引擎的逻辑，处理进程管理、JSON 解析、超时控制。
 */

import { spawn, ChildProcess } from "child_process";
import * as path from "path";

/**
 * Python 分析器调用选项
 */
export interface PythonAnalyzerOptions {
  /** 超时时间（毫秒），默认 60000ms（60秒） */
  timeout?: number;
  /** 是否显示详细日志 */
  verbose?: boolean;
  /** Python 可执行文件路径（默认自动检测） */
  pythonExe?: string;
}

/**
 * Python 分析器调用结果
 */
export interface PythonAnalyzerResult {
  /** 标准输出（通常为 JSON 字符串） */
  stdout: string;
  /** 标准错误 */
  stderr: string;
  /** 退出码 */
  exitCode: number | null;
}

/**
 * 执行 Python CLI 分析管道
 * @param args Python CLI 参数数组（如 ["analyze", "--input-dir", "data/", "--format", "json"]）
 * @param options 调用选项
 * @returns Promise<PythonAnalyzerResult>
 */
export async function run_python_analyzer(
  args: string[],
  options: PythonAnalyzerOptions = {}
): Promise<PythonAnalyzerResult> {
  const timeout = options.timeout ?? 60000;
  const verbose = options.verbose ?? false;
  const pythonExe = options.pythonExe ?? (process.platform === "win32" ? "python" : "python3");

  // 获取项目根目录
  const projectRoot = getProjectRoot();

  if (verbose) {
    console.error(`[python_wrapper] Python: ${pythonExe}`);
    console.error(`[python_wrapper] CWD: ${projectRoot}`);
    console.error(`[python_wrapper] Args: ${args.join(" ")}`);
  }

  return new Promise((resolve, reject) => {
    let proc: ChildProcess;
    let timeoutHandle: NodeJS.Timeout;

    // 启动 Python 进程
    try {
      // 在 Windows 上，环境变量通过 env 参数传递，但 shell=True 时需要特殊处理
      // 使用 shell: true 并在命令中显式设置 PYTHONPATH
      const env = { ...process.env };
      // PYTHONPATH 需要包含 src 的父目录，这样 "python -m src.py.cli" 才能找到 src 模块
      const pythonPathValue = `${projectRoot}${path.delimiter}${env.PYTHONPATH || ""}`;

      // 构建命令：在 Python 模块调用前设置 PYTHONPATH
      const pythonCmd = `set "PYTHONPATH=${pythonPathValue}" && python -m src.py.cli ${args.join(" ")}`;

      if (verbose) {
        console.error(`[python_wrapper] Command: ${pythonCmd}`);
        console.error(`[python_wrapper] CWD: ${projectRoot}`);
      }

      proc = spawn(pythonCmd, {
        cwd: projectRoot,
        shell: true,
        stdio: ["pipe", "pipe", "pipe"],
        env,
      });
    } catch (err) {
      reject(new Error(`无法启动 Python 进程: ${(err as Error).message}`));
      return;
    }

    let stdout = "";
    let stderr = "";

    proc.stdout?.on("data", (data: Buffer) => {
      stdout += data.toString();
    });

    proc.stderr?.on("data", (data: Buffer) => {
      stderr += data.toString();
      if (verbose) {
        console.error(`[python_stderr] ${data.toString().trim()}`);
      }
    });

    proc.on("close", (code: number | null) => {
      if (timeoutHandle) {
        clearTimeout(timeoutHandle);
      }

      resolve({
        stdout,
        stderr,
        exitCode: code,
      });
    });

    proc.on("error", (err: Error) => {
      if (timeoutHandle) {
        clearTimeout(timeoutHandle);
      }
      reject(new Error(`Python 进程错误: ${err.message}`));
    });

    // 超时控制
    timeoutHandle = setTimeout(() => {
      if (verbose) {
        console.error(`[python_wrapper] 超时: ${timeout}ms`);
      }
      proc.kill("SIGTERM");
      reject(new Error(`Python CLI 执行超时（${timeout / 1000}秒）`));
    }, timeout);
  });
}

/**
 * 运行分析并解析 JSON 输出
 * @param args Python CLI 参数数组
 * @param options 调用选项
 * @returns Promise<Record<string, any>> 解析后的 JSON 对象
 */
export async function run_python_analyzer_json(
  args: string[],
  options: PythonAnalyzerOptions = {}
): Promise<Record<string, any>> {
  const result = await run_python_analyzer(args, options);

  if (result.exitCode !== 0 && result.exitCode !== null) {
    throw new Error(
      `Python CLI 执行失败（退出码 ${result.exitCode}）: ${result.stderr || result.stdout}`
    );
  }

  try {
    return JSON.parse(result.stdout);
  } catch (err) {
    throw new Error(
      `JSON 解析失败: ${(err as Error).message}\n原始输出: ${result.stdout.slice(0, 500)}`
    );
  }
}

/**
 * 获取项目根目录
 */
function getProjectRoot(): string {
  // python_wrapper.js is in dist/ (not dist/ts/)
  // so ../.. from dist/ goes to round root, we need only .. to get to project root
  return path.resolve(__dirname, "..");
}

/**
 * 检查 Python 环境是否可用
 */
export async function check_python_environment(): Promise<{
  available: boolean;
  version?: string;
  error?: string;
}> {
  try {
    const result = await run_python_analyzer(["--version"], { timeout: 10000 });
    // Python --version 输出到 stderr
    const version = result.stderr.trim() || result.stdout.trim();
    return { available: true, version };
  } catch (err) {
    return {
      available: false,
      error: (err as Error).message,
    };
  }
}
