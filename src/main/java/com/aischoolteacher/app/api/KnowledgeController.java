package com.aischoolteacher.app.api;

import com.aischoolteacher.app.api.dto.KnowledgeUploadResponse;
import com.aischoolteacher.app.client.AiEngineClient;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

@RestController
@RequestMapping("/api/v1/knowledge")
public class KnowledgeController {

    private final AiEngineClient aiEngineClient;

    public KnowledgeController(AiEngineClient aiEngineClient) {
        this.aiEngineClient = aiEngineClient;
    }

    @PostMapping("/upload")
    public KnowledgeUploadResponse upload(
            @RequestParam MultipartFile file,
            @RequestParam String subject,
            @RequestParam String gradeLevel,
            @RequestParam(required = false) String chapter,
            @RequestParam(required = false) String topic,
            @RequestParam(required = false) String curriculum,
            @RequestParam(required = false) String source) {
        return aiEngineClient.uploadDocument(file, subject, gradeLevel, chapter, topic, curriculum, source);
    }
}
