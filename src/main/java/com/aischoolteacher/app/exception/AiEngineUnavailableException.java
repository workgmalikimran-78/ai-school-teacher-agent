package com.aischoolteacher.app.exception;

import org.springframework.http.HttpStatus;

public class AiEngineUnavailableException extends AppException {

    public AiEngineUnavailableException(String message, Throwable cause) {
        super(HttpStatus.SERVICE_UNAVAILABLE, "AI_ENGINE_UNAVAILABLE", message);
        if (cause != null) {
            initCause(cause);
        }
    }
}
