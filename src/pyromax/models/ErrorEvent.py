from __future__ import annotations

from pydantic import ConfigDict

from ..protocol.bases.request_response import Response
from .base import BaseMaxObject


class ErrorEvent(BaseMaxObject):
    """Received update
    """
    model_config = ConfigDict(arbitrary_types_allowed=True)

    update: BaseMaxObject | Response
    exception: Exception
    """Exception"""
# ruff: noqa: N999
