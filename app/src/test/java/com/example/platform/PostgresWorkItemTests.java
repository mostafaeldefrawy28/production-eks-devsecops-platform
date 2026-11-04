package com.example.platform;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Map;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.resttestclient.TestRestTemplate;
import org.springframework.boot.resttestclient.autoconfigure.AutoConfigureTestRestTemplate;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

/** Real PostgreSQL/Flyway HTTP tests; CI supplies an isolated PostgreSQL service. */
@EnabledIfEnvironmentVariable(named = "PG_TEST_URL", matches = ".+")
@AutoConfigureTestRestTemplate
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@ActiveProfiles("postgres")
class PostgresWorkItemTests {
  private static final String TOKEN = "integration-test-token-at-least-32-characters";

  @Autowired
  private TestRestTemplate http;

  @DynamicPropertySource
  static void database(DynamicPropertyRegistry properties) {
    String url = System.getenv("PG_TEST_URL");
    String username = System.getenv("PG_TEST_USERNAME");
    String password = System.getenv("PG_TEST_PASSWORD");
    properties.add("spring.datasource.url", () -> url);
    properties.add("spring.datasource.username", () -> username);
    properties.add("spring.datasource.password", () -> password);
    properties.add("platform.api-token", () -> TOKEN);
  }

  private HttpHeaders headers() {
    HttpHeaders headers = new HttpHeaders();
    headers.setBearerAuth(TOKEN);
    return headers;
  }

  @Test
  void unauthorizedClientsCannotReadOrWrite() {
    assertThat(http.getForEntity("/api/work-items", String.class).getStatusCode().value())
        .isEqualTo(401);
    assertThat(http.postForEntity("/api/work-items", Map.of("title", "blocked"), String.class)
        .getStatusCode().value()).isEqualTo(401);
  }

  @Test
  void workItemsPersistAndQueriesTreatSqlAsData() {
    String title = "Customer onboarding '; DROP TABLE platform.work_item; --";
    var created = http.exchange("/api/work-items", HttpMethod.POST,
        new HttpEntity<>(Map.of("title", title), headers()), String.class);
    assertThat(created.getStatusCode().value()).isEqualTo(201);
    var fetched = http.exchange(created.getHeaders().getLocation(), HttpMethod.GET,
        new HttpEntity<>(headers()), String.class);
    assertThat(fetched.getStatusCode().value()).isEqualTo(200);
    assertThat(fetched.getBody()).contains(title);
    var listed = http.exchange("/api/work-items?limit=100", HttpMethod.GET,
        new HttpEntity<>(headers()), String.class);
    assertThat(listed.getBody()).contains(title);
  }

  @Test
  void invalidInputAndUnboundedQueriesAreRejected() {
    var invalid = http.exchange("/api/work-items", HttpMethod.POST,
        new HttpEntity<>(Map.of("title", " "), headers()), String.class);
    assertThat(invalid.getStatusCode().value()).isEqualTo(400);
    var unbounded = http.exchange("/api/work-items?limit=101", HttpMethod.GET,
        new HttpEntity<>(headers()), String.class);
    assertThat(unbounded.getStatusCode().value()).isEqualTo(400);
    var missing = http.exchange("/api/work-items/00000000-0000-0000-0000-000000000000",
        HttpMethod.GET, new HttpEntity<>(headers()), String.class);
    assertThat(missing.getStatusCode().value()).isEqualTo(404);
  }
}
