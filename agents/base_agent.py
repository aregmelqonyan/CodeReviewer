"""
Base class for all code-review agents.
Handles OpenAI API calls, forced structured output via function tool_use,
and logging of raw API responses.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from openai import OpenAI

PROMPTS_DIR = Path(__file__).parent.parent / "prompts"
_MODEL = os.getenv("MODEL", "gpt-4o-mini")


def _to_openai_tool(tool: Dict) -> Dict:
    """Convert Anthropic-style tool dict to OpenAI function tool format."""
    if "function" in tool:
        return tool  # already in OpenAI format
    return {
        "type": "function",
        "function": {
            "name": tool["name"],
            "description": tool.get("description", ""),
            "parameters": tool.get("input_schema", {}),
        },
    }


class BaseAgent:
    def __init__(self, name: str, prompt_file: str):
        self.name = name
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key or api_key == "your_api_key_here":
            raise EnvironmentError(
                "OPENAI_API_KEY is not set. Add it to the .env file."
            )
        self.client = OpenAI(api_key=api_key)
        prompt_path = PROMPTS_DIR / prompt_file
        self.system_prompt: str = prompt_path.read_text(encoding="utf-8")

    def _call_forced(
        self,
        user_message: str,
        output_tool: Dict[str, Any],
    ) -> tuple[Dict, List[Dict]]:
        """
        Call the model and force it to call `output_tool`.
        Returns (tool_input_dict, tool_calls_log).
        """
        oai_tool = _to_openai_tool(output_tool)
        tool_name = oai_tool["function"]["name"]

        response = self.client.chat.completions.create(
            model=_MODEL,
            max_tokens=2048,
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": user_message},
            ],
            tools=[oai_tool],
            tool_choice={"type": "function", "function": {"name": tool_name}},
        )

        tool_calls_log: List[Dict] = []
        result_input: Dict = {}

        msg = response.choices[0].message
        if msg.tool_calls:
            for tc in msg.tool_calls:
                parsed = json.loads(tc.function.arguments)
                tool_calls_log.append(
                    {"tool": tc.function.name, "input": parsed, "id": tc.id}
                )
                if tc.function.name == tool_name:
                    result_input = parsed

        return result_input, tool_calls_log

    def _call_with_tool_loop(
        self,
        initial_user_message: str,
        available_tools: List[Dict],
        tool_executors: Dict,
        output_tool: Dict[str, Any],
    ) -> tuple[Dict, List[Dict]]:
        """
        Multi-turn: allow the agent to call utility tools (e.g., read_code_file),
        then force it to call output_tool at the end.
        Returns (tool_input_dict, tool_calls_log).
        """
        oai_utility_tools = [_to_openai_tool(t) for t in available_tools]
        oai_output_tool = _to_openai_tool(output_tool)
        output_tool_name = oai_output_tool["function"]["name"]
        all_oai_tools = oai_utility_tools + [oai_output_tool]

        messages: List[Dict] = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": initial_user_message},
        ]
        all_tool_calls: List[Dict] = []
        max_turns = 6

        for _ in range(max_turns):
            response = self.client.chat.completions.create(
                model=_MODEL,
                max_tokens=2048,
                messages=messages,
                tools=all_oai_tools,
            )
            msg = response.choices[0].message

            if not msg.tool_calls:
                break

            # Build the assistant message dict manually (tool_calls must be serialisable)
            assistant_msg: Dict[str, Any] = {
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in msg.tool_calls
                ],
            }
            messages.append(assistant_msg)

            tool_results: List[Dict] = []
            for tc in msg.tool_calls:
                parsed_args = json.loads(tc.function.arguments)
                log_entry = {"tool": tc.function.name, "input": parsed_args, "id": tc.id}

                if tc.function.name == output_tool_name:
                    all_tool_calls.append({**log_entry, "output": parsed_args})
                    return parsed_args, all_tool_calls

                executor = tool_executors.get(tc.function.name)
                result = executor(parsed_args) if executor else {"error": f"Unknown tool: {tc.function.name}"}
                log_entry["output"] = result
                all_tool_calls.append(log_entry)

                tool_results.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(result),
                    }
                )

            messages.extend(tool_results)

        # Final forced call for structured output
        messages.append(
            {"role": "user", "content": "Now report your findings using the required tool."}
        )
        response = self.client.chat.completions.create(
            model=_MODEL,
            max_tokens=2048,
            messages=messages,
            tools=[oai_output_tool],
            tool_choice={"type": "function", "function": {"name": output_tool_name}},
        )
        result_input: Dict = {}
        msg = response.choices[0].message
        if msg.tool_calls:
            for tc in msg.tool_calls:
                if tc.function.name == output_tool_name:
                    result_input = json.loads(tc.function.arguments)
                    all_tool_calls.append(
                        {"tool": tc.function.name, "input": result_input, "id": tc.id}
                    )
        return result_input, all_tool_calls
