"""Load test for CampusNotes with Locust.

Critical flow: a student searching for material before an exam (GET /search).
Most users only read, so the test is read-heavy: search, open a course page,
open the home page.

How to run (app must be running on port 5000 with the seeded perf.db):
    locust -f perf/locustfile.py --host http://127.0.0.1:5000 \
           --users 50 --spawn-rate 1 --run-time 2m --headless \
           --csv perf/results/campusnotes --html perf/results/report.html
"""
import random

from locust import HttpUser, between, task

SEARCH_WORDS = ["calculus", "midterm", "final", "istatistik", "OLASILIK", "notes",
                "veri yapıları", "quiz", "physics", "lab", "solutions", "eğitim"]
COURSE_CODES = ["MAT1071", "MAT2061", "BTO1011", "BTO2110", "BTO2061",
                "BTO2031", "EGT1011", "EGT2051", "BTO3011", "FIZ1001"]


class Student(HttpUser):
    wait_time = between(1, 3)  # a real student waits 1-3 s between clicks

    @task(3)
    def search(self):
        word = random.choice(SEARCH_WORDS)
        with self.client.get("/search", params={"q": word}, name="GET /search?q=[word]",
                             catch_response=True) as res:
            if res.status_code != 200:
                res.failure(f"status {res.status_code}")

    @task(2)
    def course_page(self):
        code = random.choice(COURSE_CODES)
        self.client.get(f"/courses/{code}?sort=votes", name="GET /courses/[code]")

    @task(1)
    def home(self):
        self.client.get("/", name="GET /")
