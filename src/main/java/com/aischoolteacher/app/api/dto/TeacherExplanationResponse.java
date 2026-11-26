package com.aischoolteacher.app.api.dto;

import java.util.List;

public record TeacherExplanationResponse(
        String explanation, List<String> keyPoints, String suggestedFollowUp, List<RagCitation> citations) {
}
