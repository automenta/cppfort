#!/usr/bin/env python3
"""Small test harness for ProviderManager"""

import sys
from pathlib import Path

# Ensure project root is on sys.path so 'tools' package is importable when running this script
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from tools.provider_manager import ProviderManager

def run_test():
    pm = ProviderManager()
    print("Running discovery...")
    discovered = pm.discover()
    print("Discovered:", discovered)
    print("Providers in cache:")
    for k, v in pm.list_providers().items():
        print(f" - {k}: quota={v.get('quota')} meta={v.get('meta')}")

    sel = pm.select_provider(prefer=["openai", "azure_openai"]) or pm.select_provider()
    print("Selected provider:", sel)

    if sel:
        print("Recording usage of 1.5 units")
        ok = pm.record_usage(sel, 1.5)
        print("Recorded:", ok)
        print("Updated entry:", pm.list_providers().get(sel))

if __name__ == '__main__':
    run_test()
