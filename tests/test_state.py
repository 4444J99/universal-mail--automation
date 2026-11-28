"""Tests for core.state — StateManager persistence and crash recovery."""

import json
import os

from core.state import StateManager


class TestStateManagerInit:
    def test_creates_default_state(self, tmp_state_file):
        sm = StateManager(tmp_state_file)
        assert sm.get_token() is None
        assert sm.get_total() == 0
        assert dict(sm.get_history()) == {}
        assert sm.get_last_run() is None
        assert sm.get_provider() is None

    def test_loads_existing_file(self, populated_state):
        assert populated_state.get_token() == "TOKEN123"
        assert populated_state.get_total() == 42
        assert populated_state.get_provider() == "gmail"

    def test_corrupted_file_returns_defaults(self, tmp_path):
        path = str(tmp_path / "corrupt.json")
        with open(path, "w") as f:
            f.write("NOT VALID JSON {{{")
        sm = StateManager(path)
        assert sm.get_token() is None
        assert sm.get_total() == 0

    def test_missing_file_returns_defaults(self, tmp_path):
        path = str(tmp_path / "nonexistent.json")
        sm = StateManager(path)
        assert sm.get_token() is None


class TestStateManagerSave:
    def test_save_creates_file(self, tmp_state_file):
        sm = StateManager(tmp_state_file)
        sm.save(
            page_token="abc123",
            processed_count=10,
            history={"Dev/GitHub": 5, "Misc/Other": 5},
            provider="gmail",
        )
        assert os.path.exists(tmp_state_file)
        with open(tmp_state_file) as f:
            data = json.load(f)
        assert data["next_page_token"] == "abc123"
        assert data["total_processed"] == 10
        assert data["provider"] == "gmail"
        assert data["last_run"] is not None

    def test_save_updates_state(self, state_manager):
        state_manager.save("t1", 5, {"A": 3}, "imap")
        assert state_manager.get_token() == "t1"
        assert state_manager.get_total() == 5
        assert state_manager.get_provider() == "imap"

    def test_save_without_provider(self, state_manager):
        state_manager.save("t1", 1, {})
        assert state_manager.get_provider() is None

    def test_save_persists_across_instances(self, tmp_state_file):
        sm1 = StateManager(tmp_state_file)
        sm1.save("TOKEN_A", 100, {"Label": 50}, "outlook")

        sm2 = StateManager(tmp_state_file)
        assert sm2.get_token() == "TOKEN_A"
        assert sm2.get_total() == 100
        assert sm2.get_history()["Label"] == 50


class TestStateManagerHistory:
    def test_history_returns_defaultdict(self, populated_state):
        history = populated_state.get_history()
        assert history["Dev/GitHub"] == 10
        # Unknown keys return 0 (defaultdict behavior)
        assert history["NonExistent"] == 0

    def test_save_converts_defaultdict(self, state_manager):
        from collections import defaultdict
        dd = defaultdict(int, {"A": 1, "B": 2})
        state_manager.save(None, 3, dd)
        with open(state_manager.filename) as f:
            data = json.load(f)
        assert isinstance(data["history"], dict)
        assert data["history"]["A"] == 1


class TestStateManagerClear:
    def test_clear_resets_to_defaults(self, populated_state):
        populated_state.clear()
        assert populated_state.get_token() is None
        assert populated_state.get_total() == 0
        assert populated_state.get_last_run() is None

    def test_clear_removes_file(self, tmp_state_file):
        sm = StateManager(tmp_state_file)
        sm.save("token", 1, {})
        assert os.path.exists(tmp_state_file)
        sm.clear()
        assert not os.path.exists(tmp_state_file)

    def test_clear_nonexistent_file_no_error(self, tmp_path):
        path = str(tmp_path / "doesnt_exist.json")
        sm = StateManager(path)
        sm.clear()  # Should not raise


class TestStateManagerResumable:
    def test_not_resumable_by_default(self, state_manager):
        assert state_manager.is_resumable() is False

    def test_resumable_when_token_set(self, state_manager):
        state_manager.save("token", 5, {})
        assert state_manager.is_resumable() is True

    def test_not_resumable_after_complete(self, state_manager):
        state_manager.save(None, 100, {})
        assert state_manager.is_resumable() is False


class TestVaultFreshness:
    """A stale Vault payload must never overwrite a newer local checkpoint (#244)."""

    @staticmethod
    def _with_vault(monkeypatch, remote):
        import core.state as state_mod

        class FakeVault:
            def __init__(self, **kwargs):
                self.pushed = []

            def pull(self):
                return remote

            def push(self, data, commit_message):
                self.pushed.append(data)

        monkeypatch.setattr(state_mod, "VaultSync", FakeVault)
        monkeypatch.setenv("VAULT_REPO", "owner/vault")
        monkeypatch.setenv("VAULT_PAT", "test-placeholder")

    @staticmethod
    def _write(path, **state):
        with open(path, "w") as f:
            json.dump(state, f)

    def test_newer_local_checkpoint_beats_stale_vault(self, tmp_path, monkeypatch):
        path = str(tmp_path / "state.json")
        self._write(path, next_page_token="LOCAL", total_processed=900,
                    history={}, last_run="2026-11-28T10:00:00", provider="gmail")
        self._with_vault(monkeypatch, {"next_page_token": "STALE", "total_processed": 100,
                                       "history": {}, "last_run": "2026-11-27T10:00:00"})
        sm = StateManager(path)
        assert sm.get_token() == "LOCAL"
        assert sm.get_total() == 900

    def test_newer_vault_beats_older_local(self, tmp_path, monkeypatch):
        path = str(tmp_path / "state.json")
        self._write(path, next_page_token="OLD", total_processed=100,
                    history={}, last_run="2026-11-27T10:00:00")
        self._with_vault(monkeypatch, {"next_page_token": "REMOTE", "total_processed": 900,
                                       "history": {}, "last_run": "2026-11-28T10:00:00"})
        assert StateManager(path).get_token() == "REMOTE"

    def test_vault_wins_ties_and_when_local_is_missing_or_undated(self, tmp_path, monkeypatch):
        remote = {"next_page_token": "REMOTE", "total_processed": 5,
                  "history": {}, "last_run": "2026-11-28T10:00:00"}
        self._with_vault(monkeypatch, remote)
        missing = str(tmp_path / "missing.json")
        assert StateManager(missing).get_token() == "REMOTE"
        tie = str(tmp_path / "tie.json")
        self._write(tie, next_page_token="LOCAL", last_run="2026-11-28T10:00:00")
        assert StateManager(tie).get_token() == "REMOTE"
        undated = str(tmp_path / "undated.json")
        self._write(undated, next_page_token="LOCAL", last_run="not-a-date")
        assert StateManager(undated).get_token() == "REMOTE"

    def test_dated_local_beats_undated_vault(self, tmp_path, monkeypatch):
        path = str(tmp_path / "state.json")
        self._write(path, next_page_token="LOCAL", last_run="2026-11-28T10:00:00")
        self._with_vault(monkeypatch, {"next_page_token": "REMOTE", "last_run": None})
        assert StateManager(path).get_token() == "LOCAL"

    def test_mixed_aware_and_naive_timestamps_compare(self, tmp_path, monkeypatch):
        path = str(tmp_path / "state.json")
        self._write(path, next_page_token="LOCAL", last_run="2026-11-28T10:00:00+00:00")
        self._with_vault(monkeypatch, {"next_page_token": "REMOTE", "last_run": "2020-01-01T00:00:00"})
        assert StateManager(path).get_token() == "LOCAL"
