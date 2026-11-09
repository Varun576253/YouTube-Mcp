"""Explicit domain failures; codes never depend on recovery-message wording."""


class DomainError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
