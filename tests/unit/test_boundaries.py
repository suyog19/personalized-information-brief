import ast
from pathlib import Path


def imported_modules(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (name.name for name in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, f"Use explicit imports for boundary checking: {path}"
            yield node.module or ""


def test_production_dependency_boundaries():
    root = Path("src/pib")
    vendors = {"openai", "dapr", "dapr_agents", "psycopg", "sqlalchemy", "opentelemetry"}
    for path in root.rglob("*.py"):
        area = path.relative_to(root).parts[0]
        for module in imported_modules(path):
            if path.name == "models.py":
                assert not module.endswith(".ports"), (path, module)
            if area != "evaluation":
                assert not module.startswith("pib.evaluation"), (path, module)
            if area not in {"adapters", "bootstrap"}:
                assert module.split(".")[0] not in vendors, (path, module)
                assert not module.startswith("pib.adapters"), (path, module)
            if area == "core":
                assert not module.startswith("pib.") or module.startswith("pib.core"), (
                    path,
                    module,
                )
            if area == "runtime":
                assert not module.startswith("pib.agents"), (path, module)
            if area in {"runtime", "agents", "core"}:
                assert not module.startswith(("pib.api", "pib.application")), (path, module)
            if area == "api":
                assert not module.startswith(("pib.adapters", "pib.agents")), (path, module)
