# Hyperliquid Evidence Engine

Production calibration and release procedure:
[PRODUCTION_CALIBRATION.md](PRODUCTION_CALIBRATION.md).

This directory contains the implementation plan and module specifications for
the optional, Hyperliquid-first evidence and probability rating system.

Each evidence module is an independent Lego piece. Missing, disabled, stale, or
failed modules contribute neutral odds and never prevent setup detection,
backtesting, scanning, or rating from the remaining evidence.
