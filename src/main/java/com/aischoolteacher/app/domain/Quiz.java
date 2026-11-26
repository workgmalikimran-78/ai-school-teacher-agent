package com.aischoolteacher.app.domain;

import jakarta.persistence.CascadeType;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.FetchType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.OneToMany;
import jakarta.persistence.OrderBy;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

@Entity
@Table(name = "quizzes")
public class Quiz {

    @Id
    private UUID id;

    @Column(nullable = false)
    private String title;

    @Column(nullable = false)
    private String subject;

    @Enumerated(EnumType.STRING)
    @Column(name = "grade_level", nullable = false)
    private GradeLevel gradeLevel;

    @Column
    private String description;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "teacher_id", nullable = false)
    private Teacher teacher;

    @Column(nullable = false)
    private Instant createdAt;

    @Column(nullable = false)
    private Instant updatedAt;

    @OneToMany(mappedBy = "quiz", cascade = CascadeType.ALL, orphanRemoval = true, fetch = FetchType.EAGER)
    @OrderBy("orderIndex ASC")
    private List<QuizQuestion> questions = new ArrayList<>();

    protected Quiz() {
    }

    public Quiz(String title, String subject, GradeLevel gradeLevel, String description, Teacher teacher) {
        this.id = UUID.randomUUID();
        this.title = title;
        this.subject = subject;
        this.gradeLevel = gradeLevel;
        this.description = description;
        this.teacher = teacher;
        this.createdAt = Instant.now();
        this.updatedAt = this.createdAt;
    }

    public void addQuestion(QuizQuestion question) {
        question.assignTo(this, questions.size());
        questions.add(question);
    }

    public void replaceQuestions(List<QuizQuestion> newQuestions) {
        questions.clear();
        for (QuizQuestion question : newQuestions) {
            addQuestion(question);
        }
    }

    public void update(String title, String subject, GradeLevel gradeLevel, String description) {
        this.title = title;
        this.subject = subject;
        this.gradeLevel = gradeLevel;
        this.description = description;
        this.updatedAt = Instant.now();
    }

    public UUID getId() {
        return id;
    }

    public String getTitle() {
        return title;
    }

    public String getSubject() {
        return subject;
    }

    public GradeLevel getGradeLevel() {
        return gradeLevel;
    }

    public String getDescription() {
        return description;
    }

    public Teacher getTeacher() {
        return teacher;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }

    public Instant getUpdatedAt() {
        return updatedAt;
    }

    public List<QuizQuestion> getQuestions() {
        return questions;
    }
}
