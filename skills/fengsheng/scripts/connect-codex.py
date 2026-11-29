#!/usr/bin/env python3
"""Verify the installed Fengsheng MCP, optionally registering it with Codex."""
import argparse
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time


SIGNATURE = 'identifier "me.peifeng.fengsheng" and anchor apple generic and certificate leaf[subject.OU] = "334A7T8KJ4"'
RELEASE = "https://github.com/PeiFeng877/Fengsheng-releases/releases/latest"
MCP_REQUESTS = (
    {"jsonrpc": "2.0", "method": "initialize", "id": 1,
     "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                "clientInfo": {"name": "fengsheng-skill-check", "version": "1.0"}}},
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "method": "tools/call", "id": 2,
     "params": {"name": "diagnose", "arguments": {}}},
)


class SetupError(Exception):
    pass


def locate_app(requested):
    candidates = [requested] if requested else [
        Path("/Applications/风声.app"), Path.home() / "Applications/风声.app"
    ]
    for app in candidates:
        app = app.expanduser().resolve()
        executable = app / "Contents/MacOS/Fengsheng"
        if executable.is_file():
            return app, executable
    raise SetupError("未找到已安装的风声。安装来源 " + RELEASE)


def verify_signature(app):
    result = subprocess.run(
        ["/usr/bin/codesign", "--verify", "--strict", "--deep", "-R=" + SIGNATURE, str(app)],
        capture_output=True, timeout=12,
    )
    if result.returncode:
        raise SetupError("这份风声未通过发行者签名验证，请使用正式安装包 " + RELEASE)


def diagnose(executable):
    request = "".join(json.dumps(row) + "\n" for row in MCP_REQUESTS)
    try:
        process = subprocess.run([str(executable), "--mcp"], input=request, text=True,
                                 capture_output=True, timeout=12, check=True)
        replies = [json.loads(line) for line in process.stdout.splitlines() if line.strip()]
        handshake = next(row for row in replies if row.get("id") == 1)["result"]
        result = next(row for row in replies if row.get("id") == 2)["result"]
        if handshake["serverInfo"]["name"] != "fengsheng":
            raise ValueError("Unexpected server")
        data = result.get("structuredContent", {})
        if result.get("isError") or not all(isinstance(data.get(key), str) for key in ("version", "source", "model")):
            raise ValueError("No live diagnosis")
        return {key: data[key] for key in ("version", "source", "model")}
    except (subprocess.SubprocessError, KeyError, ValueError, StopIteration, TypeError) as error:
        raise SetupError("风声还未返回诊断。在设置 → 识别 → AI 接入开启开关，并保持风声运行。") from error


def codex_registration(codex):
    try:
        result = subprocess.run([codex, "mcp", "list", "--json"], capture_output=True,
                                text=True, timeout=12, check=True)
        entries = json.loads(result.stdout)
        return next((entry for entry in entries if entry["name"] == "fengsheng"), None)
    except (subprocess.SubprocessError, ValueError, KeyError, TypeError) as error:
        raise SetupError("无法读取 Codex 的 MCP 配置。请检查 codex mcp list 是否能正常运行。") from error


def check_registration(entry, executable):
    transport = entry.get("transport") or {}
    command = transport.get("command")
    if (entry.get("enabled") is not True or transport.get("type") != "stdio"
            or not isinstance(command, str)
            or Path(command).expanduser().resolve() != executable
            or transport.get("args") != ["--mcp"]):
        raise SetupError("Codex 已有另一份 fengsheng 配置或连接已停用。请核对现有配置后再修改。")


def register_with_codex(codex, executable):
    entry = codex_registration(codex)
    if entry is None:
        result = subprocess.run(
            [codex, "mcp", "add", "fengsheng", "--", str(executable), "--mcp"],
            capture_output=True, timeout=12,
        )
        if result.returncode:
            raise SetupError("Codex 未能登记 fengsheng MCP。请检查客户端配置权限。")
        entry = codex_registration(codex)
        if entry is None:
            raise SetupError("Codex 未读回刚登记的 fengsheng MCP。")
        check_registration(entry, executable)
        return "registered"
    check_registration(entry, executable)
    return "already_registered"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--connect", action="store_true", help="Open Fengsheng and register it with Codex if absent.")
    parser.add_argument("--app", type=Path, help="Path to an official Fengsheng .app.")
    args = parser.parse_args()
    try:
        if platform.system() != "Darwin":
            raise SetupError("请在安装风声的 Mac 上运行此检查。")
        app, executable = locate_app(args.app)
        verify_signature(app)
        registration = None
        if args.connect:
            codex = shutil.which("codex")
            if not codex:
                raise SetupError("找不到 Codex CLI。可用支持 stdio MCP 的客户端登记后再运行只读检查。")
            subprocess.run(["/usr/bin/open", "-gj", str(app)], check=True, capture_output=True, timeout=10)
            for attempt in range(3):
                try:
                    health = diagnose(executable)
                    break
                except SetupError:
                    if attempt == 2:
                        raise
                    time.sleep(0.75)
            registration = register_with_codex(codex, executable)
        else:
            health = diagnose(executable)
        response = {"connected": True, **health}
        if registration:
            response["codex_mcp"] = registration
        print(json.dumps(response, ensure_ascii=False))
        return 0
    except (SetupError, OSError, subprocess.SubprocessError) as error:
        print(str(error) if isinstance(error, SetupError) else "风声连接检查未完成，请重试。", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
