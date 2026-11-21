"""Saved preferences: the model, the folder, the store, and the CLI's indifference (ADR-0025)."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from caddcalc.cli import main
from caddcalc.core.errors import SpecError, UsageError
from caddcalc.gui.preference_keys import COLOR_SCHEME, FOLDER_NAMES, REGISTRY
from caddcalc.preferences import (
    FILE_NAME,
    Choice,
    FolderNames,
    Preference,
    PreferenceRegistry,
    Preferences,
    PreferenceStore,
    config_dir,
    decode,
    encode,
)
from caddcalc.preferences import store as store_module
from caddcalc.preferences.model import MAX_BYTES

NAMES = FolderNames(windows_macos="App Name", linux="app-name")
PLATFORMS = ("win32", "darwin", "linux")


def _file(path: Path, preferences: object, schema: object = 1) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema": schema, "preferences": preferences}), encoding="utf-8")


def _saved(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))["preferences"]


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "folder" / FILE_NAME


@pytest.fixture
def store(path: Path) -> PreferenceStore:
    return PreferenceStore(path, REGISTRY)


# --- the model ---------------------------------------------------------------------------


@pytest.mark.parametrize("options", [(), (("a", "A"), ("a", "B")), (("", "Empty"),)])
def test_a_choice_needs_distinct_non_empty_ids(options: tuple[tuple[str, str], ...]) -> None:
    with pytest.raises(SpecError):
        Choice(options)


def test_a_choice_keeps_its_ids_and_untranslated_labels() -> None:
    assert COLOR_SCHEME.kind.ids == ("system", "light", "dark")
    assert COLOR_SCHEME.kind.label("system") == "Match system"
    assert COLOR_SCHEME.default == "system"
    assert COLOR_SCHEME.applies == "live"


@pytest.mark.parametrize(
    "key", ["color", "Appearance.scheme", "appearance.", "a..b", "a.b-c", "1a.b"]
)
def test_a_key_is_dotted_lowercase_segments(key: str) -> None:
    with pytest.raises(SpecError, match="dotted"):
        Preference(key, Choice((("a", "A"),)), "a", "Label")


def test_a_default_must_be_one_of_its_kinds_values() -> None:
    with pytest.raises(SpecError, match="default"):
        Preference("a.b", Choice((("a", "A"),)), "z", "Label")


def test_applies_is_live_or_next_start() -> None:
    with pytest.raises(SpecError, match="applies"):
        Preference("a.b", Choice((("a", "A"),)), "a", "Label", applies="later")  # type: ignore[arg-type]


@pytest.mark.parametrize("keys", [("a.b", "a.b"), ("a.b", "a.b.c")])
def test_the_registry_refuses_a_repeated_key_or_one_that_starts_another(
    keys: tuple[str, str],
) -> None:
    prefs = [Preference(key, Choice((("a", "A"),)), "a", "Label") for key in keys]
    with pytest.raises(SpecError):
        PreferenceRegistry(prefs)


def test_a_snapshot_gives_the_default_until_set_and_drops_a_value_equal_to_it() -> None:
    empty = Preferences()
    assert empty.get(COLOR_SCHEME) == "system"
    dark = empty.with_value(COLOR_SCHEME, "dark")
    assert dark.get(COLOR_SCHEME) == "dark"
    assert empty.get(COLOR_SCHEME) == "system", "snapshots are immutable"
    assert dict(dark.with_value(COLOR_SCHEME, "system").values) == {}
    assert dict(dark.without(COLOR_SCHEME).values) == {}


def test_a_value_the_kind_refuses_is_a_usage_error() -> None:
    with pytest.raises(UsageError):
        Preferences().with_value(COLOR_SCHEME, "purple")


def test_encoding_is_sorted_utf8_lf_with_a_final_newline_and_stable() -> None:
    prefs = Preferences().with_value(COLOR_SCHEME, "dark")
    data = encode(prefs)
    assert (
        data
        == b'{\n  "preferences": {\n    "appearance.color_scheme": "dark"\n  },\n  "schema": 1\n}\n'
    )
    assert encode(decode(data, REGISTRY)[0]) == data


def test_unknown_keys_are_kept_and_written_back() -> None:
    data = json.dumps(
        {"schema": 1, "preferences": {"later.key": [1, 2], "appearance.color_scheme": "dark"}}
    )
    prefs, problems = decode(data.encode(), REGISTRY)
    assert problems == []
    assert prefs.get(COLOR_SCHEME) == "dark"
    assert json.loads(encode(prefs.without(COLOR_SCHEME)))["preferences"] == {"later.key": [1, 2]}


def test_an_invalid_value_takes_the_default_and_is_kept_raw_until_set() -> None:
    data = json.dumps({"schema": 1, "preferences": {"appearance.color_scheme": "purple"}}).encode()
    prefs, problems = decode(data, REGISTRY)
    assert prefs.get(COLOR_SCHEME) == "system"
    assert [(p.kind, p.key) for p in problems] == [("invalid", "appearance.color_scheme")]
    assert "purple" not in problems[0].message, "a message never shows the file's contents"
    assert json.loads(encode(prefs))["preferences"] == {"appearance.color_scheme": "purple"}
    assert json.loads(encode(prefs.with_value(COLOR_SCHEME, "light")))["preferences"] == {
        "appearance.color_scheme": "light"
    }


@pytest.mark.parametrize(
    "data",
    [
        b"not json",
        b"\xff\xfe\x00",
        b"[]",
        b'{"preferences": {}}',
        b'{"schema": true, "preferences": {}}',
        b'{"schema": "1", "preferences": {}}',
        b'{"schema": 0, "preferences": {}}',
        b'{"schema": 1, "preferences": []}',
        b'{"schema": 1, "preferences": {"a.b": NaN}}',
        b"[" * 200_000,  # nested past Python's recursion limit, within the size cap
        b" " * (MAX_BYTES + 1),
    ],
    ids=lambda data: repr(data[:24]),
)
def test_bad_content_is_corrupt_and_gives_the_defaults(data: bytes) -> None:
    prefs, problems = decode(data, REGISTRY)
    assert prefs == Preferences()
    assert [p.kind for p in problems] == ["corrupt"]


def test_a_newer_schema_is_read_best_effort_and_said() -> None:
    data = json.dumps({"schema": 2, "preferences": {"appearance.color_scheme": "dark"}}).encode()
    prefs, problems = decode(data, REGISTRY)
    assert prefs.get(COLOR_SCHEME) == "dark"
    assert [p.kind for p in problems] == ["newer"]


# --- the folder --------------------------------------------------------------------------


def test_the_guard_every_branch_resolves_inside_the_tests_folder(tmp_path: Path) -> None:
    """With the conftest fixture, no branch of the resolver can reach a real profile."""
    home = Path.home()
    assert home.is_relative_to(tmp_path), "Path.home() follows the fixture on this platform"
    without_override = {k: v for k, v in os.environ.items() if k != "CADDCALC_CONFIG_DIR"}
    for platform in PLATFORMS:
        for env in (os.environ, without_override):
            folder, problem = config_dir(platform, env, home, FOLDER_NAMES)
            assert problem is None
            assert folder is not None
            assert folder.is_relative_to(tmp_path), (platform, folder)


def test_each_platforms_folder(tmp_path: Path) -> None:
    home = tmp_path / "home"
    env = {"APPDATA": str(tmp_path / "Roaming"), "XDG_CONFIG_HOME": str(tmp_path / "xdg")}
    assert config_dir("win32", env, home, NAMES) == (tmp_path / "Roaming" / "App Name", None)
    assert config_dir("darwin", env, home, NAMES) == (
        home / "Library" / "Application Support" / "App Name",
        None,
    )
    assert config_dir("linux", env, home, NAMES) == (tmp_path / "xdg" / "app-name", None)
    assert config_dir("linux", {"XDG_CONFIG_HOME": "relative"}, home, NAMES) == (
        home / ".config" / "app-name",
        None,
    )
    assert config_dir("linux", {}, home, NAMES) == (home / ".config" / "app-name", None)


def test_the_override_wins_on_every_platform(tmp_path: Path) -> None:
    env = {"CADDCALC_CONFIG_DIR": str(tmp_path / "mine"), "APPDATA": str(tmp_path / "Roaming")}
    for platform in PLATFORMS:
        assert config_dir(platform, env, tmp_path, NAMES) == (tmp_path / "mine", None)


@pytest.mark.parametrize(
    ("platform", "env", "home"),
    [
        ("linux", {"CADDCALC_CONFIG_DIR": "relative"}, Path.cwd()),
        ("win32", {}, Path.cwd()),
        ("win32", {"APPDATA": "relative"}, Path.cwd()),
        ("darwin", {}, None),
        ("linux", {}, None),
        ("linux", {}, Path("relative")),
    ],
)
def test_an_unusable_folder_is_none_never_a_fallback(
    platform: str, env: dict[str, str], home: Path | None
) -> None:
    folder, problem = config_dir(platform, env, home, NAMES)
    assert folder is None
    assert problem is not None
    assert problem.kind == "no_folder"


def test_the_folder_names_come_from_the_product_name() -> None:
    assert FolderNames(windows_macos="CADD Calculator", linux="cadd-calculator") == FOLDER_NAMES


# --- the store ---------------------------------------------------------------------------


def test_with_no_path_nothing_is_kept_or_written(tmp_path: Path) -> None:
    memory = PreferenceStore(None, REGISTRY)
    assert memory.write(COLOR_SCHEME, "dark") is None
    assert memory.load() == (Preferences(), [])
    assert list(tmp_path.rglob(FILE_NAME)) == []


def test_no_file_is_no_problem_and_reading_creates_nothing(
    store: PreferenceStore, path: Path
) -> None:
    assert store.load() == (Preferences(), [])
    assert not path.parent.exists()


def test_a_write_creates_the_folder_and_saves_only_overrides(
    store: PreferenceStore, path: Path
) -> None:
    assert store.write(COLOR_SCHEME, "dark") is None
    assert _saved(path) == {"appearance.color_scheme": "dark"}
    assert store.load()[0].get(COLOR_SCHEME) == "dark"
    assert store.write(COLOR_SCHEME, "system") is None, "Match system is Reset"
    assert _saved(path) == {}
    assert store.write(COLOR_SCHEME, "light") is None
    assert store.reset(COLOR_SCHEME) is None
    assert _saved(path) == {}
    assert [p.name for p in path.parent.iterdir()] == [FILE_NAME], "no temporary file is left"


def test_a_reset_with_no_file_writes_none(store: PreferenceStore, path: Path) -> None:
    assert store.reset(COLOR_SCHEME) is None
    assert not path.parent.exists()


def test_a_write_merges_one_key_into_the_file_as_it_is_now(
    store: PreferenceStore, path: Path
) -> None:
    """Another copy of the app, or a newer build, keeps its keys."""
    _file(path, {"other.key": True, "appearance.color_scheme": "light"})
    assert store.write(COLOR_SCHEME, "dark") is None
    assert _saved(path) == {"other.key": True, "appearance.color_scheme": "dark"}


def test_bytes_that_wouldnt_change_arent_written(
    store: PreferenceStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    store.write(COLOR_SCHEME, "dark")

    def refuse(*_args: object) -> None:
        raise AssertionError("written")

    monkeypatch.setattr(store_module, "_write_atomically", refuse)
    assert store.write(COLOR_SCHEME, "dark") is None


def test_a_corrupt_file_is_set_aside_on_the_first_save(store: PreferenceStore, path: Path) -> None:
    path.parent.mkdir(parents=True)
    path.write_bytes(b"{broken")
    prefs, problems = store.load()
    assert prefs == Preferences()
    assert [p.kind for p in problems] == ["corrupt"]
    assert path.read_bytes() == b"{broken", "reading never changes the file"
    assert store.write(COLOR_SCHEME, "dark") is None
    assert path.with_name(f"{FILE_NAME}.bad").read_bytes() == b"{broken"
    assert _saved(path) == {"appearance.color_scheme": "dark"}


def test_a_file_too_large_is_corrupt_without_being_read(
    store: PreferenceStore, path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path.parent.mkdir(parents=True)
    path.write_bytes(b" " * (MAX_BYTES + 1))

    def unread(_self: Path) -> bytes:
        raise AssertionError("read")

    monkeypatch.setattr(Path, "read_bytes", unread)
    assert [p.kind for p in store.load()[1]] == ["corrupt"]


def test_a_newer_file_is_never_written(store: PreferenceStore, path: Path) -> None:
    _file(path, {"appearance.color_scheme": "light"}, schema=2)
    before = path.read_bytes()
    problem = store.write(COLOR_SCHEME, "dark")
    assert problem is not None
    assert problem.kind == "newer"
    assert path.read_bytes() == before


def test_a_file_that_cant_be_read_is_never_set_aside_or_written(
    store: PreferenceStore, path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A lock held for a moment, by antivirus or the indexer, mustn't cost the user's file."""
    _file(path, {"appearance.color_scheme": "light"})
    before = path.read_bytes()

    def locked(_self: Path) -> bytes:
        raise PermissionError("locked")

    monkeypatch.setattr(Path, "read_bytes", locked)
    assert [p.kind for p in store.load()[1]] == ["unreadable"]
    problem = store.write(COLOR_SCHEME, "dark")
    assert problem is not None
    assert problem.kind == "unreadable"
    monkeypatch.undo()
    assert path.read_bytes() == before
    assert not path.with_name(f"{FILE_NAME}.bad").exists()


