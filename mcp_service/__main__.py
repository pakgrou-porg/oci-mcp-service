"""CLI entry point for MCP Service.

Satisfies: AC-7 (python -m mcp_service --version returns version string)
ADR-008: Python 3.11+ syntax.
"""

from __future__ import annotations

import argparse
import sys

from . import __version__, __service_name__


def main() -> int:
    """CLI entry point for MCP Service.

    Usage:
        python -m mcp_service --version
        python -m mcp_service --help
        python -m mcp_service run [--host HOST] [--port PORT] [--log-level LEVEL]

    Returns:
        Exit code: 0 on success, 1 on error.
    """
    parser = argparse.ArgumentParser(
        prog="mcp_service",
        description="OCI Administrative MCP Service — infrastructure management via MCP protocol.",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"{__service_name__} {__version__}",
    )

    parser.add_argument(
        "run",
        nargs="?",
        const="run",
        help="Run the MCP server.",
    )

    parser.add_argument(
        "--host",
        default="localhost",
        help="Host to bind to (default: localhost).",
    )

    parser.add_argument(
        "--port",
        type=int,
        default=8080,
        help="Port to bind to (default: 8080).",
    )

    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Log level (default: INFO).",
    )

    parser.add_argument(
        "--mtls-cert",
        default="",
        help="Path to TLS certificate file (enables mTLS).",
    )

    parser.add_argument(
        "--mtls-key",
        default="",
        help="Path to TLS private key file.",
    )

    parser.add_argument(
        "--mtls-ca",
        default="",
        help="Path to CA certificate for client verification.",
    )

    args = parser.parse_args()

    if args.run is None:
        parser.print_help()
        return 0

    # Import here to avoid loading server on --version/--help
    from .config.settings import ServerSettings
    from .server.server import run_server

    # Build config from CLI args (env vars still take precedence)
    config = ServerSettings(
        host=args.host,
        port=args.port,
        log_level=args.log_level,
        tls_cert_file=args.mtls_cert,
        tls_key_file=args.mtls_key,
        tls_ca_file=args.mtls_ca,
    )

    run_server(config)
    return 0


if __name__ == "__main__":
    sys.exit(main())
