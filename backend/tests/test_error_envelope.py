"""
Contract tests for the error body the API returns.

Every error has to look the same, whatever produced it: a machine readable
code, a message, the request identifier and a top level detail. A client
that can read one error can read them all.
"""

import os
import sys
import json

import pytest
from fastapi import Body, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.error_handler import DataFetchError, build_error_response, handle_data_errors
from main import (
    app,
    general_exception_handler,
    http_exception_handler,
    validation_exception_handler,
)


client = TestClient(app)

ENVELOPE_KEYS = {"error", "detail", "request_id"}
ERROR_KEYS = {"code", "message", "detail", "source"}


@pytest.fixture
def error_client():
    """An app that uses the production handlers for every kind of failure."""

    test_app = FastAPI()
    test_app.add_exception_handler(HTTPException, http_exception_handler)
    test_app.add_exception_handler(RequestValidationError, validation_exception_handler)
    test_app.add_exception_handler(Exception, general_exception_handler)

    @test_app.get("/missing")
    async def missing():
        raise HTTPException(status_code=404, detail="the resource is gone")

    @test_app.post("/validate")
    async def validate(payload: dict = Body(...)):
        return payload

    @test_app.get("/boom")
    async def boom():
        raise RuntimeError("something broke")

    @test_app.get("/source")
    @handle_data_errors
    async def source():
        raise DataFetchError(detail="the provider is down", source="yfinance")

    return TestClient(test_app, raise_server_exceptions=False)


def assert_envelope(body: dict) -> None:
    """Assert that a body is the one error envelope."""

    assert set(body) == ENVELOPE_KEYS
    assert set(body["error"]) == ERROR_KEYS
    assert body["error"]["code"]
    assert body["error"]["message"]
    assert body["detail"]
    assert body["request_id"]


class TestOneEnvelopeForEveryFailure:
    def test_a_missing_resource(self, error_client):
        response = error_client.get("/missing")

        assert response.status_code == 404
        body = response.json()
        assert_envelope(body)
        assert body["error"]["code"] == "NOT_FOUND"
        assert body["detail"] == "the resource is gone"

    def test_an_invalid_request(self, error_client):
        response = error_client.post("/validate", json=["not an object"])

        assert response.status_code == 422
        body = response.json()
        assert_envelope(body)
        assert body["error"]["code"] == "VALIDATION_ERROR"

    def test_an_unhandled_failure(self, error_client):
        response = error_client.get("/boom")

        assert response.status_code == 500
        body = response.json()
        assert_envelope(body)
        assert body["error"]["code"] == "INTERNAL_ERROR"

    def test_a_failing_data_source(self, error_client):
        response = error_client.get("/source")

        assert response.status_code == 503
        body = response.json()
        assert_envelope(body)
        assert body["error"]["code"] == "DATA_UNAVAILABLE"
        assert body["error"]["source"] == "yfinance"
        assert body["detail"] == "the provider is down"

    def test_every_failure_has_the_same_keys(self, error_client):
        bodies = [
            error_client.get("/missing").json(),
            error_client.post("/validate", json=["not an object"]).json(),
            error_client.get("/boom").json(),
            error_client.get("/source").json(),
        ]

        for body in bodies:
            assert set(body) == ENVELOPE_KEYS
            assert set(body["error"]) == ERROR_KEYS


class TestRequestIdentifier:
    def test_the_body_carries_the_request_identifier_of_the_response(self):
        response = client.get("/api/does-not-exist")

        assert response.status_code == 404
        assert response.json()["request_id"] == response.headers["X-Request-ID"]

    def test_an_incoming_request_identifier_is_kept(self):
        response = client.get("/api/does-not-exist", headers={"X-Request-ID": "abc-123"})

        assert response.status_code == 404
        assert response.json()["request_id"] == "abc-123"
        assert response.headers["X-Request-ID"] == "abc-123"


class TestErrorBuilder:
    def test_the_builder_produces_the_envelope(self):
        response = build_error_response(
            status_code=418, code="TEAPOT", message="short and stout", detail="a detail"
        )

        body = json.loads(response.body)
        assert response.status_code == 418
        assert body["error"]["code"] == "TEAPOT"
        assert body["error"]["message"] == "short and stout"
        assert body["error"]["detail"] == "a detail"
        assert body["detail"] == "short and stout"

    def test_the_builder_keeps_the_source_of_a_data_failure(self):
        response = build_error_response(
            status_code=503,
            code="DATA_UNAVAILABLE",
            message="the provider is down",
            detail="the provider is down",
            source="yfinance",
        )

        body = json.loads(response.body)
        assert body["error"]["source"] == "yfinance"
