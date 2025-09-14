#!/bin/bash
# Setup for HRM Harness v0.1-Alpha

cd "$(dirname "$0")" || exit 1
python -m venv venv_harness
source venv_harness/bin/activate
pip install -r requirements_harness.txt

# Daemon start (optional)
if [ "$1" = "daemon" ]; then
    nohup python train_hrm_cpp2.py --daemon --continuous --epochs 1 --poll-interval 30 > hrm_daemon.log 2>&1 &
    echo "Daemon started (PID $!); Logs: hrm_daemon.log"
fi

echo "Setup complete. Run: source venv_harness/bin/activate && python train_hrm_cpp2.py --help"
