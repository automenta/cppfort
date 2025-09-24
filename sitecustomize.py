"""Project-level sitecustomize to suppress noisy urllib3 NotOpenSSLWarning on macOS/LibreSSL.

This runs early when Python initializes if the project root is on PYTHONPATH.
"""
import warnings
try:
    from urllib3.exceptions import NotOpenSSLWarning
    warnings.filterwarnings("ignore", category=NotOpenSSLWarning)
except Exception:
    # urllib3 may not be installed in all test environments; ignore failures
    pass
