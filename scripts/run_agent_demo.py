import asyncio
import os
import sys

from dotenv import load_dotenv
from mcp.client import Client
from openai import AsyncOpenAI

from src.agent.audit.jsonl import JsonlAuditSink
from src.agent.mcp_executor import MCPToolExecutor
from src.agent.policy.tool_policy import ToolPolicy
from src.agent.providers.openai import OpenAIAgentLLM
from src.agent.runtime import AgentRuntime
from src.agent.tool_registry import MCPToolRegistry
from src.agent.tool_schema_validator import ToolSchemaValidator
from src.windows_mcp.config import WinRMConnectionConfig
from src.windows_mcp.executors.winrm import WinRMExecutor
from src.windows_mcp.server import create_server
from src.windows_mcp.transports.pypsrp_transport import PyPSRPTransport

async def main() -> None:
    load_dotenv()

    model = os.environ["OPENAI_MODEL"]
    target = os.environ["WINRM_TARGET"]

    audit_sink = JsonlAuditSink(
        "logs/agent_audit.jsonl"
    )

    winrm_config = WinRMConnectionConfig(
        username=os.environ["WINRM_USERNAME"],
        password=os.environ["WINRM_PASSWORD"],
    )

    transport = PyPSRPTransport(winrm_config)
    executor = WinRMExecutor(transport)

    mcp_server = create_server(executor=executor)

    async with Client(mcp_server) as client:
        registry = MCPToolRegistry(client)
        await registry.load()

        tool_definitions = registry.get_tool_definitions()

        print(f"Model: {model}")
        print(
            "Tools:",
            [tool.name for tool in tool_definitions],
        )

        llm = OpenAIAgentLLM(
            client=AsyncOpenAI(),
            model=model,
        )

        mcp_executor = MCPToolExecutor(client)

        runtime = AgentRuntime(
            llm=llm,
            tool_executor=mcp_executor.execute,
            policy=ToolPolicy(
                allowed_tools={
                    "get_system_health",
                    "get_top_processes",
                    "get_service_status",
                    "get_windows_events",
                    "get_scheduled_tasks",
                    "get_startup_entries",
                    "get_network_connections",
                    "get_process_details",
                },
                allowed_targets={target},
            ),
            schema_validator=ToolSchemaValidator(registry),
            tool_definitions=tool_definitions,
            audit_sink=audit_sink,
        )

        default_request = (
            f"Review recent Windows security-related events on target {target}. "
            f"Check for recent successful logons and summarize what the evidence "
            f"shows. Use the available diagnostic tools as needed and base your "
            f"answer only on returned evidence."
        )

        custom_request = " ".join(sys.argv[1:]).strip()

        if custom_request:
            user_request = (
                f"The configured and authorized target is {target}. "
                f"{custom_request}"
            )
        else:
            user_request = default_request

        response = await runtime.run(user_request)

        print("\nDiagnosis:")
        print(response)


if __name__ == "__main__":
    asyncio.run(main())
