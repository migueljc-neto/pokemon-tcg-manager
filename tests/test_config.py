from pokemon_tcg_manager import config


def test_missing_file_means_no_settings(tmp_path):
    assert config.load(tmp_path) == config.Settings()


def test_save_then_load_round_trips(tmp_path):
    folder = tmp_path / "new-folder"
    path = config.save(config.Settings(spreadsheet_id="abc123"), folder)
    assert path.exists()
    assert config.load(folder).spreadsheet_id == "abc123"


def test_damaged_file_is_ignored(tmp_path):
    (tmp_path / config.SETTINGS_FILE).write_text("{not json", encoding="utf-8")
    assert config.load(tmp_path) == config.Settings()


def test_wrong_types_are_ignored(tmp_path):
    (tmp_path / config.SETTINGS_FILE).write_text('{"spreadsheet_id": 5}', encoding="utf-8")
    assert config.load(tmp_path).spreadsheet_id is None


def test_config_dir_is_named_after_the_app():
    assert config.config_dir().name == config.APP_NAME
