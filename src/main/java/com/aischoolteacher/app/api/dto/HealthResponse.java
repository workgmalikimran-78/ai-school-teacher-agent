package com.aischoolteacher.app.api.dto;

import java.time.Instant;

public record HealthResponse(String status, String service, Instant timestamp) {

    public static HealthResponse ok(String service) {
        return new HealthResponse("ok", service, Instant.now());
    }
}
