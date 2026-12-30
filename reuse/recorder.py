"""A table that notes which entries a computation reads, with the values they had before it.

Keep every fact that a visitor can change in such tables. After an answer is computed, `facts()` is the part of
the state that the answer depends on. Two visitors with equal facts get equal answers from deterministic code.
"""


class Recorded(dict):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.start()

    def start(self):
        """Begin a new answer."""
        self._before, self._read = dict(super().items()), {}

    def facts(self):
        return tuple(sorted(self._read.items(), key=repr))

    def _note(self, key):
        self._read.setdefault(key, repr(self._before[key]) if key in self._before else "absent")

    def _note_all(self):
        self._read.setdefault("every entry", repr(sorted(self._before.items(), key=repr)))

    def __getitem__(self, key):
        self._note(key)
        return super().__getitem__(key)

    def __contains__(self, key):
        self._note(key)
        return super().__contains__(key)

    def get(self, key, default=None):
        self._note(key)
        return super().get(key, default)

    def pop(self, key, *default):
        self._note(key)
        return super().pop(key, *default)

    def setdefault(self, key, default=None):
        self._note(key)
        return super().setdefault(key, default)

    def __iter__(self):
        self._note_all()
        return super().__iter__()

    def __len__(self):
        self._note_all()
        return super().__len__()

    def keys(self):
        self._note_all()
        return super().keys()

    def values(self):
        self._note_all()
        return super().values()

    def items(self):
        self._note_all()
        return super().items()
