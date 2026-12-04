import os
import sys
from pathlib import Path
import pytest


# Ensure repository root is importable for package-qualified imports
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# A throwaway secret for tests. Must be set before backend.config is imported.
os.environ["JWT_SECRET"] = "test-only-secret-0123456789-abcdefghijklmnop"
# Tests must never call a real LLM, even if .env configures one.
os.environ["LLM_PROVIDER"] = "disabled"


@pytest.fixture
def task_manager_prompt():
    return "Build a team task manager with roles, kanban board, due dates, notifications, and project grouping."


@pytest.fixture
def ecommerce_prompt():
    return "Create an online store for handmade goods with product listings, cart, checkout, and Stripe payments."


@pytest.fixture
def hospital_prompt():
    return "Design a hospital management system with patients, appointments, secure records, doctors, and role-based access."


@pytest.fixture
def school_prompt():
    return "Build a school management system with students, teachers, courses, attendance, grades, and role-based access."
