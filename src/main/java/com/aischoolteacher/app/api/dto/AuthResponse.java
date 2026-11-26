package com.aischoolteacher.app.api.dto;

import java.util.UUID;

public record AuthResponse(String token, UUID teacherId, String fullName, String email) {
}
