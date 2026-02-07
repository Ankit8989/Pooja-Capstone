"""OTEL observability: tracer and optional export. Simple setup, no cloud required."""
from __future__ import annotations

import os
from typing import Optional

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter, SpanExporter
from opentelemetry.sdk.resources import Resource


SERVICE_NAME_VALUE = "second-brain-capstone"


def _get_exporter() -> Optional[SpanExporter]:
    """Console exporter for local dev; can add OTLP later via env."""
    # Optional: OTEL_EXPORTER_OTLP_ENDPOINT for real collector
    return ConsoleSpanExporter()


def init_otel(service_name: str = SERVICE_NAME_VALUE) -> trace.Tracer:
    """Initialize OpenTelemetry tracer and return tracer instance."""
    resource = Resource.create({"service.name": service_name})
    provider = TracerProvider(resource=resource)
    exporter = _get_exporter()
    if exporter:
        provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    return trace.get_tracer(service_name, "1.0.0")


# Module-level tracer (call init_otel() from app entrypoint)
_tracer: Optional[trace.Tracer] = None


def get_tracer() -> trace.Tracer:
    global _tracer
    if _tracer is None:
        _tracer = init_otel()
    return _tracer
