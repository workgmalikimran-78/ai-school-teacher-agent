package com.aischoolteacher.app.client;

import com.aischoolteacher.app.api.dto.GenerateQuestionsRequest;
import com.aischoolteacher.app.api.dto.GenerateQuestionsResponse;
import com.aischoolteacher.app.api.dto.GeneratedQuestion;
import com.aischoolteacher.app.api.dto.RagCitation;
import com.aischoolteacher.app.api.dto.TeacherExplainRequest;
import com.aischoolteacher.app.api.dto.TeacherExplanationResponse;
import com.aischoolteacher.app.exception.AiEngineUnavailableException;
import com.aischoolteacher.app.logging.CorrelationIdFilter;
import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;
import org.slf4j.MDC;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

@Component
public class AiEngineClient {

    private final RestClient aiEngineRestClient;

    public AiEngineClient(RestClient aiEngineRestClient) {
        this.aiEngineRestClient = aiEngineRestClient;
    }

    public AiEngineHealth checkHealth() {
        String correlationId = MDC.get(CorrelationIdFilter.MDC_KEY);
        try {
            return aiEngineRestClient.get()
                    .uri("/health")
                    .header(CorrelationIdFilter.CORRELATION_ID_HEADER, correlationId)
                    .retrieve()
                    .body(AiEngineHealth.class);
        } catch (RestClientException ex) {
            throw new AiEngineUnavailableException("AI engine health check failed", ex);
        }
    }

    public TeacherExplanationResponse explainConcept(TeacherExplainRequest request) {
        String correlationId = MDC.get(CorrelationIdFilter.MDC_KEY);
        try {
            AiEngineTeacherExplanationResponse response = aiEngineRestClient.post()
                    .uri("/api/v1/teacher/explain")
                    .header(CorrelationIdFilter.CORRELATION_ID_HEADER, correlationId)
                    .body(new AiEngineTeacherExplainRequest(request.question(), request.gradeLevel(), request.subject()))
                    .retrieve()
                    .body(AiEngineTeacherExplanationResponse.class);

            List<RagCitation> citations = response.citations() == null
                    ? List.of()
                    : response.citations().stream()
                            .map(c -> new RagCitation(c.documentId(), c.source(), c.chapter(), c.topic(), c.pageNumber()))
                            .toList();

            return new TeacherExplanationResponse(
                    response.explanation(), response.keyPoints(), response.suggestedFollowUp(), citations);
        } catch (RestClientException ex) {
            throw new AiEngineUnavailableException("AI engine explanation request failed", ex);
        }
    }

    public GenerateQuestionsResponse generateQuestions(GenerateQuestionsRequest request) {
        String correlationId = MDC.get(CorrelationIdFilter.MDC_KEY);
        try {
            AiEngineQuizGenerationResponse response = aiEngineRestClient.post()
                    .uri("/api/v1/quiz/generate")
                    .header(CorrelationIdFilter.CORRELATION_ID_HEADER, correlationId)
                    .body(new AiEngineGenerateQuizRequest(
                            request.topic(), request.gradeLevel(), request.subject(), request.questionCount()))
                    .retrieve()
                    .body(AiEngineQuizGenerationResponse.class);

            List<GeneratedQuestion> questions = response.questions().stream()
                    .map(q -> new GeneratedQuestion(q.questionText(), q.options(), q.correctOptionIndex()))
                    .toList();

            return new GenerateQuestionsResponse(response.title(), questions);
        } catch (RestClientException ex) {
            throw new AiEngineUnavailableException("AI engine quiz generation request failed", ex);
        }
    }

    public record AiEngineHealth(String status, String service) {
    }

    private record AiEngineTeacherExplainRequest(
            String question, @JsonProperty("grade_level") String gradeLevel, String subject) {
    }

    private record AiEngineRagCitation(
            @JsonProperty("document_id") String documentId,
            String source,
            String chapter,
            String topic,
            @JsonProperty("page_number") Integer pageNumber) {
    }

    private record AiEngineTeacherExplanationResponse(
            String explanation,
            @JsonProperty("key_points") List<String> keyPoints,
            @JsonProperty("suggested_follow_up") String suggestedFollowUp,
            List<AiEngineRagCitation> citations) {
    }

    private record AiEngineGenerateQuizRequest(
            String topic,
            @JsonProperty("grade_level") String gradeLevel,
            String subject,
            @JsonProperty("question_count") Integer questionCount) {
    }

    private record AiEngineGeneratedQuizQuestion(
            @JsonProperty("question_text") String questionText,
            List<String> options,
            @JsonProperty("correct_option_index") int correctOptionIndex,
            String topic) {
    }

    private record AiEngineQuizGenerationResponse(String title, List<AiEngineGeneratedQuizQuestion> questions) {
    }
}
