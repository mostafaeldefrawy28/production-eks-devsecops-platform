package com.example.platform;

import jakarta.validation.constraints.NotBlank;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.validation.annotation.Validated;

@Validated
@ConfigurationProperties(prefix = "platform")
public record PlatformProperties(
    @NotBlank String greeting,
    @NotBlank String environment,
    @NotBlank String version,
    @NotBlank String externalApiUrl
) {
}

