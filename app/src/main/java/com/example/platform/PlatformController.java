package com.example.platform;

import io.micrometer.core.instrument.Counter;
import io.micrometer.core.instrument.MeterRegistry;
import java.time.Instant;
import java.util.Map;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.util.HtmlUtils;

@RestController
public class PlatformController {

    private final PlatformProperties properties;
    private final Counter requestCounter;

    public PlatformController(PlatformProperties properties, MeterRegistry meterRegistry) {
        this.properties = properties;
        this.requestCounter = Counter.builder("platform_app_requests_total")
            .description("Total requests served by the demo platform app")
            .register(meterRegistry);
    }

    @GetMapping(value = "/", produces = MediaType.TEXT_HTML_VALUE)
    public String index() {
        requestCounter.increment();
        return """
            <!doctype html>
            <html lang="en">
              <head>
                <meta charset="utf-8">
                <meta name="viewport" content="width=device-width, initial-scale=1">
                <title>Production EKS DevSecOps Platform</title>
                <style>
                  :root {
                    color-scheme: light dark;
                    font-family: Inter, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
                    background: #0f172a;
                    color: #e5e7eb;
                  }
                  body {
                    margin: 0;
                    min-height: 100vh;
                    display: grid;
                    place-items: center;
                    background:
                      linear-gradient(135deg, rgba(14, 165, 233, 0.24), transparent 34%),
                      linear-gradient(315deg, rgba(34, 197, 94, 0.20), transparent 32%),
                      #0f172a;
                  }
                  main {
                    width: min(920px, calc(100vw - 40px));
                    padding: 32px;
                    border: 1px solid rgba(226, 232, 240, 0.18);
                    border-radius: 8px;
                    background: rgba(15, 23, 42, 0.82);
                    box-shadow: 0 24px 80px rgba(2, 6, 23, 0.35);
                  }
                  h1 {
                    margin: 0 0 12px;
                    font-size: clamp(2rem, 5vw, 4rem);
                    line-height: 1;
                  }
                  p {
                    max-width: 720px;
                    color: #cbd5e1;
                    font-size: 1.05rem;
                    line-height: 1.7;
                  }
                  dl {
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
                    gap: 16px;
                    margin: 28px 0 0;
                  }
                  div {
                    padding: 16px;
                    border: 1px solid rgba(148, 163, 184, 0.22);
                    border-radius: 8px;
                    background: rgba(30, 41, 59, 0.72);
                  }
                  dt {
                    color: #94a3b8;
                    font-size: 0.78rem;
                    text-transform: uppercase;
                  }
                  dd {
                    margin: 8px 0 0;
                    font-size: 1rem;
                    overflow-wrap: anywhere;
                  }
                  a {
                    color: #67e8f9;
                  }
                </style>
              </head>
              <body>
                <main>
                  <h1>Production EKS DevSecOps Platform</h1>
                  <p>{{GREETING}}</p>
                  <dl>
                    <div><dt>Service</dt><dd>platform-app</dd></div>
                    <div><dt>Environment</dt><dd>{{ENVIRONMENT}}</dd></div>
                    <div><dt>Version</dt><dd>{{VERSION}}</dd></div>
                    <div><dt>Status API</dt><dd><a href="/api/status">/api/status</a></dd></div>
                    <div><dt>Readiness</dt><dd><a href="/actuator/health/readiness">/actuator/health/readiness</a></dd></div>
                    <div><dt>Metrics</dt><dd><a href="/actuator/prometheus">/actuator/prometheus</a></dd></div>
                    <div><dt>Rendered At</dt><dd>{{TIMESTAMP}}</dd></div>
                  </dl>
                </main>
              </body>
            </html>
            """
            .replace("{{GREETING}}", HtmlUtils.htmlEscape(properties.greeting()))
            .replace("{{ENVIRONMENT}}", HtmlUtils.htmlEscape(properties.environment()))
            .replace("{{VERSION}}", HtmlUtils.htmlEscape(properties.version()))
            .replace("{{TIMESTAMP}}", HtmlUtils.htmlEscape(Instant.now().toString()));
    }

    @GetMapping("/api/status")
    public Map<String, Object> status() {
        requestCounter.increment();
        return Map.of(
            "status", "ok",
            "externalApiUrl", properties.externalApiUrl(),
            "observability", "actuator and prometheus endpoints enabled"
        );
    }
}
