"""State changes that a model answer may propose.

The service's own code may set any session field. A model answer may not:
negotiation, login and transaction state follow from the client messages, so the
service passes every model answer and stored answer through proposals() first.
"""

from __future__ import annotations

from typing import Any

# None admits every action that the service knows. Catalog and file tree are content.
_ACTIONS: dict[str, frozenset[str] | None] = {
    "mqtt": frozenset({"increment_sys_stat", "increment_sparkplug_seq"}),
    "smtp": frozenset({"note_sender", "note_recipient"}),
    "pop3": frozenset({"note_credentials"}),
    "mysql": None,
    "smb": None,
    "rdp": frozenset({"note_probe"}),
}
_FIELDS: dict[str, frozenset[str]] = {"mysql": frozenset({"autocommit"})}


def proposals(service: str, changes: Any) -> list[dict]:
    """The part of a model answer's state_changes that the service may apply."""
    actions = _ACTIONS[service]
    kept = []
    for change in changes if isinstance(changes, list) else []:
        if not isinstance(change, dict):
            continue
        action = change.get("action")
        if action == "set_session_field":
            if change.get("field") not in _FIELDS.get(service, ()):
                continue
        elif actions is not None and action not in actions:
            continue
        kept.append(change)
    return kept
