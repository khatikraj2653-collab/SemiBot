"""Let graph.nodes be imported offline.

The data-fetching modules create API clients and load the RAG index at import
time, so they are replaced with mocks. The scoring code under test is real.
"""
import os
import sys
from unittest.mock import MagicMock

os.environ["OPENAI_API_KEY"] = "test-key-not-real"

for name in ("macro_tools", "fundamental_tools", "market_tools", "external_tools"):
    sys.modules[f"tools.{name}"] = MagicMock()
