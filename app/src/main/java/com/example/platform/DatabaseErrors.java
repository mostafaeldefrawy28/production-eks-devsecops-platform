package com.example.platform;

import jakarta.validation.ConstraintViolationException;
import java.util.Map;
import org.springframework.context.annotation.Profile;
import org.springframework.dao.DataAccessException;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

/** Returns bounded client errors without exposing database connection details. */
@RestControllerAdvice
@Profile("postgres")
public class DatabaseErrors {
  @ExceptionHandler(ConstraintViolationException.class)
  public ResponseEntity<Map<String, String>> invalidLimit() {
    return ResponseEntity.badRequest().body(Map.of("error", "limit must be between 1 and 100"));
  }

  @ExceptionHandler(DataAccessException.class)
  public ResponseEntity<Map<String, String>> unavailable() {
    return ResponseEntity.status(503).body(Map.of("error", "database temporarily unavailable"));
  }
}
