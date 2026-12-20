import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path


# Theresa Lee
# CIS261
# WK10 VIBE Coding

DATA_FILE = Path("student_grades.txt")


@dataclass
class Student:
    name: str
    student_id: str
    test_scores: tuple[float, float, float]
    average: float = field(init=False)
    grade: str = field(init=False)

    def __post_init__(self) -> None:
        if "|" in self.name or "|" in self.student_id:
            raise ValueError("student names and IDs cannot contain '|'.")
        if len(self.test_scores) != 3:
            raise ValueError("a student must have exactly three test scores")
        self.average = calculate_average(*self.test_scores)
        self.grade = calculate_grade(self.average)


def calculate_average(test_1: float, test_2: float, test_3: float) -> float:
    """Return the average of three test scores."""
    return (test_1 + test_2 + test_3) / 3


def calculate_grade(average: float) -> str:
    """Convert a numeric average to a letter grade."""
    if average >= 90:
        return "A"
    if average >= 80:
        return "B"
    if average >= 70:
        return "C"
    if average >= 60:
        return "D"
    return "F"


def get_test_scores() -> tuple[float, float, float]:
    """Prompt for three test scores between 0 and 100."""
    scores = []
    for number in range(1, 4):
        while True:
            try:
                score = float(input(f"Enter test score {number} (0-100): "))
                if 0 <= score <= 100:
                    scores.append(score)
                    break
                print("Scores must be between 0 and 100.")
            except ValueError:
                print("Please enter a valid number.")
    return scores[0], scores[1], scores[2]


def get_student_id(students: list[Student]) -> str:
    """Prompt for a nonblank student ID that is not already in use."""
    while True:
        student_id = input("Enter student ID: ").strip()
        if not student_id:
            print("Student ID cannot be blank.")
        elif "|" in student_id:
            print("Student ID cannot contain '|'.")
        elif any(student.student_id == student_id for student in students):
            print("That student ID is already in use.")
        else:
            return student_id


def add_student(students: list[Student]) -> None:
    """Collect and save a student's record."""
    while True:
        name = input("Enter student name: ").strip()
        if name and "|" not in name:
            break
        print("Student name cannot be blank or contain '|'.")

    student_id = get_student_id(students)
    students.append(Student(name, student_id, get_test_scores()))
    print(f"Record added for {name}.")


def load_students(file_path: Path = DATA_FILE) -> list[Student]:
    """Load pipe-delimited records, or migrate records from the earlier JSON format."""
    if not file_path.exists():
        return []

    content = file_path.read_text(encoding="utf-8")
    students = []
    student_ids = set()

    def add_record(
        name: object,
        student_id: object,
        scores: tuple[object, ...],
        label: str,
    ) -> Student:
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"{label} has an invalid student name")
        if not isinstance(student_id, str) or not student_id.strip():
            raise ValueError(f"{label} has an invalid student ID")
        if "|" in name or "|" in student_id:
            raise ValueError(f"{label} contains an unsupported '|' character")
        if student_id in student_ids:
            raise ValueError(f"student ID {student_id!r} appears more than once")
        if len(scores) != 3:
            raise ValueError(f"{label} must contain exactly three test scores")

        validated_scores = []
        for field_name, score in zip(("test 1", "test 2", "test 3"), scores):
            if (
                isinstance(score, bool)
                or not isinstance(score, (int, float))
                or not 0 <= score <= 100
            ):
                raise ValueError(f"{label} has an invalid {field_name} score")
            validated_scores.append(float(score))

        student_ids.add(student_id)
        student = Student(name, student_id, tuple(validated_scores))
        students.append(student)
        return student

    if content.lstrip().startswith("["):
        records = json.loads(content)
        if not isinstance(records, list):
            raise ValueError("the JSON file must contain a list of student records")
        for number, record in enumerate(records, start=1):
            if not isinstance(record, dict):
                raise ValueError(f"record {number} must be an object")
            add_record(
                record.get("name"),
                record.get("student_id"),
                tuple(record.get(field) for field in ("test_1", "test_2", "test_3")),
                f"record {number}",
            )
        return students

    for line_number, line in enumerate(content.splitlines(), start=1):
        if not line:
            continue
        fields = line.split("|")
        if len(fields) != 7:
            raise ValueError(f"line {line_number} must contain seven pipe-delimited fields")
        name, student_id, *values = fields
        try:
            scores = tuple(float(value) for value in values[:3])
            saved_average = float(values[3])
        except ValueError as error:
            raise ValueError(f"line {line_number} contains a nonnumeric score") from error
        student = add_record(name, student_id, scores, f"line {line_number}")
        if f"{saved_average:.2f}" != f"{student.average:.2f}":
            raise ValueError(f"line {line_number} has an incorrect average")
        if values[4] != student.grade:
            raise ValueError(f"line {line_number} has an incorrect letter grade")
    return students


