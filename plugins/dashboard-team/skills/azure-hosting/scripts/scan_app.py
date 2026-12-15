#!/usr/bin/env python3
"""List the facts about an app that decide how to host it: what kind of app it is,
which secrets it uses, whether it needs a GPU, what data stores and schedules it has.

Usage: scan_app.py <app folder>

It never prints a secret's value: only the file, the line number and the variable name.
Each fact is a lead to confirm with the user, not a verdict.
"""
import json
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "env", "__pycache__", "dist", "build",
             ".next", "vendor", ".review", ".mypy_cache", ".pytest_cache", "site-packages", "bin", "obj"}
TEXT_EXT = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".html", ".cs", ".java", ".go", ".rb",
            ".php", ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".env", ".txt", ".csproj", ".sh",
            ".ps1", ".r", ".ipynb", ".config", ".properties", ".bicep", ".tf"}
DATA_EXT = {".csv", ".xlsx", ".xls", ".parquet", ".json", ".db", ".sqlite", ".sqlite3"}
MAX_BYTES = 2_000_000

SECRET_NAME = re.compile(r"(api[_-]?key|secret|token|passw(or)?d|pwd|conn(ection)?[_-]?str|"
                         r"client[_-]?secret|private[_-]?key|access[_-]?key|sas)", re.I)
ENV_READ = re.compile(r"""(?:os\.environ(?:\.get)?\s*[\[(]\s*|os\.getenv\s*\(\s*|process\.env\.|"""
                      r"""process\.env\[\s*|Environment\.GetEnvironmentVariable\s*\(\s*|Sys\.getenv\s*\(\s*)"""
                      r"""['"]?([A-Za-z_][A-Za-z0-9_]*)""")
LITERAL_SECRETS = [
    ("an Azure Storage account key", re.compile(r"AccountKey=[A-Za-z0-9+/=]{20,}")),
    ("a SAS token", re.compile(r"[?&]sig=[A-Za-z0-9%+/=]{20,}")),
    ("a password in a connection string", re.compile(r"(?i)\b(password|pwd)\s*=\s*[^;'\"\s]{4,}")),
    ("an OpenAI-style API key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("an AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("a private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("a hard-coded key or secret",
     re.compile(r"""(?i)\b[\w-]*(api[_-]?key|secret|token|password)[\w-]*\b['"]?\s*[:=]\s*['"][A-Za-z0-9_\-+/=.]{16,}['"]""")),
]
PLACEHOLDER = re.compile(r"(?i)(your|example|placeholder|changeme|xxx|<|\$\{|\{\{|dummy|test)")

GPU_LIBS = ["torch", "tensorflow", "transformers", "vllm", "llama_cpp", "llama-cpp", "onnxruntime-gpu",
            "diffusers", "accelerate", "bitsandbytes", "cupy", "cuda", "jax", "sentence-transformers",
            "sentence_transformers", "ultralytics", "ollama", "tgi", "text-generation-inference"]
HOSTED_AI = ["openai", "azure-ai-inference", "azure.ai.inference", "anthropic", "@azure/openai",
             "azure-ai-projects", "langchain-openai", "langchain_openai", "@anthropic-ai", "google-genai"]
DATA_STORES = {
    "Azure SQL / SQL Server": ["pyodbc", "pymssql", "mssql", "tedious", "Microsoft.Data.SqlClient", "System.Data.SqlClient"],
    "PostgreSQL": ["psycopg", "pg8000", "asyncpg", "\"pg\"", "Npgsql"],
    "MySQL": ["pymysql", "mysqlclient", "mysql2", "MySqlConnector"],
    "SQLite (a file on local disk)": ["sqlite3", "better-sqlite3", "\"sqlite\""],
    "Cosmos DB": ["azure-cosmos", "azure.cosmos", "@azure/cosmos"],
    "MongoDB": ["pymongo", "mongoose", "mongodb"],
    "Azure Blob Storage": ["azure-storage-blob", "azure.storage.blob", "@azure/storage-blob"],
    "Redis": ["redis", "ioredis"],
}
SCHEDULERS = ["apscheduler", "node-cron", "\"cron\"", "schedule.every", "TimerTrigger", "timerTrigger",
              "@app.schedule", "crontab", "BackgroundScheduler", "celery"]
WRITE_MARKERS = [r"methods\s*=\s*\[[^\]]*['\"](POST|PUT|PATCH|DELETE)", r"@\w+\.(post|put|patch|delete)\(",
                 r"\b(app|router)\.(post|put|patch|delete)\(", r"request\.files", r"<form\b", r"type=['\"]file['\"]",
                 r"st\.file_uploader", r"\.(insert|update|delete|replace)_(one|many)\(", r"\.(insert|update|delete)(One|Many)\(", r"(?i)\b(INSERT INTO|UPDATE \w+ SET|DELETE FROM)\b"]
AUTH_LIBS = ["msal", "@azure/msal", "passport", "next-auth", "flask-login", "authlib", "Microsoft.Identity.Web"]
FRAMEWORKS = {
    "Streamlit": ["streamlit"], "Dash/Plotly": ["dash"], "Flask": ["flask"], "FastAPI": ["fastapi"],
    "Django": ["django"], "Express": ["express"], "Next.js": ["next"], "ASP.NET": ["Microsoft.AspNetCore"],
    "Gradio": ["gradio"], "Shiny": ["shiny"],
}


def files(root):
    for path in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS or part.startswith(".") for part in path.relative_to(root).parts[:-1]):
            continue
        if path.is_file():
            yield path


