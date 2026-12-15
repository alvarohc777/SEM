"""Errors that SEM shows to the user."""


class InputError(ValueError):
    """A study input or the model is not correct. SEM writes no files."""


class MarkerNotFound(KeyError, InputError):
    """The model has no marker comment for an element that SEM changes."""

    def __str__(self):
        return str(self.args[0]) if self.args else ""
