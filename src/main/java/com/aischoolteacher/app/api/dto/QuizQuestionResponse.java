package com.aischoolteacher.app.api.dto;

import java.util.List;
import java.util.UUID;

public record QuizQuestionResponse(UUID id, String questionText, List<String> options, int correctOptionIndex) {
}
