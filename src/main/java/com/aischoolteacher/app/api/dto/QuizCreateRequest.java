package com.aischoolteacher.app.api.dto;

import com.aischoolteacher.app.domain.GradeLevel;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import java.util.List;

public record QuizCreateRequest(
        @NotBlank(message = "Title is required") String title,
        @NotBlank(message = "Subject is required") String subject,
        @NotNull(message = "Grade level is required") GradeLevel gradeLevel,
        String description,
        @NotEmpty(message = "At least one question is required") List<@Valid QuizQuestionRequest> questions) {
}
