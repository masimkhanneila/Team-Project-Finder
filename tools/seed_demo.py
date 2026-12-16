"""OPTIONAL LOCAL DEMO ONLY: creates entirely fictional accounts and projects."""
from sqlalchemy import select
from app.config import ensure_configured
from app.database import SessionLocal
from app.models import Project, User, Application
from app.security import hash_password

PEOPLE = [
    ("Alex Morgan", "alex.demo@example.com"),
    ("Jamie Chen", "jamie.demo@example.com"),
    ("Taylor Rivera", "taylor.demo@example.com"),
]
PROJECTS = [
    ("AI Study Assistant", "A helpful study companion for university courses with flashcards, quizzes and learning progress.", "Python, FastAPI, HTML, CSS", "Technology", 4),
    ("Campus Sustainability Dashboard", "Explore university waste reduction and energy trends through clear and interactive visualizations.", "SQL, Python, Tableau, JavaScript", "Research", 5),
    ("Mindful Student Journal", "Design an accessible digital journal that helps students reflect on their daily learning goals.", "UI/UX, Figma, HTML, CSS", "Design", 3),
    ("Smart Budget Planner", "Create a simple finance management web application with budgets, categories and monthly insights.", "Django, Python, PostgreSQL", "Technology", 4),
    ("Student Startup Pitch", "Build a realistic business plan and prototype for an innovative campus-focused service.", "Marketing, Finance, Presentations", "Business", 5),
    ("Accessible Campus Guide", "Research practical ways to make learning spaces easier to navigate for every student.", "Accessibility, Research, JavaScript", "Social Impact", 4),
    ("Library Resource Analytics", "Analyze simulated library activity to identify ways of improving student resource availability.", "Pandas, SQL, Data Analysis", "Research", 3),
    ("Community Volunteering Portal", "Create a friendly web portal that helps university organizations publish volunteering activities.", "FastAPI, HTML, CSS, JavaScript", "Social Impact", 5),
]


def main():
    ensure_configured()
    if input("Seed fictional demo data into DATABASE_URL? Type DEMO to continue: ") != "DEMO":
        print("Cancelled")
        return
    with SessionLocal() as db:
        users = []
        for name, email in PEOPLE:
            u = db.scalar(select(User).where(User.email == email))
            if not u:
                u = User(full_name=name, email=email, password_hash=hash_password("DemoPass123!"))
                db.add(u)
                db.flush()
            users.append(u)
        for i, (title, description, skills, category, size) in enumerate(PROJECTS):
            p = db.scalar(select(Project).where(Project.title == title))
            if not p:
                p = Project(title=title, description=description, skills_required=skills, category=category, team_size=size, owner_id=users[i % 2].id)
                db.add(p)
        db.commit()
    print("Created fictional accounts alex.demo@example.com, jamie.demo@example.com, taylor.demo@example.com")
    print("Demo password for all: DemoPass123! (change/remove before deployment)")


if __name__ == "__main__":
    main()
