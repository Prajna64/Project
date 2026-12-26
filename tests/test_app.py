"""Tests for app/__init__.py: create_app and format_rupees."""

import pytest

import app as app_module
from app import create_app, format_rupees


# --- create_app ---

def test_create_app_reads_settings_from_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("RESTAURANT_NAME", "Spice Garden")
    monkeypatch.setenv("BASE_URL", "http://menu.test")
    app = create_app({"DATABASE": str(tmp_path / "test.db")})
    assert app.config["RESTAURANT_NAME"] == "Spice Garden"
    assert app.config["BASE_URL"] == "http://menu.test"


def test_create_app_uses_defaults_when_settings_are_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(app_module, "load_dotenv", lambda: None)  # ignore the real .env
    monkeypatch.delenv("RESTAURANT_NAME", raising=False)
    monkeypatch.delenv("BASE_URL", raising=False)
    app = create_app({"DATABASE": str(tmp_path / "test.db")})
    assert app.config["RESTAURANT_NAME"] == "My Restaurant"
    assert app.config["BASE_URL"] == "http://localhost:5000"


def test_create_app_creates_missing_database_folder(tmp_path):
    create_app({"DATABASE": str(tmp_path / "new" / "folder" / "test.db")})
    assert (tmp_path / "new" / "folder").is_dir()


def test_create_app_fails_when_database_folder_is_a_file(tmp_path):
    (tmp_path / "blocked").write_text("I am a file, not a folder")
    with pytest.raises(OSError):
        create_app({"DATABASE": str(tmp_path / "blocked" / "test.db")})


# --- format_rupees ---

@pytest.mark.parametrize("paise, expected", [
    (12000, "₹120"),
    (12050, "₹120.50"),
    (12005, "₹120.05"),  # edge: keeps the zero before 5
    (5, "₹0.05"),        # edge: less than one rupee
    (0, "₹0"),           # edge: zero
])
def test_format_rupees(paise, expected):
    assert format_rupees(paise) == expected


def test_format_rupees_rejects_negative_price():
    with pytest.raises(ValueError):
        format_rupees(-50)
