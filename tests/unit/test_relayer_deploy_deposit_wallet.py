# pyright: reportPrivateUsage=false
import asyncio
import dataclasses
from urllib.parse import urlparse

import httpx
from _relayer_helpers import (
    install_relayer_handler,
    install_relayer_routes,
    make_deposit_client,
    request_json,
)

from polymarket._internal.actions.relayer.gasless import submit_deposit_wallet_create


def test_deploy_deposit_wallet_wire_payload_has_no_signature() -> None:
    captured: list[httpx.Request] = []

    async def run() -> None:
        client = await make_deposit_client()
        install_relayer_routes(
            client,
            captured,
            {
                "/submit": {
                    "state": "STATE_NEW",
                    "transactionHash": None,
                    "transactionID": "tx-dep-create",
                },
            },
        )
        try:
            handle = await submit_deposit_wallet_create(client._ctx)
            assert handle.transaction_id == "tx-dep-create"
        finally:
            await client.close()

    asyncio.run(run())
    submit_calls = [r for r in captured if urlparse(str(r.url)).path == "/submit"]
    body = request_json(submit_calls[0])
    assert body["type"] == "WALLET-CREATE"
    assert "signature" not in body
    assert "nonce" not in body
    assert body["metadata"] == ""


def test_deploy_deposit_wallet_retries_retryable_submit_error() -> None:
    captured: list[httpx.Request] = []
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        captured.append(request)
        path = urlparse(str(request.url)).path
        if path == "/submit":
            attempts += 1
            if attempts == 1:
                return httpx.Response(
                    400,
                    json={"error": "wallet busy with active action"},
                    request=request,
                )
            return httpx.Response(
                200,
                json={
                    "state": "STATE_NEW",
                    "transactionHash": None,
                    "transactionID": "tx-dep-retry",
                },
                request=request,
            )
        return httpx.Response(404, json={"error": "not mocked"}, request=request)

    async def run() -> None:
        client = await make_deposit_client()
        client._ctx = dataclasses.replace(
            client._ctx,
            environment=dataclasses.replace(client._ctx.environment, relayer_poll_frequency_ms=1),
        )
        install_relayer_handler(client, handler)
        try:
            handle = await submit_deposit_wallet_create(client._ctx)
            assert handle.transaction_id == "tx-dep-retry"
        finally:
            await client.close()

    asyncio.run(run())
    submit_calls = [r for r in captured if urlparse(str(r.url)).path == "/submit"]
    assert len(submit_calls) == 2
    assert request_json(submit_calls[0]) == request_json(submit_calls[1])
