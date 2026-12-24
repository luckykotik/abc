from pathlib import Path
import shutil

APP_NAME = "Учебный центр"
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def data_directory() -> Path:
    """Return the editable database folder inside the Python project."""
    directory = PROJECT_ROOT / "data"
    directory.mkdir(parents=True, exist_ok=True)

    # One-time migration from the old per-user location, preserving accounts
    # and learning progress when the project is moved to this version.
    target = directory / "eduapp.sqlite3"
    if not target.exists():
        old_locations = [Path.home() / ".eduapp" / "eduapp.sqlite3"]
        try:
            from kivy.app import App
            running_app = App.get_running_app()
            if running_app:
                old_locations.insert(0, Path(running_app.user_data_dir) / "eduapp.sqlite3")
        except Exception:
            pass

        for old_path in old_locations:
            if old_path.is_file() and old_path.resolve() != target.resolve():
                shutil.copy2(old_path, target)
                break

    return directory


def database_path() -> Path:
    return data_directory() / "eduapp.sqlite3"
