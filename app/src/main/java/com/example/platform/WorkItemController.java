package com.example.platform;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import java.net.URI;
import java.time.Instant;
import java.util.List;
import java.util.UUID;
import org.springframework.context.annotation.Profile;
import org.springframework.dao.EmptyResultDataAccessException;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/** Small persistent workload for exercising backups and dependency failures. */
@RestController
@Profile("postgres")
@Validated
@RequestMapping("/api/work-items")
public class WorkItemController {
  private final JdbcTemplate jdbc;

  /** Creates the persistent API with its configured connection pool. */
  public WorkItemController(JdbcTemplate jdbc) {
    this.jdbc = jdbc;
  }

  /** Returns one durable item or 404. */
  @GetMapping("/{id}")
  public ResponseEntity<WorkItem> get(@PathVariable UUID id) {
    try {
      WorkItem item = jdbc.queryForObject(
          "SELECT id, title, created_at FROM platform.work_item WHERE id = ?",
          (row, index) -> new WorkItem(row.getObject("id", UUID.class), row.getString("title"),
              row.getTimestamp("created_at").toInstant()), id);
      return ResponseEntity.ok(item);
    } catch (EmptyResultDataAccessException error) {
      return ResponseEntity.notFound().build();
    }
  }

  /** Bounds results and uses a stable order rather than loading an unbounded table. */
  @GetMapping
  public List<WorkItem> list(@RequestParam(defaultValue = "20") @Min(1) @Max(100) int limit) {
    return jdbc.query(
        "SELECT id, title, created_at FROM platform.work_item"
            + " ORDER BY created_at DESC, id LIMIT ?",
        (row, index) -> new WorkItem(row.getObject("id", UUID.class), row.getString("title"),
            row.getTimestamp("created_at").toInstant()), limit);
  }

  /** Creates a work item with a parameterized query. */
  @PostMapping
  public ResponseEntity<WorkItem> create(@Valid @RequestBody NewWorkItem request) {
    UUID id = UUID.randomUUID();
    WorkItem created = jdbc.queryForObject(
        "INSERT INTO platform.work_item(id, title) VALUES (?, ?) RETURNING created_at",
        (row, index) -> new WorkItem(id, request.title(),
            row.getTimestamp("created_at").toInstant()), id, request.title());
    return ResponseEntity.created(URI.create("/api/work-items/" + id)).body(created);
  }

  /** Validated write request. */
  public record NewWorkItem(@NotBlank @Size(max = 200) String title) {}

  /** Persisted work item representation. */
  public record WorkItem(UUID id, String title, Instant createdAt) {}
}