def read(path):
    try:
        if path.stat().st_size > MAX_BYTES:
            return ""
        return path.read_text(errors="ignore")
    except OSError:
        return ""


def dependency_text(root):
    """Text of the dependency files, lowercased, for library checks."""
    names = {"requirements.txt", "pyproject.toml", "package.json", "Pipfile", "environment.yml", "setup.py"}
    out = []
    for path in files(root):
        if path.name in names or path.suffix == ".csproj":
            out.append(read(path))
    return "\n".join(out)


def mentions(text, words):
    found = []
    lowered = text.lower()
    for word in words:
        w = word.lower()
        pattern = re.escape(w) if not w[0].isalnum() else r"(?<![\w-])" + re.escape(w) + r"(?![\w])"
        if re.search(pattern, lowered):
            found.append(word.strip('"'))
    return found


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    root = Path(sys.argv[1]).resolve()
    if not root.is_dir():
        print(f"Not a folder: {root}")
        return 2

    all_files = list(files(root))
    rel = lambda p: str(p.relative_to(root))
    names = {p.name for p in all_files}
    deps = dependency_text(root)
    code = {p: read(p) for p in all_files if p.suffix.lower() in TEXT_EXT or p.name.startswith(".env")}
    code_text = "\n".join(code.values())
    facts = []

    # 1. What kind of app it is
    frameworks = [name for name, words in FRAMEWORKS.items() if mentions(deps, words)]
    server_markers = [n for n in ("Dockerfile", "docker-compose.yml", "host.json", "Procfile", "app.py",
                                  "server.js", "main.py", "manage.py", "Program.cs") if n in names]
    package = root / "package.json"
    start_script = ""
    if package.exists():
        try:
            scripts = json.loads(read(package) or "{}").get("scripts", {})
            start_script = scripts.get("start", "")
        except json.JSONDecodeError:
            pass
    html = [p for p in all_files if p.suffix == ".html"]
    if frameworks or server_markers or (start_script and "vite" not in start_script):
        kind = "Runs code on a server"
        detail = ", ".join(frameworks + server_markers + ([f"npm start: {start_script}"] if start_script else []))
        facts.append(f"App type: {kind} ({detail}). Needs compute (App Service, Container Apps or Functions), "
                     "not just static hosting.")
    elif html:
        facts.append(f"App type: static site ({len(html)} HTML file(s), no server code found). "
                     "Static hosting is enough (Azure Static Web Apps).")
    else:
        facts.append("App type: unclear (no HTML, server framework or Dockerfile found). Ask the user what it is.")
    if "host.json" in names:
        facts.append("Azure Functions project found (host.json).")
    if "Dockerfile" in names:
        facts.append("Dockerfile found: it can run as a container (Container Apps or App Service for containers).")

    # 2. Secrets
    secret_lines = []
    browser_files = set()
    for path in html:
        browser_files.add(path)
    for path in all_files:
        if path.suffix in (".js", ".mjs") and not any(s in rel(path) for s in ("server", "api/", "functions/")):
            text = code.get(path, "")
            if "require(" not in text and "process.env" not in text:
                browser_files.add(path)
    for path, text in code.items():
        for number, line in enumerate(text.splitlines(), 1):
            for match in ENV_READ.finditer(line):
                name = match.group(1)
                if SECRET_NAME.search(name):
                    secret_lines.append((rel(path), number, f"reads {name} from the environment", False))
            for label, pattern in LITERAL_SECRETS:
                found = pattern.search(line)
                if found and not PLACEHOLDER.search(found.group(0)):
                    secret_lines.append((rel(path), number, f"contains {label} written in the code",
                                         path in browser_files))
                    break
    env_files = [rel(p) for p in all_files if p.name.startswith(".env") and p.name not in (".env.example", ".env.sample")]
    settings_files = [rel(p) for p in all_files if p.name in ("local.settings.json", "appsettings.Development.json", "secrets.toml")]
    if secret_lines or env_files or settings_files:
        facts.append("Secrets: YES. The app uses values that grant access to something:")
        for file, number, what, in_browser in secret_lines[:20]:
            warning = "  <-- served to the browser: anyone can read it" if in_browser else ""
            facts.append(f"  - {file}:{number} {what}{warning}")
        if len(secret_lines) > 20:
            facts.append(f"  - ... and {len(secret_lines) - 20} more")
        for file in env_files + settings_files:
            facts.append(f"  - {file} (local secrets file: keep it out of git and out of the deployed site)")
    else:
        facts.append("Secrets: none found (no API keys, passwords or connection strings in code or env reads).")

    # 3. AI and GPU
    gpu = mentions(deps or code_text, GPU_LIBS)
    hosted = mentions(deps or code_text, HOSTED_AI)
    if gpu:
        facts.append(f"Runs models itself: {', '.join(gpu)}. Check the model size and how often it's used "
                     "before choosing a GPU (references/gpu.md). Some of these also run on CPU.")
    if hosted:
        facts.append(f"Calls a hosted AI model: {', '.join(hosted)}. That needs no GPU, only an endpoint and "
                     "ideally a managed identity instead of a key.")
    if not gpu and not hosted:
        facts.append("AI/GPU: no model libraries found. No GPU needed.")

    # 4. Data
    stores = [name for name, words in DATA_STORES.items() if mentions(deps or code_text, words)]
    data_files = [p for p in all_files if p.suffix.lower() in DATA_EXT and p.name not in
                  ("package.json", "package-lock.json", "tsconfig.json", "host.json", "local.settings.json")]
    size_mb = sum(p.stat().st_size for p in data_files) / 1_000_000
    if stores:
        facts.append(f"Data stores used: {', '.join(stores)}.")
    if data_files:
        facts.append(f"Data files shipped with the app: {len(data_files)} ({size_mb:.1f} MB), e.g. "
                     f"{', '.join(rel(p) for p in data_files[:3])}.")
    if not stores and not data_files:
        facts.append("Data: no database or data files found.")

    # 5. Schedules and sign-in
    schedules = mentions(code_text + deps, SCHEDULERS)
    if schedules:
        facts.append(f"Scheduled work: {', '.join(schedules)}. Ask how fresh the data must be. If it doesn't "
                     "need to be live, move this into a Container Apps job on a cron schedule so the app can "
                     "scale to zero. Keeping it inside the web app forces an always-on host.")
    writes = sorted({rel(p) for p, text in code.items() for marker in WRITE_MARKERS if re.search(marker, text)})
    if writes:
        facts.append(f"Accepts input or changes data (forms, uploads, POST routes or writes): {', '.join(writes[:5])}. "
                     "Ask who may change data: that decides whether it needs Viewer/Editor roles.")
    else:
        facts.append("Read-only: no forms, uploads or data writes found.")
    auth = mentions(deps or code_text, AUTH_LIBS)
    if auth:
        facts.append(f"Sign-in code: {', '.join(auth)}. Azure's built-in sign-in may replace it.")
    else:
        facts.append("Sign-in: none in the code. If only org members should see it, use the host's built-in "
                     "Microsoft Entra ID sign-in rather than writing login code.")

    print(f"Facts about {root.name} (confirm each with the user):")
    for fact in facts:
        print(fact if fact.startswith("  ") else f"- {fact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
