package com.aischoolteacher.app.api;

import com.aischoolteacher.app.api.dto.GenerateQuestionsRequest;
import com.aischoolteacher.app.api.dto.GenerateQuestionsResponse;
import com.aischoolteacher.app.api.dto.QuizCreateRequest;
import com.aischoolteacher.app.api.dto.QuizResponse;
import com.aischoolteacher.app.api.dto.QuizSummaryResponse;
import com.aischoolteacher.app.application.service.QuizService;
import com.aischoolteacher.app.client.AiEngineClient;
import com.aischoolteacher.app.domain.GradeLevel;
import jakarta.validation.Valid;
import java.util.List;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/quizzes")
public class QuizController {

    private final QuizService quizService;
    private final AiEngineClient aiEngineClient;

    public QuizController(QuizService quizService, AiEngineClient aiEngineClient) {
        this.quizService = quizService;
        this.aiEngineClient = aiEngineClient;
    }

    @PostMapping("/generate-questions")
    public GenerateQuestionsResponse generateQuestions(@Valid @RequestBody GenerateQuestionsRequest request) {
        return aiEngineClient.generateQuestions(request);
    }

    @PostMapping
    public ResponseEntity<QuizResponse> createQuiz(
            @AuthenticationPrincipal UUID teacherId, @Valid @RequestBody QuizCreateRequest request) {
        return ResponseEntity.status(HttpStatus.CREATED).body(quizService.createQuiz(teacherId, request));
    }

    @GetMapping
    public List<QuizSummaryResponse> listQuizzes(
            @AuthenticationPrincipal UUID teacherId, @RequestParam(required = false) GradeLevel gradeLevel) {
        return quizService.listQuizzes(teacherId, gradeLevel);
    }

    @GetMapping("/{quizId}")
    public QuizResponse getQuiz(@AuthenticationPrincipal UUID teacherId, @PathVariable UUID quizId) {
        return quizService.getQuiz(teacherId, quizId);
    }

    @PutMapping("/{quizId}")
    public QuizResponse updateQuiz(
            @AuthenticationPrincipal UUID teacherId,
            @PathVariable UUID quizId,
            @Valid @RequestBody QuizCreateRequest request) {
        return quizService.updateQuiz(teacherId, quizId, request);
    }

    @DeleteMapping("/{quizId}")
    public ResponseEntity<Void> deleteQuiz(@AuthenticationPrincipal UUID teacherId, @PathVariable UUID quizId) {
        quizService.deleteQuiz(teacherId, quizId);
        return ResponseEntity.noContent().build();
    }
}
