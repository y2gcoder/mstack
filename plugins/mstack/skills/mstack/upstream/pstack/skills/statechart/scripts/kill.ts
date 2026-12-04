import { spawn } from "node:child_process";
import path from "node:path";

export async function killGroup(pid: number) {
  if (!Number.isSafeInteger(pid) || pid <= 0) return;
  if (process.platform === "win32") {
    const root = process.env.SystemRoot;
    const taskkill = root ? path.join(root, "System32", "taskkill.exe") : "taskkill.exe";
    const stopped = await new Promise<boolean>((resolve) => {
      spawn(taskkill, ["/pid", String(pid), "/t", "/f"], { stdio: "ignore", windowsHide: true })
        .once("error", () => resolve(false))
        .once("exit", (code) => resolve(code === 0));
    });
    if (stopped) return;
  }
  try {
    process.kill(process.platform === "win32" ? pid : -pid, "SIGKILL");
  } catch {}
}