def test_a_failed_write_leaves_the_old_file_whole_and_no_temporary(
    store: PreferenceStore, path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _file(path, {"appearance.color_scheme": "light"})
    before = path.read_bytes()

    def refuse(*_args: object) -> None:
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "replace", refuse)
    problem = store.write(COLOR_SCHEME, "dark")
    assert problem is not None
    assert (problem.kind, problem.key) == ("unwritable", "appearance.color_scheme")
    assert path.read_bytes() == before
    assert [p.name for p in path.parent.iterdir()] == [FILE_NAME]


# --- the command line (ADR-0025 M1, §7) --------------------------------------------------


@pytest.mark.parametrize(
    "content",
    [
        json.dumps({"schema": 1, "preferences": {"appearance.color_scheme": "dark"}}),
        json.dumps({"schema": 9, "preferences": {"display.units": "mm", "x.y": [1]}}),
        "{corrupt",
    ],
)
def test_the_cli_gives_the_same_output_whatever_preferences_are_saved(
    content: str, capsys: pytest.CaptureFixture[str]
) -> None:
    argv = ["run", "sheet_metal.bend_allowance"]

    def outputs() -> tuple[str, str]:
        assert main(argv) == 0
        plain = capsys.readouterr().out
        assert main([*argv, "--json"]) == 0
        return plain, capsys.readouterr().out

    without = outputs()
    folder = Path(os.environ["CADDCALC_CONFIG_DIR"])
    folder.mkdir(parents=True)
    (folder / FILE_NAME).write_text(content, encoding="utf-8")
    assert outputs() == without
