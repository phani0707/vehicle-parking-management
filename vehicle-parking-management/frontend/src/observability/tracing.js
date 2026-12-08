/**
 * Frontend OpenTelemetry instrumentation and error/performance telemetry.
 *
 * - Exports browser traces via OTLP/HTTP when VITE_OTEL_TRACES_ENABLED is true.
 * - Propagates W3C traceparent headers to backend API calls.
 * - Tracks unhandled errors, API failures, and page navigation performance.
 * - Never records secrets, JWT tokens, passwords, or customer PII.
 */

import { SpanStatusCode, trace } from '@opentelemetry/api';
import { ZoneContextManager } from '@opentelemetry/context-zone';
import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-http';
import { registerInstrumentations } from '@opentelemetry/instrumentation';
import { FetchInstrumentation } from '@opentelemetry/instrumentation-fetch';
import { XMLHttpRequestInstrumentation } from '@opentelemetry/instrumentation-xml-http-request';
import { Resource } from '@opentelemetry/resources';
import { BatchSpanProcessor } from '@opentelemetry/sdk-trace-base';
import { WebTracerProvider } from '@opentelemetry/sdk-trace-web';
import {
  ATTR_SERVICE_NAME,
  ATTR_SERVICE_VERSION,
} from '@opentelemetry/semantic-conventions';

const SERVICE_NAME =
  import.meta.env.VITE_OTEL_SERVICE_NAME || 'vehicle-parking-frontend';
const SERVICE_VERSION = import.meta.env.VITE_APP_VERSION || '1.0.0';
const APP_ENV = import.meta.env.VITE_APP_ENV || 'development';
const OTLP_ENDPOINT =
  import.meta.env.VITE_OTEL_EXPORTER_OTLP_ENDPOINT || 'http://localhost:4318';
const TRACES_ENABLED = import.meta.env.VITE_OTEL_TRACES_ENABLED !== 'false';
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

let initialized = false;

function buildCorsOriginPattern(urlString) {
  try {
    const parsed = new URL(urlString);
    const escaped = parsed.origin.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    return new RegExp(`^${escaped}`);
  } catch {
    return /^http:\/\/localhost:8000/;
  }
}

export function initFrontendTracing() {
  if (initialized || typeof window === 'undefined' || !TRACES_ENABLED) {
    return;
  }

  try {
    const resource = new Resource({
      [ATTR_SERVICE_NAME]: SERVICE_NAME,
      [ATTR_SERVICE_VERSION]: SERVICE_VERSION,
      'deployment.environment': APP_ENV,
    });

    const trimmedEndpoint = OTLP_ENDPOINT.replace(/\/+$/, '');
    const exporter = new OTLPTraceExporter({
      url: `${trimmedEndpoint}/v1/traces`,
    });

    const provider = new WebTracerProvider({
      resource,
      spanProcessors: [new BatchSpanProcessor(exporter)],
    });

    provider.register({
      contextManager: new ZoneContextManager(),
    });

    const apiOriginRegex = buildCorsOriginPattern(API_BASE_URL);

    registerInstrumentations({
      instrumentations: [
        new FetchInstrumentation({
          propagateTraceHeaderCorsUrls: [apiOriginRegex],
          clearTimingResources: true,
        }),
        new XMLHttpRequestInstrumentation({
          propagateTraceHeaderCorsUrls: [apiOriginRegex],
        }),
      ],
    });

    // Global unhandled JS error & promise rejection tracking
    window.addEventListener('error', (event) => {
      recordFrontendError(event.error || new Error(event.message), {
        source: 'window.onerror',
      });
    });

    window.addEventListener('unhandledrejection', (event) => {
      const err =
        event.reason instanceof Error
          ? event.reason
          : new Error(String(event.reason || 'Unhandled promise rejection'));
      recordFrontendError(err, { source: 'unhandledrejection' });
    });

    initialized = true;
  } catch (err) {
    // Telemetry initialization must never break application startup.
    console.warn('OpenTelemetry frontend tracing initialization skipped:', err);
  }
}

export function getFrontendTracer() {
  return trace.getTracer(SERVICE_NAME, SERVICE_VERSION);
}

export function recordFrontendError(error, context = {}) {
  const tracer = getFrontendTracer();
  const span = tracer.startSpan('frontend.error');
  try {
    span.setAttribute('error.type', error?.name || 'Error');
    span.setAttribute('error.source', String(context.source || 'react'));
    if (context.route) {
      span.setAttribute('page.route', String(context.route));
    }
    span.setStatus({
      code: SpanStatusCode.ERROR,
      message: error?.message || 'Frontend error',
    });
    span.recordException(error);
  } finally {
    span.end();
  }
}

export function recordApiFailure(method, path, statusCode) {
  const tracer = getFrontendTracer();
  const span = tracer.startSpan('frontend.api_failure');
  try {
    span.setAttribute('http.method', String(method || 'GET').toUpperCase());
    span.setAttribute('http.route', String(path || 'unknown'));
    span.setAttribute('http.status_code', Number(statusCode || 0));
    span.setStatus({
      code: SpanStatusCode.ERROR,
      message: `API request failed with status ${statusCode || 'network_error'}`,
    });
  } finally {
    span.end();
  }
}

export function recordPagePerformance(pageName) {
  const tracer = getFrontendTracer();
  const span = tracer.startSpan('frontend.page_view');
  try {
    span.setAttribute('page.name', String(pageName));
    if (typeof performance !== 'undefined' && performance.getEntriesByType) {
      const navEntries = performance.getEntriesByType('navigation');
      if (navEntries && navEntries.length > 0) {
        const nav = navEntries[0];
        if (nav.domContentLoadedEventEnd > 0) {
          span.setAttribute(
            'performance.dom_content_loaded_ms',
            Math.round(nav.domContentLoadedEventEnd)
          );
        }
        if (nav.loadEventEnd > 0) {
          span.setAttribute(
            'performance.load_event_ms',
            Math.round(nav.loadEventEnd)
          );
        }
      }
    }
  } finally {
    span.end();
  }
}
