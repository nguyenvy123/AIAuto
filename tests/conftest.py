# tests/conftest.py
import pytest

# Cấu hình pytest-asyncio cho toàn bộ test suite
def pytest_configure(config):
    config.addinivalue_line("markers", "asyncio: mark test as async")
