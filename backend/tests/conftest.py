import os

os.environ.setdefault("TENWISE_DATABASE_URL", "sqlite:///./test.db")
os.environ.setdefault("TENWISE_JWT_SECRET", "test-secret-that-is-long-enough-for-ci")

