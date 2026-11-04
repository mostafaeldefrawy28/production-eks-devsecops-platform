# syntax=docker/dockerfile:1.7
FROM maven:3.9.9-eclipse-temurin-17 AS build
WORKDIR /workspace

COPY pom.xml .
RUN mvn -B -q dependency:go-offline

COPY src ./src
RUN mvn -B clean package

FROM eclipse-temurin:17-jre-alpine
LABEL org.opencontainers.image.title="platform-app" \
      org.opencontainers.image.description="Spring Boot service for the EKS DevSecOps GitOps platform"

# Refresh the affected runtime package; the image scan verifies the installed fix.
RUN apk upgrade --no-cache brotli-libs \
    && addgroup -S app && adduser -S app -G app \
    && mkdir -p /etc/rds-ca \
    && wget -q https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem \
         -O /etc/rds-ca/global-bundle.pem \
    && chmod 444 /etc/rds-ca/global-bundle.pem
WORKDIR /app

COPY --from=build /workspace/target/platform-app.jar /app/platform-app.jar

USER app:app
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=30s --retries=3 \
  CMD wget -q -O- http://127.0.0.1:8080/actuator/health/readiness | grep UP || exit 1

ENTRYPOINT ["java", "-XX:MaxRAMPercentage=75", "-jar", "/app/platform-app.jar"]

