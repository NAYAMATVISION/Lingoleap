from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse


class DomainError(Exception):
    status = 400
    code = "DOMAIN_ERROR"

    def __init__(self, message="", **details):
        super().__init__(message)
        self.message, self.details = message, details


class OutOfHearts(DomainError):      status = 409; code = "OUT_OF_HEARTS"
class AttemptClosed(DomainError):    status = 409; code = "ATTEMPT_CLOSED"
class InsufficientGems(DomainError): status = 402; code = "INSUFFICIENT_GEMS"
class NotFound(DomainError):         status = 404; code = "NOT_FOUND"
class OutOfOrder(DomainError):       status = 409; code = "OUT_OF_ORDER"
class NotFinished(DomainError):      status = 409; code = "NOT_FINISHED"
class SkillLocked(DomainError):      status = 403; code = "SKILL_LOCKED"
class BadAnswer(DomainError):        status = 422; code = "BAD_ANSWER"
class RateLimited(DomainError):      status = 429; code = "RATE_LIMITED"


def _body(code, message, details=None):
    return {"error": {"code": code, "message": message, "details": details or {}}}


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def domain_handler(_, e: DomainError):
        return JSONResponse(_body(e.code, e.message, e.details), status_code=e.status)

    @app.exception_handler(HTTPException)
    async def http_handler(_, e: HTTPException):
        return JSONResponse(_body(str(e.detail), str(e.detail)), status_code=e.status_code)


# OpenAPI docs for routes that can fail with a DomainError.
ErrorOut_responses = {s: {"description": "Domain error: {error: {code, message, details}}"}
                      for s in (400, 401, 402, 403, 404, 409, 422, 429)}
