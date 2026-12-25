"""Tests that the MCP instrumentation passes on what the mcp streams carry."""

import anyio
import pytest
from mcp.shared.message import SessionMessage
from mcp.types import JSONRPCMessage, JSONRPCNotification, JSONRPCRequest, JSONRPCResponse
from opentelemetry import trace

from starbridge.instrumentation.otel_mcp_instrumentation import TracedReceiveStream, TracedSendStream

MESSAGES = [
    JSONRPCRequest(jsonrpc="2.0", id=1, method="initialize"),
    JSONRPCNotification(jsonrpc="2.0", method="notifications/initialized"),
    JSONRPCResponse(jsonrpc="2.0", id=1, result={}),
]


@pytest.mark.parametrize("iterate", [True, False])
async def test_instrumented_streams_pass_session_messages(iterate) -> None:
    """A session message is traced and arrives unchanged, read either way."""
    spans = {}
    send, receive = anyio.create_memory_object_stream(len(MESSAGES))
    traced_send = TracedSendStream(send, trace.get_tracer(__name__), spans)
    traced_receive = TracedReceiveStream(receive, trace.get_tracer(__name__), spans)
    sent = [SessionMessage(JSONRPCMessage(message)) for message in MESSAGES]

    async with send, receive:
        for message in sent:
            await traced_send.send(message)
        iterator = aiter(traced_receive)
        for message in sent:
            received = await anext(iterator) if iterate else await traced_receive.receive()
            assert received is message
