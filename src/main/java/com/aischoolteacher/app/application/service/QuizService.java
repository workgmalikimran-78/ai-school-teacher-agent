package com.aischoolteacher.app.application.service;

import com.aischoolteacher.app.api.dto.QuizCreateRequest;
import com.aischoolteacher.app.api.dto.QuizQuestionRequest;
import com.aischoolteacher.app.api.dto.QuizQuestionResponse;
import com.aischoolteacher.app.api.dto.QuizResponse;
import com.aischoolteacher.app.api.dto.QuizSummaryResponse;
import com.aischoolteacher.app.domain.GradeLevel;
import com.aischoolteacher.app.domain.Quiz;
import com.aischoolteacher.app.domain.QuizQuestion;
import com.aischoolteacher.app.domain.Teacher;
import com.aischoolteacher.app.exception.AppException;
import com.aischoolteacher.app.exception.ResourceNotFoundException;
import com.aischoolteacher.app.repository.QuizRepository;
import com.aischoolteacher.app.repository.TeacherRepository;
import java.util.List;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class QuizService {

    private final QuizRepository quizRepository;
    private final TeacherRepository teacherRepository;

    public QuizService(QuizRepository quizRepository, TeacherRepository teacherRepository) {
        this.quizRepository = quizRepository;
        this.teacherRepository = teacherRepository;
    }

    @Transactional
    public QuizResponse createQuiz(UUID teacherId, QuizCreateRequest request) {
        Teacher teacher = teacherRepository.findById(teacherId)
                .orElseThrow(() -> new ResourceNotFoundException("Teacher not found"));

        Quiz quiz = new Quiz(request.title(), request.subject(), request.gradeLevel(), request.description(), teacher);
        quiz.replaceQuestions(toQuestions(request.questions()));

        quizRepository.save(quiz);
        return toResponse(quiz);
    }

    @Transactional(readOnly = true)
    public List<QuizSummaryResponse> listQuizzes(UUID teacherId, GradeLevel gradeLevelFilter) {
        List<Quiz> quizzes = gradeLevelFilter == null
                ? quizRepository.findByTeacherIdOrderByCreatedAtDesc(teacherId)
                : quizRepository.findByTeacherIdAndGradeLevelOrderByCreatedAtDesc(teacherId, gradeLevelFilter);

        return quizzes.stream().map(this::toSummary).toList();
    }

    @Transactional(readOnly = true)
    public QuizResponse getQuiz(UUID teacherId, UUID quizId) {
        return toResponse(findOwnedQuiz(teacherId, quizId));
    }

    @Transactional
    public QuizResponse updateQuiz(UUID teacherId, UUID quizId, QuizCreateRequest request) {
        Quiz quiz = findOwnedQuiz(teacherId, quizId);
        quiz.update(request.title(), request.subject(), request.gradeLevel(), request.description());
        quiz.replaceQuestions(toQuestions(request.questions()));
        return toResponse(quiz);
    }

    @Transactional
    public void deleteQuiz(UUID teacherId, UUID quizId) {
        Quiz quiz = findOwnedQuiz(teacherId, quizId);
        quizRepository.delete(quiz);
    }

    private Quiz findOwnedQuiz(UUID teacherId, UUID quizId) {
        return quizRepository.findByIdAndTeacherId(quizId, teacherId)
                .orElseThrow(() -> new ResourceNotFoundException("Quiz not found"));
    }

    private List<QuizQuestion> toQuestions(List<QuizQuestionRequest> requests) {
        return requests.stream().map(this::toQuestion).toList();
    }

    private QuizQuestion toQuestion(QuizQuestionRequest request) {
        if (request.correctOptionIndex() >= request.options().size()) {
            throw new AppException(
                    HttpStatus.BAD_REQUEST,
                    "INVALID_CORRECT_OPTION_INDEX",
                    "correctOptionIndex must refer to one of the provided options");
        }
        return new QuizQuestion(request.questionText(), request.options(), request.correctOptionIndex());
    }

    private QuizResponse toResponse(Quiz quiz) {
        List<QuizQuestionResponse> questions = quiz.getQuestions().stream()
                .map(q -> new QuizQuestionResponse(q.getId(), q.getQuestionText(), q.getOptions(), q.getCorrectOptionIndex()))
                .toList();

        return new QuizResponse(
                quiz.getId(),
                quiz.getTitle(),
                quiz.getSubject(),
                quiz.getGradeLevel(),
                quiz.getDescription(),
                quiz.getCreatedAt(),
                quiz.getUpdatedAt(),
                questions);
    }

    private QuizSummaryResponse toSummary(Quiz quiz) {
        return new QuizSummaryResponse(
                quiz.getId(),
                quiz.getTitle(),
                quiz.getSubject(),
                quiz.getGradeLevel(),
                quiz.getQuestions().size(),
                quiz.getCreatedAt());
    }
}
