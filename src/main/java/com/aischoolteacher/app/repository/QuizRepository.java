package com.aischoolteacher.app.repository;

import com.aischoolteacher.app.domain.GradeLevel;
import com.aischoolteacher.app.domain.Quiz;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface QuizRepository extends JpaRepository<Quiz, UUID> {

    List<Quiz> findByTeacherIdOrderByCreatedAtDesc(UUID teacherId);

    List<Quiz> findByTeacherIdAndGradeLevelOrderByCreatedAtDesc(UUID teacherId, GradeLevel gradeLevel);

    Optional<Quiz> findByIdAndTeacherId(UUID id, UUID teacherId);
}
