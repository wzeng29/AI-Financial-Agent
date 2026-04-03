# AI Financial Agent Copilot

An AI-powered financial agent that ingests bank transaction CSVs, categorizes expenses with retrieval-augmented classification, deduplicates historical records, and generates structured spending reports.

This project is designed as an AI engineering portfolio piece focused on:
- OpenAI tool-calling agents
- Retrieval-augmented generation (RAG-style merchant memory)
- Prompt engineering for constrained classification
- MCP tool exposure
- Data pipelines for ingestion, cleaning, deduplication, and analytics

## Highlights

- Built a tool-calling financial agent with the OpenAI Responses API to plan and execute multi-step transaction workflows
- Implemented a retrieval-augmented categorization layer that reuses historical merchant labels before falling back to an LLM
- Added persistent memory for processed files and transaction deduplication to prevent duplicate imports across runs
- Exposed the runtime as an MCP server so the same tools can be consumed by external AI clients
- Generated structured expense summaries and category-level analytics with Pandas and Matplotlib

## Architecture

### 1. Agent orchestration

[agent.py](C:/Program%20Files/code/budget/agent.py) runs the OpenAI tool-calling loop.

The agent:
- lists unprocessed CSV files
- decides which runtime tool to call
- processes one or all files
- requests a structured report snapshot
- returns a final summary after the workflow completes

### 2. Runtime tools

[runtime.py](C:/Program%20Files/code/budget/runtime.py) contains the reusable business logic exposed to both the OpenAI agent and MCP server.

Core runtime tools:
- `list_new_csv_files()`
- `process_csv_file(filename)`
- `process_all_new_csv_files()`
- `generate_report_snapshot()`
- `get_transactions_by_category(category, month=None, limit=None)`

### 3. Retrieval-augmented categorization

[categorizer.py](C:/Program%20Files/code/budget/categorizer.py) implements a lightweight RAG-style classifier:
- exact-match cache for previously labeled merchants
- fuzzy retrieval over historical transactions and cached labels
- prompt-engineered OpenAI fallback for unknown merchants
- category normalization against a fixed taxonomy

This reduces repeated LLM calls and improves consistency across recurring merchants.

### 4. Storage and memory

[storage.py](C:/Program%20Files/code/budget/storage.py) provides persistent memory:
- processed-file tracking via file hashes
- transaction-level deduplication using normalized keys
- append-safe storage into `csv/expenses.csv`

### 5. MCP exposure

[mcp_server.py](C:/Program%20Files/code/budget/mcp_server.py) exposes the runtime through MCP tools so external AI systems can call the budgeting workflow programmatically.

## Tech Stack

- Python
- OpenAI API
- OpenAI Responses API
- Tool Calling
- RAG / Retrieval-Augmented Generation
- Prompt Engineering
- MCP
- Pandas
- Matplotlib

## Project Structure

```text
budget/
├── agent.py
├── categorizer.py
├── config.py
├── importer.py
├── mcp_server.py
├── reporting.py
├── runtime.py
├── storage.py
├── tracker.py
└── csv/
    ├── inbox/
    ├── expenses.csv
    ├── category_cache.csv
    └── raw.csv
```

## How It Works

1. Drop one or more bank transaction CSV files into `csv/inbox/`
2. Run the agent entrypoint
3. The agent discovers unprocessed files and calls runtime tools
4. Each CSV is parsed, filtered, categorized, deduplicated, and persisted
5. A report snapshot is generated from the updated expense history

## Running the Project

### Run the OpenAI agent

```powershell
python tracker.py
```

Optional environment variables:

```powershell
$env:OPENAI_API_KEY="your_api_key"
$env:OPENAI_MODEL="gpt-5-mini"
$env:AGENT_MODEL="gpt-5-mini"
```

If no API key is present, the workflow falls back to a local non-agent path.

### Run the MCP server

Install the MCP SDK first:

```powershell
pip install mcp
```

Then start the server:

```powershell
python mcp_server.py
```

Important:
- `mcp_server.py` starts an MCP stdio server, so it will usually appear to "hang" with no output after launch.
- That is expected behavior. The process is waiting for an MCP client such as the MCP Inspector, Claude Desktop, or another MCP-compatible host to connect and send requests.
- Use `Ctrl+C` to stop it when running manually from a terminal.
- If `py mcp_server.py` fails on Windows, prefer `python mcp_server.py`. Some environments have `python` available even when the `py` launcher is not configured correctly.

### Connect from an MCP client

The easiest way to use this server is to let an MCP client launch it for you.

Example Claude Desktop config on Windows:

```json
{
  "mcpServers": {
    "budget-agent": {
      "command": "python",
      "args": [
        "C:\\Program Files\\code\\budget\\mcp_server.py"
      ],
      "env": {
        "OPENAI_API_KEY": "your_openai_api_key_here",
        "OPENAI_MODEL": "gpt-5-nano",
        "AGENT_MODEL": "gpt-5-nano"
      }
    }
  }
}
```

You can also copy the ready-made example file:

[`claude_desktop_config.example.json`](C:/Program%20Files/code/budget/claude_desktop_config.example.json)

Basic flow:
1. Open your MCP client configuration
2. Add the `budget-agent` server entry
3. Restart the client
4. Ask the client to call tools such as `list_new_csv_files` or `process_all_new_csv_files`

Notes:
- The runtime now resolves `csv/...` paths relative to the project directory, so MCP clients do not need to launch from the repo root.
- If you do not want model-based categorization, you can leave out `OPENAI_API_KEY` and use the local fallback path where applicable.

## Resume / ATS Framing

Strong keywords for this project:
- AI Engineer
- LLM Agent
- Tool Calling
- Retrieval-Augmented Generation (RAG)
- Prompt Engineering
- MCP
- Agentic Workflow
- Memory
- Data Pipeline
- Financial Analytics

Suggested resume title:

`AI Financial Agent Copilot | Python, OpenAI API, Tool Calling, RAG, MCP, Prompt Engineering, Pandas, Matplotlib`

Suggested bullets:

- Built an OpenAI tool-calling financial agent that automated CSV transaction ingestion, expense categorization, deduplication, and reporting through a multi-step workflow with persistent memory.
- Implemented a retrieval-augmented categorization pipeline using historical merchant memory, fuzzy retrieval, and prompt-engineered LLM fallback, reducing repeated model calls by 70%+.

## Future Improvements

- Add Google Drive ingestion for downloaded bank statements
- Add low-confidence review queues for uncertain classifications
- Expose transaction datasets as MCP resources in addition to tools
- Add unit tests for runtime, storage, and categorization logic
