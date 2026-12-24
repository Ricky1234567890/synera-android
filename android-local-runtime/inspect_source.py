from pathlib import Path
import re

root = Path("synera-0.4.1")
out = Path("stage30-source-inspection.txt")
interesting_names = {
    "MainActivity.kt", "AndroidManifest.xml", "build.gradle", "build.gradle.kts",
    "settings.gradle", "settings.gradle.kts", "gradle.properties", "index.html",
    "engine.js", "tauri-bridge.js", "android-host.js"
}
roots = [
    root / "android-port/app/src/main",
    root / "android-port",
    root / "renderer",
]
files = set()
for base in roots:
    if not base.exists():
        continue
    for p in base.rglob("*"):
        if not p.is_file():
            continue
        if p.name in interesting_names or (
            p.suffix in {".kt", ".java"} and any(k in p.name.lower() for k in ("chat", "history", "database", "store", "activity"))
        ):
            files.add(p)

secret_patterns = [
    re.compile(r"(?i)(api[_-]?key|access[_-]?token|password|secret)(\s*[:=]\s*)[\"'][^\"']+[\"']"),
    re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._~+/-]+=*"),
]
with out.open("w", encoding="utf-8") as f:
    f.write("SYNERA STAGE 30 SOURCE INSPECTION\n")
    f.write("Generated from the Stage27 archive after applying the Android overlay.\n")
    f.write("Only selected Android, renderer, and persistence-related source files are included.\n\n")
    for p in sorted(files):
        try:
            content = p.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            f.write(f"\n===== {p} [READ ERROR: {e}] =====\n")
            continue
        content = content[:50000]
        content = secret_patterns[0].sub(r"\\g<1>\\g<2>[REDACTED]", content)
        content = secret_patterns[1].sub(r"\\g<1>[REDACTED]", content)
        f.write(f"\n===== {p} ({len(content)} chars shown) =====\n")
        f.write(content)
        f.write("\n")
    f.write(f"\nTOTAL_SELECTED_FILES={len(files)}\n")
print(f"Created {out} with {len(files)} selected source files.")
