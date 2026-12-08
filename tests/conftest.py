import os

# Tests fire many requests from one client; the limiter has its own tests (D19).
os.environ["LP_RATE_LIMIT"] = "false"
