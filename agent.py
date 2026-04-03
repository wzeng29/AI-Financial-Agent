import json
from typing import cast

from openai import NotFoundError
from openai.types.responses import FunctionToolParam, ResponseInputItemParam

from categorizer import get_openai_client
from config import AGENT_MODEL
from reporting import visualize_expenses
from runtime import BudgetRuntime


TOOL_SCHEMAS: list[FunctionToolParam] = [
    {
        "type": "function",
        "name": "list_new_csv_files",
        "description": "List CSV files in the inbox and whether each one has already been processed.",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "process_csv_file",
        "description": "Import, categorize, deduplicate, save, and mark one inbox CSV file as processed.",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": "The CSV filename from the inbox directory.",
                }
            },
            "required": ["filename"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "process_all_new_csv_files",
        "description": "Process every unprocessed CSV file found in the inbox.",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "generate_report_snapshot",
        "description": "Get a structured summary of the current expenses dataset.",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
]


def _build_tool_registry(runtime):
    return {
        "list_new_csv_files": lambda: runtime.list_new_csv_files(),
        "process_csv_file": lambda filename: runtime.process_csv_file(filename),
        "process_all_new_csv_files": lambda: runtime.process_all_new_csv_files(),
        "generate_report_snapshot": lambda: runtime.generate_report_snapshot(),
    }


def _run_rule_based_fallback(runtime):
    print("Running fallback workflow.")
    result = runtime.process_all_new_csv_files()
    result["mode"] = "fallback"
    result["report"] = runtime.generate_report_snapshot()
    return result


def _execute_tool_calls(response, registry):
    outputs: list[ResponseInputItemParam] = []
    function_calls = [item for item in response.output if item.type == "function_call"]

    for call in function_calls:
        arguments = json.loads(call.arguments or "{}")
        tool = registry[call.name]

        try:
            result = tool(**arguments)
        except Exception as exc:
            result = {"error": str(exc)}

        outputs.append(
            cast(
                ResponseInputItemParam,
                {
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": json.dumps(result),
                },
            )
        )

    return outputs


def run_agent():
    runtime = BudgetRuntime()
    client = get_openai_client()

    if client is None:
        fallback_result = _run_rule_based_fallback(runtime)
        runtime.display_reports(include_chart=False)
        print("OpenAI API key not found. Ran the local fallback workflow instead.")
        print(json.dumps(fallback_result, indent=2))
        return fallback_result

    instructions = (
        "You are a budgeting workflow agent. "
        "Use the provided tools to process new CSV files from the inbox. "
        "Always start by listing new CSV files. "
        "Then either process the files one by one with process_csv_file or use process_all_new_csv_files. "
        "After processing is complete, generate a report snapshot and provide a concise final summary."
    )

    registry = _build_tool_registry(runtime)

    try:
        response = client.responses.create(
            model=AGENT_MODEL,
            instructions=instructions,
            input="Process any new inbox CSV files and summarize the results.",
            tools=TOOL_SCHEMAS,
            tool_choice="auto",
            parallel_tool_calls=False,
            max_output_tokens=800,
        )

        while any(item.type == "function_call" for item in response.output):
            tool_outputs = _execute_tool_calls(response, registry)
            response = client.responses.create(
                model=AGENT_MODEL,
                previous_response_id=response.id,
                input=tool_outputs,
                tools=TOOL_SCHEMAS,
                tool_choice="auto",
                parallel_tool_calls=False,
                max_output_tokens=800,
            )

        runtime.display_reports(include_chart=False)
        print(response.output_text)
        visualize_expenses()
        return response.output_text
    except NotFoundError as exc:
        fallback_result = _run_rule_based_fallback(runtime)
        runtime.display_reports(include_chart=False)
        print(f"Agent model '{AGENT_MODEL}' is not available for this account.")
        print(str(exc))
        print("Ran the local fallback workflow instead.")
        print(json.dumps(fallback_result, indent=2))
        return fallback_result
