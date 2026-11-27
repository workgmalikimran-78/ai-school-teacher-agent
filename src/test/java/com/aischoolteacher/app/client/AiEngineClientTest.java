package com.aischoolteacher.app.client;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import com.aischoolteacher.app.api.dto.GenerateQuestionsRequest;
import com.aischoolteacher.app.api.dto.GenerateQuestionsResponse;
import com.aischoolteacher.app.api.dto.TeacherExplainRequest;
import com.aischoolteacher.app.api.dto.TeacherExplanationResponse;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

/**
 * Deserializes a *realistic* JSON body from the AI engine (snake_case, exactly as FastAPI/Pydantic would
 * actually serialize it) — not a mocked {@link AiEngineClient}. This is the test that would have caught
 * the real bug found during Phase 5 manual Docker testing: the internal response record had silently
 * drifted out of sync with Python's actual schema (missing `citations`, added in Phase 3) because every
 * prior test either mocked `AiEngineClient` entirely or only ever exercised the non-2xx error path.
 */
class AiEngineClientTest {

    @Test
    void explainConcept_deserializesCitationsFromTheRealAiEngineJsonShape() {
        RestClient.Builder builder = RestClient.builder().baseUrl("http://ai-engine:8000");
        MockRestServiceServer server = MockRestServiceServer.bindTo(builder).build();
        AiEngineClient client = new AiEngineClient(builder.build());

        String responseBody = """
                {
                  "explanation": "A fraction represents a part of a whole.",
                  "key_points": ["Numerator is on top", "Denominator is on the bottom"],
                  "suggested_follow_up": "What fraction of a pizza is one slice out of eight?",
                  "citations": [
                    {
                      "document_id": "doc-1",
                      "source": "Math Grade 5 Textbook",
                      "chapter": "Chapter 3",
                      "topic": "Fractions",
                      "page_number": 42
                    }
                  ]
                }
                """;

        server.expect(requestTo("http://ai-engine:8000/api/v1/teacher/explain"))
                .andExpect(method(HttpMethod.POST))
                .andRespond(withSuccess(responseBody, MediaType.APPLICATION_JSON));

        TeacherExplanationResponse response =
                client.explainConcept(new TeacherExplainRequest("What is a fraction?", "Grade 5", "Math"));

        assertThat(response.explanation()).isEqualTo("A fraction represents a part of a whole.");
        assertThat(response.keyPoints()).hasSize(2);
        assertThat(response.citations()).hasSize(1);
        assertThat(response.citations().get(0).documentId()).isEqualTo("doc-1");
        assertThat(response.citations().get(0).source()).isEqualTo("Math Grade 5 Textbook");
        assertThat(response.citations().get(0).pageNumber()).isEqualTo(42);

        server.verify();
    }

    @Test
    void explainConcept_handlesAbsentCitationsGracefully() {
        RestClient.Builder builder = RestClient.builder().baseUrl("http://ai-engine:8000");
        MockRestServiceServer server = MockRestServiceServer.bindTo(builder).build();
        AiEngineClient client = new AiEngineClient(builder.build());

        String responseBody = """
                {
                  "explanation": "Gravity pulls objects toward each other.",
                  "key_points": ["Bigger objects pull harder"],
                  "suggested_follow_up": null,
                  "citations": []
                }
                """;

        server.expect(requestTo("http://ai-engine:8000/api/v1/teacher/explain"))
                .andExpect(method(HttpMethod.POST))
                .andRespond(withSuccess(responseBody, MediaType.APPLICATION_JSON));

        TeacherExplanationResponse response =
                client.explainConcept(new TeacherExplainRequest("What is gravity?", "Grade 4", "Science"));

        assertThat(response.citations()).isEmpty();
    }

    @Test
    void generateQuestions_deserializesTheRealAiEngineJsonShape() {
        RestClient.Builder builder = RestClient.builder().baseUrl("http://ai-engine:8000");
        MockRestServiceServer server = MockRestServiceServer.bindTo(builder).build();
        AiEngineClient client = new AiEngineClient(builder.build());

        String responseBody = """
                {
                  "title": "Fractions Quiz",
                  "questions": [
                    {
                      "question_text": "What is 1/2 + 1/2?",
                      "options": ["1", "2", "1/4"],
                      "correct_option_index": 0,
                      "topic": "Fractions"
                    }
                  ]
                }
                """;

        server.expect(requestTo("http://ai-engine:8000/api/v1/quiz/generate"))
                .andExpect(method(HttpMethod.POST))
                .andRespond(withSuccess(responseBody, MediaType.APPLICATION_JSON));

        GenerateQuestionsResponse response =
                client.generateQuestions(new GenerateQuestionsRequest("fractions", "Grade 5", "Math", 5));

        assertThat(response.suggestedTitle()).isEqualTo("Fractions Quiz");
        assertThat(response.questions()).hasSize(1);
        assertThat(response.questions().get(0).questionText()).isEqualTo("What is 1/2 + 1/2?");
        assertThat(response.questions().get(0).options()).containsExactly("1", "2", "1/4");
        assertThat(response.questions().get(0).correctOptionIndex()).isZero();

        server.verify();
    }
}
