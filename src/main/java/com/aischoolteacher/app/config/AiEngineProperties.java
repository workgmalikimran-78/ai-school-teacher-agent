package com.aischoolteacher.app.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "ai-engine")
public record AiEngineProperties(String baseUrl, int connectTimeoutMs, int readTimeoutMs) {

    public AiEngineProperties {
        if (baseUrl == null || baseUrl.isBlank()) {
            baseUrl = "http://localhost:8000";
        }
        if (connectTimeoutMs <= 0) {
            connectTimeoutMs = 2000;
        }
        if (readTimeoutMs <= 0) {
            readTimeoutMs = 60000;
        }
    }
}
