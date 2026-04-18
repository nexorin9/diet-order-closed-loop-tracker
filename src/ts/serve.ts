/**
 * Flask API 服务器启动器
 *
 * 封装 Flask 服务器的启动逻辑、进程管理、健康检查等待。
 */

import { spawn, ChildProcess } from "child_process";
import * as path from "path";
import * as net from "net";

/**
 * 服务器启动选项
 */
export interface ServeOptions {
  /** 主机地址，默认 "localhost" */
  host?: string;
  /** 端口号，默认 8080 */
  port?: number;
  /** 健康检查超时时间（毫秒），默认 30000ms */
  healthCheckTimeout?: number;
  /** 健康检查间隔（毫秒），默认 1000ms */
  healthCheckInterval?: number;
  /** 是否显示详细日志 */
  verbose?: boolean;
}

/**
 * 服务器启动结果
 */
export interface ServeResult {
  /** 进程对象 */
  process: ChildProcess;
  /** 服务器地址 */
  baseUrl: string;
  /** 端口号 */
  port: number;
}

/**
 * 检查端口是否可用
 */
async function isPortAvailable(host: string, port: number): Promise<boolean> {
  return new Promise((resolve) => {
    const socket = new net.Socket();

    socket.setTimeout(1000);

    socket.on("connect", () => {
      socket.destroy();
      resolve(false); // 端口被占用
    });

    socket.on("timeout", () => {
      socket.destroy();
      resolve(true); // 超时认为可用
    });

    socket.on("error", () => {
      resolve(true); // 连接错误认为可用（端口未占用）
    });

    socket.connect(port, host);
  });
}

/**
 * 等待服务器健康检查通过
 */
async function waitForHealthCheck(baseUrl: string, timeout: number, interval: number, verbose: boolean): Promise<boolean> {
  const startTime = Date.now();

  while (Date.now() - startTime < timeout) {
    try {
      const response = await fetch(`${baseUrl}/health`);
      if (response.ok) {
        const data = await response.json();
        if (verbose) {
          console.error(`[serve] 健康检查通过: ${JSON.stringify(data)}`);
        }
        return true;
      }
    } catch {
      // 还没准备好，继续等待
    }

    await new Promise((resolve) => setTimeout(resolve, interval));
  }

  return false;
}

/**
 * 获取项目根目录
 */
function getProjectRoot(): string {
  // serve.js is in dist/ (not dist/ts/)
  return path.resolve(__dirname, "..");
}

/**
 * 启动 Flask API 服务器
 *
 * @param options 启动选项
 * @returns Promise<ServeResult>
 */
export async function startServer(options: ServeOptions = {}): Promise<ServeResult> {
  const host = options.host ?? "localhost";
  const port = options.port ?? 8080;
  const healthCheckTimeout = options.healthCheckTimeout ?? 30000;
  const healthCheckInterval = options.healthCheckInterval ?? 1000;
  const verbose = options.verbose ?? false;

  const pythonExe = process.platform === "win32" ? "python" : "python3";
  const projectRoot = getProjectRoot();

  if (verbose) {
    console.error(`[serve] 启动选项: host=${host}, port=${port}`);
    console.error(`[serve] Python: ${pythonExe}`);
    console.error(`[serve] CWD: ${projectRoot}`);
  }

  // 检查端口是否可用
  const portAvailable = await isPortAvailable(host, port);
  if (!portAvailable) {
    throw new Error(`端口 ${port} 已被占用，请使用其他端口或先停止现有服务`);
  }

  // 启动 Flask 服务器
  const serverProc = spawn(pythonExe, ["-m", "src.py.server", "--host", host, "--port", String(port)], {
    cwd: projectRoot,
    shell: true,
    stdio: ["pipe", "pipe", "pipe"],
  });

  // 收集服务器输出
  let stderr = "";
  serverProc.stderr?.on("data", (data: Buffer) => {
    const msg = data.toString();
    stderr += msg;
    if (verbose) {
      console.error(`[server stderr] ${msg.trim()}`);
    }
  });

  serverProc.stdout?.on("data", (data: Buffer) => {
    if (verbose) {
      console.error(`[server stdout] ${data.toString().trim()}`);
    }
  });

  // 处理进程错误
  const procError = new Promise<Error>((resolve) => {
    serverProc.on("error", (err) => {
      resolve(err);
    });
  });

  // 处理进程退出
  const procExit = new Promise<number | null>((resolve) => {
    serverProc.on("close", (code) => {
      resolve(code);
    });
  });

  const baseUrl = `http://${host}:${port}`;

  // 等待健康检查通过或超时/进程退出
  const healthy = await Promise.race([
    waitForHealthCheck(baseUrl, healthCheckTimeout, healthCheckInterval, verbose),
    procError.then((err) => {
      throw new Error(`服务器启动失败: ${err.message}\n${stderr}`);
    }),
    procExit.then((code) => {
      if (code !== null && code !== 0) {
        throw new Error(`服务器进程异常退出，退出码: ${code}\n${stderr}`);
      }
      throw new Error("服务器进程意外退出");
    }),
  ]);

  if (!healthy) {
    serverProc.kill("SIGTERM");
    throw new Error(`服务器启动超时（${healthCheckTimeout / 1000}秒），请检查端口 ${port} 是否被占用`);
  }

  console.log(`API 服务器已启动: ${baseUrl}`);
  console.log(`  - GET  ${baseUrl}/health              健康检查`);
  console.log(`  - POST ${baseUrl}/analyze             执行分析`);
  console.log(`  - GET  ${baseUrl}/report/<dept>       获取科室报告路径`);
  console.log(`  - GET  ${baseUrl}/reports             列出所有报告`);
  console.log(`  - GET  ${baseUrl}/output/<filename>   访问输出文件`);
  console.log(`\n按 Ctrl+C 停止服务器`);

  return {
    process: serverProc,
    baseUrl,
    port,
  };
}

/**
 * 停止服务器
 */
export function stopServer(proc: ChildProcess): void {
  if (proc && proc.pid) {
    console.log("正在停止服务器...");
    proc.kill("SIGTERM");
    // 给服务器一点时间关闭
    setTimeout(() => {
      if (proc.pid) {
        proc.kill("SIGKILL");
      }
    }, 3000);
  }
}
