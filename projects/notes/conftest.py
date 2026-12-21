def pytest_configure(config):
    config.addinivalue_line("markers", "feature(name): test of one feature")
