"""Structured SAMPLE project dataset for the recommendation engine.

IMPORTANT: This is a small, hand-curated sample catalog used to develop
and test the recommender. It is NOT live data and must always be labelled
as sample data in API responses and in the UI. A real catalog (database,
`datasets/`) will replace it in a later phase without changing the
recommender code.
"""

SAMPLE_DATASET_NOTICE = (
    "Sample data: recommendations are computed from a small built-in "
    "sample project catalog for demonstration and testing only."
)

# Each project: title, category, difficulty, required_skills (canonical
# lowercase tokens used for skill matching), technologies (display names),
# description (returned to the student and used as TF-IDF document text).
SAMPLE_PROJECTS: list[dict] = [
    {
        "title": "House Price Predictor",
        "category": "Machine Learning",
        "difficulty": "Beginner",
        "required_skills": ["python", "pandas", "numpy"],
        "technologies": ["Python", "Pandas", "Scikit-learn"],
        "description": "Predict house prices from a housing dataset using linear regression, with data cleaning and evaluation charts.",
    },
    {
        "title": "Student Marks Predictor",
        "category": "Machine Learning",
        "difficulty": "Beginner",
        "required_skills": ["python", "pandas"],
        "technologies": ["Python", "Pandas", "Scikit-learn"],
        "description": "Use study hours and attendance data to predict student exam marks and surface simple insights.",
    },
    {
        "title": "Spam Email Classifier",
        "category": "Machine Learning",
        "difficulty": "Intermediate",
        "required_skills": ["python", "nlp", "scikit-learn"],
        "technologies": ["Python", "Scikit-learn", "NLTK"],
        "description": "Classify emails as spam or ham using text preprocessing, TF-IDF features and a Naive Bayes model.",
    },
    {
        "title": "Movie Recommendation System",
        "category": "Machine Learning",
        "difficulty": "Intermediate",
        "required_skills": ["python", "pandas", "numpy"],
        "technologies": ["Python", "Pandas", "Scikit-learn"],
        "description": "Recommend movies similar to a chosen title using cosine similarity over movie metadata.",
    },
    {
        "title": "Handwritten Digit Recognizer",
        "category": "Artificial Intelligence",
        "difficulty": "Beginner",
        "required_skills": ["python", "numpy"],
        "technologies": ["Python", "Scikit-learn", "NumPy"],
        "description": "Train a classifier on handwritten digits and predict new images with accuracy metrics.",
    },
    {
        "title": "Plant Disease Identifier",
        "category": "Artificial Intelligence",
        "difficulty": "Intermediate",
        "required_skills": ["python", "deep-learning"],
        "technologies": ["Python", "TensorFlow", "Keras"],
        "description": "Classify plant leaf images into healthy and diseased categories using a convolutional neural network.",
    },
    {
        "title": "College FAQ Chatbot",
        "category": "Artificial Intelligence",
        "difficulty": "Intermediate",
        "required_skills": ["python", "nlp"],
        "technologies": ["Python", "NLTK", "Scikit-learn"],
        "description": "Build a rule-plus-similarity chatbot that answers common college admission and course questions.",
    },
    {
        "title": "Sales Forecasting Dashboard",
        "category": "Machine Learning",
        "difficulty": "Advanced",
        "required_skills": ["python", "pandas", "statistics"],
        "technologies": ["Python", "Pandas", "Statsmodels"],
        "description": "Forecast monthly sales from historical data and present trends in an interactive dashboard.",
    },
    {
        "title": "Personal Expense Tracker",
        "category": "Python",
        "difficulty": "Beginner",
        "required_skills": ["python", "sqlite"],
        "technologies": ["Python", "SQLite"],
        "description": "Track income and expenses in a command-line app with category summaries and monthly reports.",
    },
    {
        "title": "Student Attendance System",
        "category": "Python",
        "difficulty": "Beginner",
        "required_skills": ["python", "sql"],
        "technologies": ["Python", "SQLite"],
        "description": "Record and report student attendance with class lists, absence alerts and CSV export.",
    },
    {
        "title": "Library Management System",
        "category": "Java",
        "difficulty": "Beginner",
        "required_skills": ["java", "sql", "oop"],
        "technologies": ["Java", "MySQL"],
        "description": "Manage books, members and borrowing using object-oriented Java and a relational database.",
    },
    {
        "title": "Online Quiz Application",
        "category": "Java",
        "difficulty": "Intermediate",
        "required_skills": ["java", "sql"],
        "technologies": ["Java", "MySQL", "JavaFX"],
        "description": "Conduct timed quizzes with scores, leaderboards and question-bank management.",
    },
    {
        "title": "Personal Portfolio Website",
        "category": "Web Development",
        "difficulty": "Beginner",
        "required_skills": ["html", "css", "javascript"],
        "technologies": ["HTML", "CSS", "JavaScript"],
        "description": "Design a responsive personal portfolio page to showcase projects, skills and contact details.",
    },
    {
        "title": "Blog Platform",
        "category": "Web Development",
        "difficulty": "Beginner",
        "required_skills": ["html", "css", "javascript", "python"],
        "technologies": ["HTML", "CSS", "Django"],
        "description": "Publish, edit and comment on blog posts with user accounts and clean article pages.",
    },
    {
        "title": "E-commerce Storefront",
        "category": "Web Development",
        "difficulty": "Intermediate",
        "required_skills": ["javascript", "react", "api"],
        "technologies": ["React", "REST API", "PostgreSQL"],
        "description": "Build a storefront with product search, cart, checkout flow and order history.",
    },
    {
        "title": "Task Manager Web App",
        "category": "Web Development",
        "difficulty": "Intermediate",
        "required_skills": ["javascript", "react", "api"],
        "technologies": ["React", "REST API"],
        "description": "Create, assign and track tasks on a kanban board with due dates and status filters.",
    },
    {
        "title": "Fitness Tracker App",
        "category": "Android Development",
        "difficulty": "Beginner",
        "required_skills": ["android", "kotlin"],
        "technologies": ["Kotlin", "Android Studio"],
        "description": "Log workouts, steps and goals in a simple Android app with local storage.",
    },
    {
        "title": "Weather Forecast App",
        "category": "Android Development",
        "difficulty": "Intermediate",
        "required_skills": ["android", "kotlin", "api"],
        "technologies": ["Kotlin", "Android Studio", "REST API"],
        "description": "Show current and weekly weather for searched cities using a public weather API.",
    },
    {
        "title": "Study Planner App",
        "category": "Android Development",
        "difficulty": "Beginner",
        "required_skills": ["android", "java"],
        "technologies": ["Java", "Android Studio", "SQLite"],
        "description": "Plan study sessions, set reminders and track completed topics on mobile.",
    },
    {
        "title": "Resume Screener",
        "category": "Artificial Intelligence",
        "difficulty": "Advanced",
        "required_skills": ["python", "nlp", "pandas"],
        "technologies": ["Python", "Scikit-learn", "Pandas"],
        "description": "Rank resumes against a job description by extracting skills and computing text similarity.",
    },
]
