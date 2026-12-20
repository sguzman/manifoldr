#!/usr/bin/env python3
"""Isolated local MCP handshake. Does not call market APIs or use credentials."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request


def main(binary):
    with tempfile.TemporaryDirectory() as tmp:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        env = {"HOME": tmp, "XDG_CONFIG_HOME": tmp, "XDG_CACHE_HOME": tmp,
               "XDG_DATA_HOME": tmp, "RUST_LOG": "warn"}
        headers = {"Content-Type": "application/json",
                   "Accept": "application/json, text/event-stream"}

        def rpc(method, params, ident=None):
            body = {"jsonrpc": "2.0", "method": method, "params": params}
            if ident is not None:
                body["id"] = ident
            req = urllib.request.Request(base + "/mcp", json.dumps(body).encode(),
                                         headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=5) as response:
                session = response.headers.get("Mcp-Session-Id")
                if session:
                    headers["Mcp-Session-Id"] = session
                if ident is None:
                    return None
                reply = json.load(response)
            if "error" in reply or "result" not in reply:
                raise RuntimeError(f"MCP {method} failed")
            return reply["result"]

        with open(Path(tmp) / "server.log", "w+") as log:
            proc = subprocess.Popen(
                [binary, "mcp", "serve", "--bind", f"127.0.0.1:{port}"],
                cwd=tmp, env=env, stdout=log, stderr=log)
            try:
                for _ in range(100):
                    if proc.poll() is not None:
                        raise RuntimeError("MCP server exited during startup")
                    try:
                        with urllib.request.urlopen(base + "/healthz", timeout=1) as r:
                            if r.read().strip() == b"ok":
                                break
                    except OSError:
                        time.sleep(0.1)
                else:
                    raise RuntimeError("MCP health check timed out")
                init = rpc("initialize", {
                    "protocolVersion": "2025-03-26", "capabilities": {},
                    "clientInfo": {"name": "nix-smoke", "version": "1"}}, 1)
                headers["Mcp-Protocol-Version"] = init["protocolVersion"]
                rpc("notifications/initialized", {})
                tools = rpc("tools/list", {}, 2)
                names = {tool["name"] for tool in tools["tools"]}
                if not {"search_markets", "get_probabilities"} <= names:
                    raise RuntimeError("expected read-only MCP tools missing")
                print("manifoldr_mcp_smoke=passed")
            except BaseException:
                log.flush()
                log.seek(0)
                print(log.read()[-2000:], file=sys.stderr)
                raise
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


if __name__ == "__main__":
    main(sys.argv[1])
