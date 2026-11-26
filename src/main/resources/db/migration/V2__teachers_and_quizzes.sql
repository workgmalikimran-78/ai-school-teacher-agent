CREATE TABLE teachers (
    id UUID PRIMARY KEY,
    full_name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE quizzes (
    id UUID PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    subject VARCHAR(255) NOT NULL,
    grade_level VARCHAR(20) NOT NULL,
    description TEXT,
    teacher_id UUID NOT NULL REFERENCES teachers (id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_quizzes_teacher_id ON quizzes (teacher_id);

CREATE TABLE quiz_questions (
    id UUID PRIMARY KEY,
    quiz_id UUID NOT NULL REFERENCES quizzes (id) ON DELETE CASCADE,
    question_text TEXT NOT NULL,
    correct_option_index INT NOT NULL,
    order_index INT NOT NULL
);

CREATE INDEX idx_quiz_questions_quiz_id ON quiz_questions (quiz_id);

CREATE TABLE quiz_question_options (
    quiz_question_id UUID NOT NULL REFERENCES quiz_questions (id) ON DELETE CASCADE,
    option_order INT NOT NULL,
    option_text TEXT NOT NULL,
    PRIMARY KEY (quiz_question_id, option_order)
);
