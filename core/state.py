"""
State management for email automation processing.

Provides persistence of processing state for crash recovery and resumption
of interrupted runs.
"""

import json
import logging
import os
import tempfile
from collections import defaultdict
from typing import Any, Dict, Optional
from datetime import datetime

from .vault_sync import VaultSync

logger = logging.getLogger(__name__)


class StateManager:
    """
    Handles persistence of the processing state.

    Saves page tokens, processed counts, and label statistics to a JSON file
    for crash recovery. Each provider can use its own state file.
    Optionally syncs state to a centralized GitHub Vault if VAULT_REPO is set.

    Attributes:
        filename: Path to the state JSON file
        state: Current state dictionary
        vault: Optional VaultSync instance for centralized state management
    """

    def __init__(self, filename: str):
        """
        Initialize the state manager.

        Args:
            filename: Path to the local state file (JSON)
        """
        self.filename = filename
        self.vault = None
        
        vault_repo = os.environ.get("VAULT_REPO")
        vault_pat = os.environ.get("VAULT_PAT")
        if vault_repo and vault_pat:
            vault_path = os.environ.get("VAULT_PATH", f"universal-mail/{os.path.basename(filename)}")
            self.vault = VaultSync(repo=vault_repo, pat=vault_pat, path=vault_path)
            
        self.state = self._load()

    def _load(self) -> Dict[str, Any]:
        """Load the freshest state: Vault (if configured) vs the local checkpoint.

        A Vault copy only wins when it is at least as recent as the local file
        (by ``last_run``). A stale Vault payload must never overwrite a newer
        local checkpoint, or a resumed run would rewind to an older page token.
        """
        local_state = self._load_local()

        if self.vault:
            logger.info("Attempting to load state from remote Vault...")
            remote_state = self.vault.pull()
            if remote_state:
                if local_state is not None and _is_newer(local_state, remote_state):
                    logger.warning(
                        "Remote Vault state (last_run=%s) is older than local checkpoint "
                        "(last_run=%s); keeping the local checkpoint.",
                        remote_state.get("last_run"),
                        local_state.get("last_run"),
                    )
                    return local_state
                logger.info("Successfully loaded state from remote Vault.")
                return remote_state

        if local_state is not None:
            return local_state
        return self._default_state()

    def _load_local(self) -> Optional[Dict[str, Any]]:
        """Read the local state file, or None when it is absent or unreadable."""
        if not os.path.exists(self.filename):
            return None
        try:
            with open(self.filename, "r") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse state file {self.filename}: {e}")
            return None
        except Exception as e:
            logger.error(f"Failed to load state file {self.filename}: {e}")
            return None
        return data if isinstance(data, dict) else None

    def _default_state(self) -> Dict[str, Any]:
        """Return the default state structure."""
        return {
            "next_page_token": None,
            "total_processed": 0,
            "history": {},
            "last_run": None,
            "provider": None,
        }

    def save(
        self,
        page_token: Optional[str],
        processed_count: int,
        history: Dict[str, int],
        provider: Optional[str] = None,
    ) -> None:
        """
        Save current processing state.

        Args:
            page_token: The next page token for resumption (or None if complete)
            processed_count: Total number of messages processed
            history: Dict mapping label names to counts
            provider: Optional provider identifier (gmail, imap, etc.)
        """
        self.state["next_page_token"] = page_token
        self.state["total_processed"] = processed_count
        self.state["history"] = dict(history)  # Convert defaultdict to dict
        self.state["last_run"] = datetime.now().isoformat()
        if provider:
            self.state["provider"] = provider

        directory = os.path.dirname(self.filename) or "."
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                "w", dir=directory, delete=False, prefix=".state.", suffix=".tmp"
            ) as f:
                tmp_path = f.name
                json.dump(self.state, f, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, self.filename)
            
            # Push to vault if configured
            if self.vault:
                self.vault.push(
                    data=self.state,
                    commit_message=f"Sync state (processed: {processed_count})"
                )
                
        except Exception as e:
            logger.error(f"Failed to save state to {self.filename}: {e}")
            if tmp_path is not None and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass

    def get_token(self) -> Optional[str]:
        """Get the saved page token for resumption."""
        return self.state.get("next_page_token")

    def get_total(self) -> int:
        """Get the total number of processed messages."""
        return self.state.get("total_processed", 0)

    def get_history(self) -> defaultdict:
        """
        Get the label statistics history.

        Returns:
            defaultdict(int) with label counts
        """
        return defaultdict(int, self.state.get("history", {}))

    def get_last_run(self) -> Optional[str]:
        """Get the timestamp of the last run."""
        return self.state.get("last_run")

    def get_provider(self) -> Optional[str]:
        """Get the provider identifier from the last run."""
        return self.state.get("provider")

    def clear(self) -> None:
        """Clear the state file (reset to defaults)."""
        self.state = self._default_state()
        try:
            if os.path.exists(self.filename):
                os.remove(self.filename)
        except Exception as e:
            logger.error(f"Failed to clear state file {self.filename}: {e}")

    def is_resumable(self) -> bool:
        """Check if there's a valid state to resume from."""
        return self.state.get("next_page_token") is not None


def _last_run(state: Dict[str, Any]) -> Optional[datetime]:
    """Parse a state's ``last_run`` timestamp; None when missing or malformed."""
    value = state.get("last_run")
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    # Compare naive and aware stamps on one footing (naive = local wall time).
    return parsed.astimezone() if parsed.tzinfo is None else parsed


def _is_newer(candidate: Dict[str, Any], other: Dict[str, Any]) -> bool:
    """True when ``candidate`` has a valid last_run strictly newer than ``other``'s."""
    mine = _last_run(candidate)
    if mine is None:
        return False
    theirs = _last_run(other)
    return theirs is None or mine > theirs
