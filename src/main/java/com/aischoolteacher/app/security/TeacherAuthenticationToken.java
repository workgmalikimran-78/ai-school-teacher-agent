package com.aischoolteacher.app.security;

import java.util.List;
import java.util.UUID;
import org.springframework.security.authentication.AbstractAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;

public class TeacherAuthenticationToken extends AbstractAuthenticationToken {

    private final UUID teacherId;

    public TeacherAuthenticationToken(UUID teacherId) {
        super(List.of(new SimpleGrantedAuthority("ROLE_TEACHER")));
        this.teacherId = teacherId;
        setAuthenticated(true);
    }

    @Override
    public Object getCredentials() {
        return null;
    }

    @Override
    public Object getPrincipal() {
        return teacherId;
    }

    public UUID getTeacherId() {
        return teacherId;
    }
}
