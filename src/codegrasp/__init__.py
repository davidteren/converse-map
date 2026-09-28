"""CodeGrasp: one context call for a coding agent."""


class CodegraspError(Exception):
    """A failure the command reports as `codegrasp: <message>` with its exit code.

    Exit code 2 means bad use or bad setup, so nothing ran. Exit code 1 means a
    run started and could not finish. `report` holds what that run did finish.
    """

    def __init__(self, message: str, exit_code: int = 2, report: dict | None = None):
        super().__init__(message)
        self.message = message
        self.exit_code = exit_code
        self.report = report
