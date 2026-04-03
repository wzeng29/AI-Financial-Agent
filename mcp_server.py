from runtime import BudgetRuntime

try:
    from mcp.server.fastmcp import FastMCP
except ImportError as exc:
    raise ImportError(
        "The MCP SDK is not installed. Install it with `pip install mcp` to run mcp_server.py."
    ) from exc


mcp = FastMCP("budget-agent")
runtime = BudgetRuntime()


@mcp.tool()
def list_new_csv_files():
    """List CSV files in the inbox and identify which ones still need processing."""
    return runtime.list_new_csv_files()


@mcp.tool()
def process_csv_file(filename: str):
    """Process one CSV file from the inbox end-to-end."""
    return runtime.process_csv_file(filename)


@mcp.tool()
def process_all_new_csv_files():
    """Process all unprocessed CSV files in the inbox."""
    return runtime.process_all_new_csv_files()


@mcp.tool()
def generate_report_snapshot():
    """Return a structured report snapshot from expenses.csv."""
    return runtime.generate_report_snapshot()


@mcp.tool()
def get_transactions_by_category(category: str, month: str | None = None, limit: int | None = None):
    """Return transaction details filtered by category, with optional month and result limit."""
    return runtime.get_transactions_by_category(category=category, month=month, limit=limit)


if __name__ == "__main__":
    try:
        mcp.run()
    except KeyboardInterrupt:
        print("MCP server stopped.")
