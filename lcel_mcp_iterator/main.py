"""CLI entrypoint for LCEL MCP Iterator."""
import asyncio
import argparse
import sys
import json
from pathlib import Path
from typing import Optional

from .mcp.orchestrator import MCPIteratorOrchestrator
from .config.settings import get_settings, reload_settings
from .config.logging import setup_logging
from .mcp.session import MCPSession

# Minimal placeholder for session status used in the CLI.
# The full implementation lives elsewhere; this enum provides the
# required attributes for basic operation of the script.
from enum import Enum

class SessionStatus(Enum):
    """Simple session status enumeration for CLI compatibility."""
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"


class LCELMCPIteratorCLI:
    """Command-line interface for LCEL MCP Iterator."""

    def __init__(self):
        self.orchestrator: Optional[MCPIteratorOrchestrator] = None
        self.settings = get_settings()
        self.logger = setup_logging(self.settings)

    async def cmd_run(self, args) -> int:
        """Run build iteration on target."""
        try:
            # Create a session for the orchestrator.
            # The original code passed the settings object, which lacks the required
            # attributes (e.g., trace_collector). We instantiate a minimal MCPSession
            # with a placeholder session ID. The cpp2_mode flag is derived from settings
            # if present; otherwise it defaults to False.
            from .mcp.session import MCPSession
            session = MCPSession(
                session_id="cli_session",
                cpp2_mode=getattr(self.settings, "cpp2_mode", False)
            )
            self.orchestrator = MCPIteratorOrchestrator(session)

            # Start orchestrator in background
            orchestrator_task = asyncio.create_task(self.orchestrator.start())

            # Wait for ready state
            max_wait = 30
            waited = 0
            while self.orchestrator.state.value != "ready" and waited < max_wait:
                await asyncio.sleep(1)
                waited += 1

            if self.orchestrator.state.value != "ready":
                print(f"❌ Orchestrator failed to start (state: {self.orchestrator.state.value})")
                return 1

            print(f"🚀 Starting build iteration for target: {args.target}")

            # Run iteration
            result = await self.orchestrator.run_build_iteration(
                target=args.target,
                max_iterations=args.max_iterations,
                session_id=args.session
            )

            # Display results
            if result.success:
                print(f"✅ Build iteration succeeded!")
                print(f"   Strategy: {result.strategy.value}")
                print(f"   Duration: {result.duration:.2f}s")
                print(f"   Confidence: {result.analysis_confidence:.2f}")
                return 0
            else:
                print(f"❌ Build iteration failed")
                print(f"   Strategy: {result.strategy.value}")
                print(f"   Error: {result.error_message}")
                print(f"   Duration: {result.duration:.2f}s")
                if result.recommendations:
                    print(f"   Recommendations:")
                    for rec in result.recommendations:
                        print(f"     - {rec}")
                return 1

        except KeyboardInterrupt:
            print("\n🛑 Interrupted by user")
            return 130
        except Exception as e:
            print(f"💥 Fatal error: {e}")
            self.logger.error("CLI run command failed: %s", e)
            return 1
        finally:
            if self.orchestrator:
                await self.orchestrator.stop()

    async def cmd_status(self, args) -> int:
        """Show orchestrator status."""
        try:
            self.orchestrator = MCPIteratorOrchestrator(self.settings)
            status = self.orchestrator.get_status()

            if args.json:
                print(json.dumps(status, indent=2))
            else:
                print("📊 LCEL MCP Iterator Status")
                print(f"   State: {status['state']}")
                print(f"   Running: {status['running']}")
                print(f"   Uptime: {status['uptime']:.1f}s")
                print(f"   Current Target: {status['current_target'] or 'None'}")
                print(f"   Iterations: {status['iteration_count']}")
                print(f"   Success Rate: {status['success_rate']:.1%}")
                print(f"   Total/Successful: {status['total_iterations']}/{status['successful_iterations']}")

                print("\n🔧 Component Status:")
                for component, comp_status in status['component_status'].items():
                    if isinstance(comp_status, dict):
                        print(f"   {component}: {json.dumps(comp_status, indent=4)}")
                    else:
                        print(f"   {component}: {comp_status}")

            return 0

        except Exception as e:
            print(f"💥 Status check failed: {e}")
            return 1

    async def cmd_sessions(self, args) -> int:
        """Manage sessions."""
        from .mcp.session import SessionStore

        try:
            session_store = SessionStore(self.settings)

            if args.list:
                sessions = await session_store.list_sessions(
                    status=SessionStatus(args.status) if args.status else None,
                    limit=args.limit
                )

                if args.json:
                    session_data = [s.to_dict() for s in sessions]
                    print(json.dumps(session_data, indent=2))
                else:
                    print(f"📋 Sessions ({len(sessions)} found)")
                    for session in sessions:
                        age = (session.updated_at - session.created_at) / 3600
                        print(f"   {session.id[:8]} | {session.status.value:10} | {session.target:20} | {age:.1f}h ago")

            elif args.show:
                session = await session_store.get_session(args.show)
                if not session:
                    print(f"❌ Session {args.show} not found")
                    return 1

                if args.json:
                    print(json.dumps(session.to_dict(), indent=2))
                else:
                    print(f"📄 Session: {session.id}")
                    print(f"   Target: {session.target}")
                    print(f"   Status: {session.status.value}")
                    print(f"   Created: {session.created_at}")
                    print(f"   Conversation Turns: {len(session.conversation)}")
                    print(f"   Success Rate: {session.metrics.success_rate:.1%}")

            elif args.delete:
                success = await session_store.delete_session(args.delete)
                if success:
                    print(f"✅ Session {args.delete} deleted")
                else:
                    print(f"❌ Failed to delete session {args.delete}")
                    return 1

            await session_store.close()
            return 0

        except Exception as e:
            print(f"💥 Session management failed: {e}")
            return 1

    async def cmd_providers(self, args) -> int:
        """Manage LLM providers."""
        from .lcel.quota import QuotaManager

        try:
            quota_manager = QuotaManager(self.settings)
            stats = quota_manager.get_provider_stats()

            if args.json:
                print(json.dumps(stats, indent=2))
            else:
                print("🤖 LLM Provider Status")
                for name, provider_stats in stats.items():
                    status_emoji = "✅" if provider_stats["status"] == "available" else "❌"
                    print(f"   {status_emoji} {name:15} | {provider_stats['model']:20} | "
                          f"{provider_stats['success_rate']:.1%} success | "
                          f"{provider_stats['total_requests']} requests")

            if args.reset:
                await quota_manager.reset_provider_status(args.reset)
                print(f"✅ Provider {args.reset} status reset")

            return 0

        except Exception as e:
            print(f"💥 Provider management failed: {e}")
            return 1

    async def cmd_agent_demo(self, args) -> int:
        """Run a minimal agent demo using the Harmony shim."""
        from .lcel.chains import harmony_cpp2_debug
        # Dummy trace object with required attributes
        from types import SimpleNamespace
        dummy_trace = SimpleNamespace(
            metadata={},
            source_code="int main() { return 0; }",
            trace_summary="Demo trace for agents"
        )
        try:
            result = await harmony_cpp2_debug(dummy_trace)
            print("🚀 Agent demo result:")
            print(result)
            return 0
        except Exception as e:
            print(f"❌ Agent demo failed: {e}")
            return 1

    async def cmd_health(self, args) -> int:
        """Perform comprehensive health check."""
        try:
            print("🏥 Performing health check...")

            # Check LCEL engine
            from .lcel.engine import LCELConversationEngine
            from .lcel.quota import QuotaManager

            quota_manager = QuotaManager(self.settings)
            lcel_engine = LCELConversationEngine(quota_manager, self.settings)

            health = await lcel_engine.health_check()

            if args.json:
                print(json.dumps(health, indent=2))
            else:
                status_emoji = "✅" if health["status"] == "healthy" else "❌"
                print(f"   {status_emoji} LCEL Engine: {health['status']}")
                print(f"   🤖 Provider Available: {health['provider_available']}")
                print(f"   🔗 Chains Initialized: {health['chains_initialized']}")

                if health.get("performance_stats"):
                    perf = health["performance_stats"]
                    print(f"   📊 Performance: {perf['total_analyses']} analyses, "
                          f"{perf['average_latency']:.2f}s avg latency")

            return 0 if health["status"] == "healthy" else 1

        except Exception as e:
            print(f"💥 Health check failed: {e}")
            return 1

    async def cmd_config(self, args) -> int:
        """Configuration management."""
        try:
            if args.show:
                if args.json:
                    # Convert settings to dict (simplified)
                    config_dict = {
                        "debug": self.settings.debug,
                        "mcp": {
                            "server_path": self.settings.mcp.server_path,
                            "timeout": self.settings.mcp.timeout,
                        },
                        "build": {
                            "max_iterations": self.settings.build.max_iterations,
                            "enable_lcel_decisions": self.settings.build.enable_lcel_decisions,
                        },
                        "session": {
                            "max_sessions": self.settings.session.max_sessions,
                            "persistence_enabled": self.settings.session.persistence_enabled,
                        }
                    }
                    print(json.dumps(config_dict, indent=2))
                else:
                    print("⚙️  Configuration")
                    print(f"   Debug Mode: {self.settings.debug}")
                    print(f"   MCP Server: {self.settings.mcp.server_path}")
                    print(f"   Max Iterations: {self.settings.build.max_iterations}")
                    print(f"   LCEL Decisions: {self.settings.build.enable_lcel_decisions}")
                    print(f"   Session Persistence: {self.settings.session.persistence_enabled}")

            elif args.reload:
                reload_settings()
                print("✅ Configuration reloaded")

            return 0

        except Exception as e:
            print(f"💥 Configuration management failed: {e}")
            return 1

