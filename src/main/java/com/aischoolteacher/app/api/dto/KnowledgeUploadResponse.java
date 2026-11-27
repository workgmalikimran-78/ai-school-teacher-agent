package com.aischoolteacher.app.api.dto;

public record KnowledgeUploadResponse(
        String documentId, String filename, int chunkCount, String subject, String gradeLevel) {
}
