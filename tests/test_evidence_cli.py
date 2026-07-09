from __future__ import annotations

from qualla.cli import build_parser


def test_root_cli_registers_evidence_namespace() -> None:
    parser = build_parser()
    args = parser.parse_args(["evidence", "health"])

    assert args.command == "evidence"
    assert args.evidence_command == "health"
    assert callable(args.func)


def test_root_cli_registers_operational_calibration_commands() -> None:
    parser = build_parser()
    outcomes = parser.parse_args(
        [
            "evidence",
            "build-outcomes",
            "--trades",
            "trades.csv",
            "--output",
            "outcomes.csv",
            "--side",
            "short",
            "--outcome-version",
            "target-before-stop-20d/v1",
        ]
    )
    calibrate = parser.parse_args(
        [
            "evidence",
            "calibrate",
            "--dataset",
            "outcomes.csv",
            "--module",
            "base",
            "--as-of",
            "2026-01-01T00:00:00Z",
            "--strategy",
            "live_scan",
            "--strategy-version",
            "live_scan",
            "--side",
            "short",
            "--outcome-version",
            "target-before-stop-20d/v1",
        ]
    )
    status = parser.parse_args(["evidence", "calibration-status"])

    assert outcomes.evidence_command == "build-outcomes"
    assert callable(outcomes.func)
    assert calibrate.evidence_command == "calibrate"
    assert callable(calibrate.func)
    assert status.evidence_command == "calibration-status"
    assert callable(status.func)
