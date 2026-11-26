package com.aischoolteacher.app.security;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "security.jwt")
public record JwtProperties(String secret, long expirationMinutes) {

    public JwtProperties {
        if (secret == null || secret.length() < 32) {
            throw new IllegalStateException(
                    "security.jwt.secret must be configured and at least 32 characters long");
        }
        if (expirationMinutes <= 0) {
            expirationMinutes = 120;
        }
    }
}
