package com.aischoolteacher.app.api;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.ArgumentMatchers.isNull;
import static org.mockito.Mockito.when;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.authentication;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.aischoolteacher.app.api.dto.KnowledgeUploadResponse;
import com.aischoolteacher.app.client.AiEngineClient;
import com.aischoolteacher.app.security.TeacherAuthenticationToken;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.test.web.servlet.MockMvc;

@WebMvcTest(KnowledgeController.class)
class KnowledgeControllerTest {

    private static final UUID TEACHER_ID = UUID.randomUUID();

    @Autowired
    private MockMvc mockMvc;

    @MockBean
    private AiEngineClient aiEngineClient;

    @Test
    void upload_returnsAiEngineResponse() throws Exception {
        when(aiEngineClient.uploadDocument(any(), eq("Math"), eq("Grade 5"), isNull(), isNull(), isNull(), isNull()))
                .thenReturn(new KnowledgeUploadResponse("doc-1", "fractions.txt", 3, "Math", "Grade 5"));

        MockMultipartFile file =
                new MockMultipartFile("file", "fractions.txt", "text/plain", "A fraction is...".getBytes());

        mockMvc.perform(multipart("/api/v1/knowledge/upload")
                        .file(file)
                        .param("subject", "Math")
                        .param("gradeLevel", "Grade 5")
                        .with(authentication(new TeacherAuthenticationToken(TEACHER_ID)))
                        .with(csrf()))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.documentId").value("doc-1"))
                .andExpect(jsonPath("$.chunkCount").value(3));
    }

    @Test
    void upload_withoutAuthentication_isRejected() throws Exception {
        MockMultipartFile file =
                new MockMultipartFile("file", "fractions.txt", "text/plain", "A fraction is...".getBytes());

        mockMvc.perform(multipart("/api/v1/knowledge/upload")
                        .file(file)
                        .param("subject", "Math")
                        .param("gradeLevel", "Grade 5")
                        .with(csrf()))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void upload_rejectsMissingSubject() throws Exception {
        MockMultipartFile file =
                new MockMultipartFile("file", "fractions.txt", "text/plain", "A fraction is...".getBytes());

        mockMvc.perform(multipart("/api/v1/knowledge/upload")
                        .file(file)
                        .param("gradeLevel", "Grade 5")
                        .with(authentication(new TeacherAuthenticationToken(TEACHER_ID)))
                        .with(csrf()))
                .andExpect(status().isBadRequest());
    }
}
