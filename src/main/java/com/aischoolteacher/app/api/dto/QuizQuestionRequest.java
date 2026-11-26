package com.aischoolteacher.app.api.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.PositiveOrZero;
import jakarta.validation.constraints.Size;
import java.util.List;

public record QuizQuestionRequest(
        @NotBlank(message = "Question text is required") String questionText,
        @Size(min = 2, message = "A question needs at least 2 options") List<@NotBlank String> options,
        @NotNull @PositiveOrZero(message = "correctOptionIndex must be a valid option index") Integer correctOptionIndex) {
}
