package com.example.platform;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.micrometer.metrics.test.autoconfigure.AutoConfigureMetrics;
import org.springframework.boot.resttestclient.autoconfigure.AutoConfigureRestTestClient;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.servlet.client.RestTestClient;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@AutoConfigureMetrics
@AutoConfigureRestTestClient
class PlatformApplicationTests {

    @Autowired
    private RestTestClient restClient;

    @Test
    void indexReturnsPlatformMetadata() {
        restClient.get().uri("/").exchange()
            .expectStatus().is2xxSuccessful()
            .expectBody(String.class).value(body -> assertThat(body).contains("platform-app"));
    }

    @Test
    void statusEndpointReturnsConfiguredMetadata() {
        restClient.get().uri("/api/status").exchange()
            .expectStatus().is2xxSuccessful()
            .expectBody(String.class).value(body -> assertThat(body)
                .contains("\"status\":\"ok\"", "\"externalApiUrl\":\"https://api.example.com\""));
    }

    @Test
    void readinessAndPrometheusEndpointsAreAvailable() {
        restClient.get().uri("/actuator/health/readiness").exchange()
            .expectStatus().is2xxSuccessful()
            .expectBody(String.class).value(body -> assertThat(body).contains("\"status\":\"UP\""));
        restClient.get().uri("/actuator/prometheus").exchange()
            .expectStatus().isOk()
            .expectBody(String.class).value(body -> assertThat(body).contains("platform_app_requests_total"));
    }
}

