package com.aischoolteacher.app.api.dto;

import java.util.List;

/**
 * A single AI-generated question, not yet persisted — shaped identically to {@link QuizQuestionRequest} so
 * the frontend can drop these straight into the same editable question list a teacher fills in by hand.
 */
public record GeneratedQuestion(String questionText, List<String> options, int correctOptionIndex) {
}
