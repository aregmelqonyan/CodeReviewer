"""
Tool definitions and executors available to the pipeline and agents.
The read_code_file tool lets the system load code from disk when the user
provides a file path instead of pasting code directly.
"""

from pathlib import Path
from typing import Dict, Any

MAX_FILE_SIZE = 100_000  # 100 KB

READ_FILE_TOOL: Dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "read_code_file",
        "description": (
            "Read source code from a local file path. "
            "Use this when the user provides a file path instead of pasting code."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Absolute or relative path to the source-code file.",
                }
            },
            "required": ["file_path"],
        },
    },
}


def execute_read_file(file_path: str) -> Dict[str, Any]:
    """Execute the read_code_file tool and return a result dict."""
    try:
        path = Path(file_path).expanduser().resolve()
        if not path.exists():
            return {"success": False, "error": f"File not found: {file_path}", "content": None}
        if not path.is_file():
            return {"success": False, "error": f"Not a file: {file_path}", "content": None}

        size = path.stat().st_size
        if size > MAX_FILE_SIZE:
            return {
                "success": False,
                "error": f"File too large ({size:,} bytes). Maximum allowed: {MAX_FILE_SIZE:,} bytes.",
                "content": None,
            }

        content = path.read_text(encoding="utf-8", errors="replace")
        return {
            "success": True,
            "error": None,
            "content": content,
            "file_name": path.name,
            "size_bytes": size,
        }
    except PermissionError:
        return {"success": False, "error": f"Permission denied: {file_path}", "content": None}
    except Exception as exc:
        return {"success": False, "error": str(exc), "content": None}


TOOL_EXECUTORS = {
    "read_code_file": lambda inp: execute_read_file(inp["file_path"]),
}
