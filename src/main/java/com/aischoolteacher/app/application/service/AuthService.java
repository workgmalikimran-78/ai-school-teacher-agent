package com.aischoolteacher.app.application.service;

import com.aischoolteacher.app.api.dto.AuthResponse;
import com.aischoolteacher.app.api.dto.LoginRequest;
import com.aischoolteacher.app.api.dto.RegisterRequest;
import com.aischoolteacher.app.domain.Teacher;
import com.aischoolteacher.app.exception.DuplicateEmailException;
import com.aischoolteacher.app.exception.InvalidCredentialsException;
import com.aischoolteacher.app.repository.TeacherRepository;
import com.aischoolteacher.app.security.JwtService;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class AuthService {

    private final TeacherRepository teacherRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;

    public AuthService(TeacherRepository teacherRepository, PasswordEncoder passwordEncoder, JwtService jwtService) {
        this.teacherRepository = teacherRepository;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
    }

    @Transactional
    public AuthResponse register(RegisterRequest request) {
        String normalizedEmail = request.email().trim().toLowerCase();
        if (teacherRepository.existsByEmail(normalizedEmail)) {
            throw new DuplicateEmailException(normalizedEmail);
        }

        Teacher teacher = new Teacher(
                request.fullName().trim(), normalizedEmail, passwordEncoder.encode(request.password()));
        teacherRepository.save(teacher);

        String token = jwtService.generateToken(teacher.getId(), teacher.getEmail());
        return new AuthResponse(token, teacher.getId(), teacher.getFullName(), teacher.getEmail());
    }

    @Transactional(readOnly = true)
    public AuthResponse login(LoginRequest request) {
        String normalizedEmail = request.email().trim().toLowerCase();
        Teacher teacher = teacherRepository.findByEmail(normalizedEmail)
                .orElseThrow(InvalidCredentialsException::new);

        if (!passwordEncoder.matches(request.password(), teacher.getPasswordHash())) {
            throw new InvalidCredentialsException();
        }

        String token = jwtService.generateToken(teacher.getId(), teacher.getEmail());
        return new AuthResponse(token, teacher.getId(), teacher.getFullName(), teacher.getEmail());
    }
}
