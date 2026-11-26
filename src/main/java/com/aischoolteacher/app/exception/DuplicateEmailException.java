package com.aischoolteacher.app.exception;

import org.springframework.http.HttpStatus;

public class DuplicateEmailException extends AppException {

    public DuplicateEmailException(String email) {
        super(HttpStatus.CONFLICT, "EMAIL_ALREADY_REGISTERED", "An account with email '" + email + "' already exists");
    }
}
