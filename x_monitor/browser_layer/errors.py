class BrowserLayerError(Exception):
    error_code = "unknown_error"


class LoginRequiredError(BrowserLayerError):
    error_code = "login_required"


class CheckpointRequiredError(BrowserLayerError):
    error_code = "checkpoint_required"


class AccountNotFoundBrowserError(BrowserLayerError):
    error_code = "account_not_found"


class RateLimitedError(BrowserLayerError):
    error_code = "rate_limited"


class PageStructureChangedError(BrowserLayerError):
    error_code = "page_structure_changed"


class BrowserCrashedError(BrowserLayerError):
    error_code = "browser_crashed"
