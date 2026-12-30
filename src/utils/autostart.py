import sys
from pathlib import Path

AUTOSTART_FILE = Path.home() / ".config" / "autostart" / "ccp-agentic-career.desktop"
PROJECT_DIR = Path(__file__).resolve().parents[2]


def is_autostart_enabled() -> bool:
    return AUTOSTART_FILE.exists()


def enable_autostart() -> str:
    AUTOSTART_FILE.parent.mkdir(parents=True, exist_ok=True)
    streamlit_bin = Path(sys.executable).parent / "streamlit"
    cmd = f'bash -c "cd \'{PROJECT_DIR}\' && PYTHONPATH=. \'{streamlit_bin}\' run ui/app.py --server.headless true"'

    desktop_entry = f"""[Desktop Entry]
Type=Application
Name=CCP Agentic Career System
Comment=Auto-start CCP Agentic Career Streamlit Dashboard
Exec={cmd}
Terminal=false
X-GNOME-Autostart-enabled=true
"""
    AUTOSTART_FILE.write_text(desktop_entry, encoding="utf-8")
    return "Auto-Start ENABLED! Agli baar laptop on hone par localhost:8501 khud chal parega."


def disable_autostart() -> str:
    if AUTOSTART_FILE.exists():
        AUTOSTART_FILE.unlink()
    return "Auto-Start DISABLED! Ab aap manually run karenge."
