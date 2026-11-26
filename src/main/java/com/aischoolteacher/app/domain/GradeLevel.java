package com.aischoolteacher.app.domain;

import com.fasterxml.jackson.annotation.JsonCreator;
import com.fasterxml.jackson.annotation.JsonValue;

public enum GradeLevel {
    GRADE_1("Grade 1"),
    GRADE_2("Grade 2"),
    GRADE_3("Grade 3"),
    GRADE_4("Grade 4"),
    GRADE_5("Grade 5"),
    GRADE_6("Grade 6"),
    GRADE_7("Grade 7"),
    GRADE_8("Grade 8"),
    GRADE_9("Grade 9"),
    GRADE_10("Grade 10"),
    GRADE_11("Grade 11"),
    GRADE_12("Grade 12");

    private final String label;

    GradeLevel(String label) {
        this.label = label;
    }

    @JsonValue
    public String getLabel() {
        return label;
    }

    @JsonCreator
    public static GradeLevel fromLabel(String value) {
        for (GradeLevel gradeLevel : values()) {
            if (gradeLevel.label.equalsIgnoreCase(value) || gradeLevel.name().equalsIgnoreCase(value)) {
                return gradeLevel;
            }
        }
        throw new IllegalArgumentException("Unknown grade level: " + value);
    }
}
