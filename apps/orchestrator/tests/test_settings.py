from __future__ import annotations

from charlotte.config.settings import get_settings


def test_settings_load_phase01_paths() -> None:
    settings = get_settings()

    assert settings.config_path("models.yaml").exists()
    assert settings.models_config["routes"]["project_director"]["provider"] == "openrouter"
    assert settings.second_brain_enabled is True
