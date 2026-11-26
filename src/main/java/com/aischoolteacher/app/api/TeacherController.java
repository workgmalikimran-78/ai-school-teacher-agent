package com.aischoolteacher.app.api;

import com.aischoolteacher.app.api.dto.TeacherExplainRequest;
import com.aischoolteacher.app.api.dto.TeacherExplanationResponse;
import com.aischoolteacher.app.client.AiEngineClient;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/teacher")
public class TeacherController {

    private final AiEngineClient aiEngineClient;

    public TeacherController(AiEngineClient aiEngineClient) {
        this.aiEngineClient = aiEngineClient;
    }

    @PostMapping("/explain")
    public TeacherExplanationResponse explain(@Valid @RequestBody TeacherExplainRequest request) {
        return aiEngineClient.explainConcept(request);
    }
}
