"""Quick import verification for the researcher_eval system."""
import sys
sys.path.insert(0, r'c:\Users\hamza\PycharmProjects\PythonProject4')

errors = []
tests = [
    ("fastapi", "FastAPI"),
    ("uvicorn", "Uvicorn"),
    ("sqlalchemy", "SQLAlchemy"),
    ("asyncpg", "asyncpg"),
    ("redis", "Redis"),
    ("celery", "Celery"),
    ("streamlit", "Streamlit"),
    ("plotly", "Plotly"),
    ("langchain", "LangChain"),
    ("langchain_openai", "LangChain-OpenAI"),
    ("reportlab", "ReportLab"),
    ("openpyxl", "openpyxl"),
    ("httpx", "httpx"),
    ("pydantic", "Pydantic"),
    ("pydantic_settings", "Pydantic-Settings"),
    ("Levenshtein", "Levenshtein"),
    ("tenacity", "Tenacity"),
    ("pandas", "Pandas"),
    ("numpy", "NumPy"),
    ("scipy", "Scipy"),
]

print("=" * 50)
print("DEPENDENCY CHECK")
print("=" * 50)
for mod, name in tests:
    try:
        m = __import__(mod)
        ver = getattr(m, "__version__", "?")
        print(f"  ✅ {name:<25} {ver}")
    except ImportError as e:
        print(f"  ❌ {name:<25} MISSING: {e}")
        errors.append(name)

print("=" * 50)
if errors:
    print(f"MISSING: {errors}")
else:
    print("ALL DEPENDENCIES OK!")
print("=" * 50)

# Test our modules
print("\nTesting researcher_eval modules...")
try:
    from researcher_eval.config import settings
    print(f"  ✅ Config loaded. LLM={settings.llm_enabled}, Provider={settings.llm_provider}")
except Exception as e:
    print(f"  ❌ Config: {e}")

try:
    from researcher_eval.core.key_rotator import ScopusKeyRotator
    print(f"  ✅ KeyRotator importable")
except Exception as e:
    print(f"  ❌ KeyRotator: {e}")

try:
    from researcher_eval.core.scoring import ScoringEngine
    print(f"  ✅ ScoringEngine importable")
except Exception as e:
    print(f"  ❌ ScoringEngine: {e}")

try:
    from researcher_eval.reports.pdf_generator import generate_individual_pdf
    print(f"  ✅ PDF generator importable")
except Exception as e:
    print(f"  ❌ PDF generator: {e}")

try:
    from researcher_eval.reports.excel_generator import generate_full_excel
    print(f"  ✅ Excel generator importable")
except Exception as e:
    print(f"  ❌ Excel generator: {e}")

print("\nSystem ready!")