def create_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="LCEL MCP Iterator - Intelligent Build Orchestration",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s run my_target                    # Run build iteration
  %(prog)s run my_target --max-iterations 5 # Limit iterations
  %(prog)s status                           # Show status
  %(prog)s sessions --list                  # List all sessions
  %(prog)s providers                        # Show LLM providers
  %(prog)s health                           # Health check
        """
    )

    parser.add_argument("--json", action="store_true", help="Output in JSON format")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--config", help="Configuration file path")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Run command
    run_parser = subparsers.add_parser("run", help="Run build iteration")
    run_parser.add_argument("target", help="Build target to iterate on")
    run_parser.add_argument("--max-iterations", type=int, default=10, help="Maximum iterations")
    run_parser.add_argument("--session", help="Existing session ID to continue")

    # Status command
    status_parser = subparsers.add_parser("status", help="Show orchestrator status")

    # Sessions command
    sessions_parser = subparsers.add_parser("sessions", help="Manage sessions")
    sessions_group = sessions_parser.add_mutually_exclusive_group(required=True)
    sessions_group.add_argument("--list", action="store_true", help="List sessions")
    sessions_group.add_argument("--show", help="Show session details")
    sessions_group.add_argument("--delete", help="Delete session")
    sessions_parser.add_argument("--status", choices=["active", "completed", "failed"], help="Filter by status")
    sessions_parser.add_argument("--limit", type=int, default=20, help="Limit results")

    # Providers command
    providers_parser = subparsers.add_parser("providers", help="Manage LLM providers")
    providers_parser.add_argument("--reset", help="Reset provider status")

    # Health command
    health_parser = subparsers.add_parser("health", help="Perform health check")
    # Agent demo command - runs a simple agent sequence to showcase functionality
    subparsers.add_parser("agent-demo", help="Run a minimal agent demonstration")

    # Config command
    config_parser = subparsers.add_parser("config", help="Configuration management")
    config_group = config_parser.add_mutually_exclusive_group(required=True)
    config_group.add_argument("--show", action="store_true", help="Show configuration")
    config_group.add_argument("--reload", action="store_true", help="Reload configuration")

    return parser


async def main():
    """Main CLI entry point."""
    parser = create_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    cli = LCELMCPIteratorCLI()

    # Dispatch to command handlers
    command_map = {
        "run": cli.cmd_run,
        "status": cli.cmd_status,
        "sessions": cli.cmd_sessions,
        "providers": cli.cmd_providers,
        "health": cli.cmd_health,
        "config": cli.cmd_config,
        "agent-demo": cli.cmd_agent_demo,
    }

    handler = command_map.get(args.command)
    if not handler:
        print(f"❌ Unknown command: {args.command}")
        return 1

    try:
        return await handler(args)
    except KeyboardInterrupt:
        print("\n🛑 Interrupted by user")
        return 130


def run():
    """Synchronous entry point."""
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n🛑 Interrupted by user")
        sys.exit(130)


if __name__ == "__main__":
    run()
