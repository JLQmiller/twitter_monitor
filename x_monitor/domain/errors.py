class XMonitorError(Exception):
    """Base application error."""


class AccountNotFoundError(XMonitorError):
    """Raised when an account handle is not configured."""


class BrowserBusyError(XMonitorError):
    """Raised when a browser task is already running."""
