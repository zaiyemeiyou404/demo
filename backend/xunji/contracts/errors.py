class XunjiError(Exception):
    """Expected failure that callers can show to a person."""


class GraphValidationError(XunjiError):
    def __init__(self, messages: list[str]) -> None:
        super().__init__("; ".join(messages))
        self.messages = messages


class ModelError(XunjiError):
    """The model adapter could not complete a turn."""


class ToolError(XunjiError):
    """A tool rejected its arguments or failed in a way the graph should see."""
