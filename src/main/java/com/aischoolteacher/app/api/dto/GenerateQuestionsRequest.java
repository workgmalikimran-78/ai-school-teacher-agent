package com.aischoolteacher.app.api.dto;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

public record GenerateQuestionsRequest(
        @NotBlank(message = "Topic is required") @Size(max = 200) String topic,
        @NotBlank(message = "Grade level is required") @Size(max = 50) String gradeLevel,
        @Size(max = 100) String subject,
        @NotNull @Min(value = 1, message = "At least 1 question is required")
                @Max(value = 20, message = "At most 20 questions can be generated at once") Integer questionCount) {
}
