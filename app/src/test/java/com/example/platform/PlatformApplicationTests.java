package com.example.platform;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.micrometer.metrics.test.autoconfigure.AutoConfigureMetrics;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.resttestclient.TestRestTemplate;
import org.springframework.boot.resttestclient.autoconfigure.AutoConfigureTestRestTemplate;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.http.ResponseEntity;

@AutoConfigureTestRestTemplate
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@AutoConfigureMetrics
class PlatformApplicationTests {

    @LocalServerPort
    private int port;

    @Autowired
    private TestRestTemplate restTemplate;

    @Test
    void indexReturnsPlatformMetadata() {
        ResponseEntity<String> response = restTemplate.getForEntity("http://localhost:" + port + "/", String.class);

        assertThat(response.getStatusCode().is2xxSuccessful()).isTrue();
        assertThat(response.getBody()).contains("platform-app");
    }

    @Test
    void statusEndpointReturnsConfiguredMetadata() {
        ResponseEntity<String> response = restTemplate.getForEntity(
            "http://localhost:" + port + "/api/status", String.class);

        assertThat(response.getStatusCode().is2xxSuccessful()).isTrue();
        assertThat(response.getBody()).contains("\"status\":\"ok\"");
        assertThat(response.getBody()).contains("\"externalApiUrl\":\"https://api.example.com\"");
    }

    @Test
    void readinessAndPrometheusEndpointsAreAvailable() {
        restTemplate.getForEntity("http://localhost:" + port + "/api/status", String.class);
        ResponseEntity<String> readiness = restTemplate.getForEntity(
            "http://localhost:" + port + "/actuator/health/readiness", String.class);
        ResponseEntity<String> metrics = restTemplate.getForEntity(
            "http://localhost:" + port + "/actuator/prometheus", String.class);

        assertThat(readiness.getStatusCode().is2xxSuccessful()).isTrue();
        assertThat(readiness.getBody()).contains("\"status\":\"UP\"");
        assertThat(metrics.getStatusCode().value()).as("Prometheus endpoint HTTP status").isEqualTo(200);
        assertThat(metrics.getBody()).contains("platform_app_requests_total");
        assertThat(metrics.getBody()).contains("http_server_requests_seconds_bucket");
    }
}

