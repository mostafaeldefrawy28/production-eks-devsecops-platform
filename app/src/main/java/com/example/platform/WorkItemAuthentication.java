package com.example.platform;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

/** Shared demo API token. Real SaaS identity and tenant authorization remain out of scope. */
@Component
@Profile("postgres")
public class WorkItemAuthentication extends OncePerRequestFilter {
  private final byte[] authorization;

  /** Refuses to enable the persistent API without an adequate shared token. */
  public WorkItemAuthentication(@Value("${platform.api-token}") String token) {
    if (token.isBlank() || token.length() < 32) {
      throw new IllegalArgumentException("APP_API_TOKEN must have at least 32 characters");
    }
    authorization = ("Bearer " + token).getBytes(StandardCharsets.UTF_8);
  }

  @Override
  protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response,
      FilterChain chain) throws ServletException, IOException {
    String path = request.getServletPath();
    if (path.equals("/api/work-items") || path.startsWith("/api/work-items/")) {
      String supplied = request.getHeader("Authorization");
      if (supplied == null || !MessageDigest.isEqual(authorization,
          supplied.getBytes(StandardCharsets.UTF_8))) {
        response.setHeader("WWW-Authenticate", "Bearer");
        response.sendError(401);
        return;
      }
    }
    chain.doFilter(request, response);
  }
}
