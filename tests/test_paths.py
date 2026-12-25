from core.paths import application_data_directory, resolve_writable_data_path


def test_application_data_directory():
    path = application_data_directory()
    assert str(path)


def test_relative_data_path_becomes_user_data_path():
    path = resolve_writable_data_path("data/memory.db")
    assert path.is_absolute()
