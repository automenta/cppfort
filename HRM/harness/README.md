# HRM Continuous Training Harness v0.1-Alpha

## Overview

Continuous HRM for cpp2 dev: Polls Git → 'Organ' buffer (entropy-compressed raw bytes) → epics (incremental MLX train) → language minimums (snippets/concepts). Self-hosts as daemon; dogfoods in VS Code.

## Setup

1. Install deps: `./setup.sh`
2. Run: `python train_hrm_cpp2.py --continuous --epochs 1 --poll-interval 30`
3. Daemon: `python train_hrm_cpp2.py --daemon --continuous`
4. Metrics: <http://localhost:8080/epics> (count), <http://localhost:8080/loss> (avg)
5. VS Code: Tasks > "Train HRM Continuous" (post-cpp2 build)

## Dogfooding

- Edit cpp2 file → Save → Task runs build + continuous train (feeds changes to 'Organ').
- Monitor log: `tail -f hrm_daemon.log` for epics/loss.

## Alpha Notes

- Buffer: 100 entries, entropy bits ~40% savings.
- Recursion: Concepts/decisions depth=2.
- Release: Wide internal testing; report issues to Git.

For prod: Docker self-host; webhook alerts.
