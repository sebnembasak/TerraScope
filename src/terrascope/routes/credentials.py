"""Check of the credentials a visitor wants to use."""

from __future__ import annotations

from flask import Blueprint
from flask.typing import ResponseReturnValue

from terrascope.core.sentinel_client import SentinelClient
from terrascope.routes.imagery import visitor_credentials
from terrascope.utils.errors import CredentialsRequiredError

bp = Blueprint("credentials", __name__)


@bp.post("/credentials/check")
def check() -> ResponseReturnValue:
    credentials = visitor_credentials()
    if credentials is None:
        raise CredentialsRequiredError()
    SentinelClient.for_credentials(credentials).verify()
    return "", 204
