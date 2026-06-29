from __future__ import annotations

from qualla.cli import build_parser


def test_root_cli_registers_evidence_namespace() -> None:
    parser = build_parser()
    args = parser.parse_args(["evidence", "health"])

    assert args.command == "evidence"
    assert args.evidence_command == "health"
    assert callable(args.func)
