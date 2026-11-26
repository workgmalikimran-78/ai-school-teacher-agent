package com.aischoolteacher.app.api.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record TeacherExplainRequest(
        @NotBlank(message = "Question is required") @Size(max = 2000) String question,
        @NotBlank(message = "Grade level is required") @Size(max = 50) String gradeLevel,
        @Size(max = 100) String subject) {
}
