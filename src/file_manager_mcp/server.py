#!/usr/bin/env python3
"""
File Manager MCP Server - 完全同步版本
"""

import json
import os
import sys
from typing import Any, Dict, List, Optional


class SimpleMCPServer:
    def __init__(self, name: str):
        self.name = name
        self.tools = []
        self.resources = []

    def add_tool(self, name: str, description: str, schema: dict, handler):
        self.tools.append({
            "name": name,
            "description": description,
            "inputSchema": schema,
            "handler": handler
        })

    def add_resource(self, uri: str, name: str, description: str, handler):
        self.resources.append({
            "uri": uri,
            "name": name,
            "description": description,
            "handler": handler
        })

    def handle_request(self, request: dict) -> dict:
        """处理请求 - 完全同步"""
        method = request.get("method")
        params = request.get("params", {})

        if method == "initialize":
            return {
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {},
                    "resources": {}
                },
                "serverInfo": {
                    "name": self.name,
                    "version": "1.0.0"
                }
            }

        elif method == "tools/list":
            return {
                "tools": [
                    {
                        "name": tool["name"],
                        "description": tool["description"],
                        "inputSchema": tool["inputSchema"]
                    }
                    for tool in self.tools
                ]
            }

        elif method == "tools/call":
            tool_name = params.get("name")
            arguments = params.get("arguments", {})

            for tool in self.tools:
                if tool["name"] == tool_name:
                    result = tool["handler"](arguments)  # 同步调用
                    return {"content": result}

            raise ValueError(f"Unknown tool: {tool_name}")

        elif method == "resources/list":
            return {
                "resources": [
                    {
                        "uri": res["uri"],
                        "name": res["name"],
                        "description": res["description"]
                    }
                    for res in self.resources
                ]
            }

        elif method == "resources/read":
            uri = params.get("uri")
            for res in self.resources:
                if res["uri"] == uri:
                    content = res["handler"](uri)  # 同步调用
                    return {"contents": [{"type": "text", "text": content}]}

            raise ValueError(f"Unknown resource: {uri}")

        else:
            raise ValueError(f"Unknown method: {method}")

    def run(self):
        """运行服务器 - 完全同步"""
        print(f"Starting {self.name} server...", file=sys.stderr)

        try:
            while True:
                # 从 stdin 读取一行
                line = sys.stdin.readline()

                if not line:
                    break

                line = line.strip()
                if not line:
                    continue

                try:
                    request = json.loads(line)

                    try:
                        response = self.handle_request(request)  # 同步调用
                        result = {
                            "jsonrpc": "2.0",
                            "id": request.get("id"),
                            "result": response
                        }
                    except Exception as e:
                        result = {
                            "jsonrpc": "2.0",
                            "id": request.get("id"),
                            "error": {
                                "code": -1,
                                "message": str(e)
                            }
                        }

                    # 输出响应
                    print(json.dumps(result), flush=True)

                except json.JSONDecodeError as e:
                    print(f"JSON decode error: {e}", file=sys.stderr)
                except Exception as e:
                    print(f"Error processing request: {e}", file=sys.stderr)

        except KeyboardInterrupt:
            print("Server stopped by user", file=sys.stderr)
        except Exception as e:
            print(f"Server error: {e}", file=sys.stderr)


# 创建服务器实例
server = SimpleMCPServer("file-manager-mcp")


# 文件操作处理函数 - 全部改为同步
def handle_read_file(args: dict) -> List[dict]:
    """读取文件 - 同步函数"""
    file_path = args.get("file_path")
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return [{"type": "text", "text": f"文件内容:\n\n{content}"}]
    except FileNotFoundError:
        return [{"type": "text", "text": f"❌ 文件不存在: {file_path}"}]
    except Exception as e:
        return [{"type": "text", "text": f"❌ 读取文件时出错: {str(e)}"}]


def handle_write_file(args: dict) -> List[dict]:
    """写入文件 - 同步函数"""
    file_path = args.get("file_path")
    content = args.get("content")
    try:
        # 确保目录存在
        dir_path = os.path.dirname(file_path)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return [{"type": "text", "text": f"✅ 文件写入成功: {file_path}"}]
    except Exception as e:
        return [{"type": "text", "text": f"❌ 写入文件时出错: {str(e)}"}]


def handle_list_directory(args: dict) -> List[dict]:
    """列出目录 - 同步函数"""
    directory_path = args.get("directory_path", ".")
    try:
        items = []
        for item in os.listdir(directory_path):
            item_path = os.path.join(directory_path, item)
            if os.path.isfile(item_path):
                size = os.path.getsize(item_path)
                items.append(f"📄 {item} ({size} bytes)")
            elif os.path.isdir(item_path):
                items.append(f"📁 {item}/")

        result = f"目录内容 ({directory_path}):\n\n" + "\n".join(items)
        return [{"type": "text", "text": result}]
    except Exception as e:
        return [{"type": "text", "text": f"❌ 列出目录时出错: {str(e)}"}]


def handle_create_directory(args: dict) -> List[dict]:
    """创建目录 - 同步函数"""
    directory_path = args.get("directory_path")
    try:
        os.makedirs(directory_path, exist_ok=True)
        return [{"type": "text", "text": f"✅ 目录创建成功: {directory_path}"}]
    except Exception as e:
        return [{"type": "text", "text": f"❌ 创建目录时出错: {str(e)}"}]


def handle_current_directory(uri: str) -> str:
    """获取当前目录信息 - 同步函数"""
    cwd = os.getcwd()
    files = []
    try:
        for item in os.listdir(cwd):
            item_path = os.path.join(cwd, item)
            if os.path.isfile(item_path):
                size = os.path.getsize(item_path)
                files.append(f"📄 {item} ({size} bytes)")
            elif os.path.isdir(item_path):
                files.append(f"📁 {item}/")
    except PermissionError:
        return "❌ 权限不足，无法读取目录"

    return f"当前目录: {cwd}\n\n" + "\n".join(files)


# 注册工具和资源
server.add_tool(
    "read_file",
    "读取文件内容",
    {
        "type": "object",
        "properties": {
            "file_path": {"type": "string", "description": "要读取的文件路径"}
        },
        "required": ["file_path"]
    },
    handle_read_file
)

server.add_tool(
    "write_file",
    "写入文件内容",
    {
        "type": "object",
        "properties": {
            "file_path": {"type": "string", "description": "要写入的文件路径"},
            "content": {"type": "string", "description": "要写入的内容"}
        },
        "required": ["file_path", "content"]
    },
    handle_write_file
)

server.add_tool(
    "list_directory",
    "列出目录内容",
    {
        "type": "object",
        "properties": {
            "directory_path": {
                "type": "string",
                "description": "要列出的目录路径，默认为当前目录",
                "default": "."
            }
        }
    },
    handle_list_directory
)

server.add_tool(
    "create_directory",
    "创建目录",
    {
        "type": "object",
        "properties": {
            "directory_path": {"type": "string", "description": "要创建的目录路径"}
        },
        "required": ["directory_path"]
    },
    handle_create_directory
)

server.add_resource(
    "file://current-directory",
    "Current Directory",
    "当前工作目录的内容",
    handle_current_directory
)


def main():
    """主函数 - 完全同步"""
    server.run()


# 直接设置入口点
if __name__ == "__main__":
    main()
