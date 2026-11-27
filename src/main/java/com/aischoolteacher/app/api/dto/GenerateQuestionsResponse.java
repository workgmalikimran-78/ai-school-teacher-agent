package com.aischoolteacher.app.api.dto;

import java.util.List;

public record GenerateQuestionsResponse(String suggestedTitle, List<GeneratedQuestion> questions) {
}