def save_students(students: list[Student], file_path: Path = DATA_FILE) -> None:
    """Save student records as pipe-delimited lines."""
    try:
        with file_path.open("w", encoding="utf-8") as data_file:
            for student in students:
                values = (
                    student.name,
                    student.student_id,
                    *(f"{score:.2f}" for score in student.test_scores),
                    f"{student.average:.2f}",
                    student.grade,
                )
                data_file.write("|".join(values) + "\n")
    except OSError as error:
        print(f"Could not save student records to {file_path}: {error}")
    else:
        print(f"Student records saved to {file_path}.")


def display_students(students: list[Student]) -> None:
    """Display all student records in a formatted table."""
    if not students:
        print("No student records found.")
        return

    headers = ("Name", "Student ID", "Test 1", "Test 2", "Test 3", "Average", "Grade")
    rows = [
        (
            student.name,
            student.student_id,
            f"{student.test_scores[0]:.2f}",
            f"{student.test_scores[1]:.2f}",
            f"{student.test_scores[2]:.2f}",
            f"{student.average:.2f}",
            student.grade,
        )
        for student in students
    ]
    widths = [
        max(len(headers[column]), *(len(row[column]) for row in rows))
        for column in range(len(headers))
    ]
    divider = "-+-".join("-" * width for width in widths)
    print("\nStudent Records")
    print(" | ".join(header.ljust(widths[i]) for i, header in enumerate(headers)))
    print(divider)
    for row in rows:
        print(" | ".join(value.ljust(widths[i]) for i, value in enumerate(row)))


def display_class_statistics(students: list[Student]) -> None:
    """Display the highest, lowest, and overall class average."""
    if not students:
        print("No student records available for class statistics.")
        return

    highest = max(students, key=lambda student: student.average)
    lowest = min(students, key=lambda student: student.average)
    class_average = sum(student.average for student in students) / len(students)
    print(
        f"Highest average: {highest.average:.2f} "
        f"({highest.name}, ID: {highest.student_id})"
    )
    print(
        f"Lowest average: {lowest.average:.2f} "
        f"({lowest.name}, ID: {lowest.student_id})"
    )
    print(f"Class average: {class_average:.2f}")


def search_students(students: list[Student]) -> None:
    """Find students whose names contain a case-insensitive query."""
    query = input("Enter a name to search for: ").strip().casefold()
    if not query:
        print("Search name cannot be blank.")
        return

    matches = [student for student in students if query in student.name.casefold()]
    if not matches:
        print("No matching students found.")
        return
    display_students(matches)


def get_menu_choice() -> str:
    """Read one menu key so Escape can exit without pressing Enter."""
    prompt = "Choose an option (1-5, or press ESC to exit): "
    if not sys.stdin.isatty():
        return input(prompt).strip()

    sys.stdout.write(prompt)
    sys.stdout.flush()
    try:
        if os.name == "nt":
            import msvcrt

            choice = msvcrt.getwch()
            if choice in ("\x00", "\xe0"):
                msvcrt.getwch()
        else:
            import termios
            import tty

            file_descriptor = sys.stdin.fileno()
            terminal_settings = termios.tcgetattr(file_descriptor)
            try:
                tty.setraw(file_descriptor)
                choice = sys.stdin.read(1)
            finally:
                termios.tcsetattr(
                    file_descriptor, termios.TCSADRAIN, terminal_settings
                )
    except (OSError, ValueError):
        return input().strip()

    sys.stdout.write("\n")
    return choice.strip()


def main():
    try:
        students = load_students()
    except (OSError, ValueError) as error:
        print(f"Could not load student records from {DATA_FILE}: {error}")
        return

    while True:
        print("\nStudent Record Manager")
        print("1. Add a student")
        print("2. Display all student records")
        print("3. Display class statistics")
        print("4. Search by student name")
        print("5. Save student records")
        choice = get_menu_choice()
        if choice == "\x1b":
            save_students(students)
            print("Goodbye.")
            break
        if choice == "1":
            add_student(students)
            save_students(students)
        elif choice == "2":
            display_students(students)
        elif choice == "3":
            display_class_statistics(students)
        elif choice == "4":
            search_students(students)
        elif choice == "5":
            save_students(students)
        else:
            print("Please choose an option from 1 to 5, or press ESC to exit.")


if __name__ == "__main__":
    main()
