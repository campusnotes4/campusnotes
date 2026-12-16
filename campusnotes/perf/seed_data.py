"""Fill a separate database (perf.db) with test data for the load test.

NFR-2 says search must stay under 2 seconds with 500 stored materials,
so we create 10 courses x 50 materials = 500 materials.

Run from the project folder:   python perf/seed_data.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("DATABASE_URL", "sqlite:///perf.db")
os.environ.setdefault("UPLOAD_FOLDER", os.path.abspath("perf_uploads"))

from app import create_app, db  # noqa: E402
from app.models import Course, Material, MaterialType, Role, User, Vote  # noqa: E402

COURSES = [
    ("MAT1071", "Calculus I"), ("MAT2061", "Olasılık ve İstatistik"),
    ("BTO1011", "Programlama Temelleri"), ("BTO2110", "Çokluortam Tasarımı ve Üretimi"),
    ("BTO2061", "Veri Yapıları"), ("BTO2031", "Dijital Tasarım"),
    ("EGT1011", "Eğitim Felsefesi"), ("EGT2051", "Ölçme ve Değerlendirme"),
    ("BTO3011", "Yazılım Mühendisliğinin İlkeleri"), ("FIZ1001", "Physics I"),
]
TITLES = ["Week {} notes", "Midterm {} questions", "Final {} solutions", "Quiz {} answers", "Lab {} summary"]

random.seed(4)
app = create_app()
with app.app_context():
    db.drop_all()
    db.create_all()
    users = []
    for i in range(20):
        u = User(username=f"student{i}", role=Role.STUDENT)
        u.set_password("password123")
        users.append(u)
    db.session.add_all(users)
    db.session.commit()

    for code, name in COURSES:
        course = Course(code=code, name=name)
        db.session.add(course)
        db.session.commit()
        for j in range(50):
            m = Material(title=random.choice(TITLES).format(j % 14 + 1),
                         type=random.choice(list(MaterialType)),
                         filename=f"seed-{code}-{j}.pdf", course_id=course.id,
                         uploader_id=random.choice(users).id)
            db.session.add(m)
    db.session.commit()

    for m in Material.query.all():
        for u in random.sample(users, random.randint(0, 6)):
            db.session.add(Vote(user_id=u.id, material_id=m.id))
    db.session.commit()
    print("Courses:", Course.query.count(), "Materials:", Material.query.count(),
          "Votes:", Vote.query.count())
