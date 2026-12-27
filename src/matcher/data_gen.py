
import random
import json
from datetime import datetime, timedelta
from pathlib import Path


SEED = 42

NUM_CANDIDATES = 300
NUM_JOBS = 60
NUM_APPLICATIONS = 1200

START_DATE = datetime(2026, 1, 1)
END_DATE = datetime(2026, 6, 30)

OUTPUT_DIR = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "synthetic"
)

CITIES = [
    "Lahore", "Karachi", "Islamabad",
    "Bahawalpur", "Multan", "Rawalpindi",
    "Faisalabad"
]

SKILL_ALIASES = {
    "Python": ["Python", "python", "PYTHON", "py"],
    "SQL": ["SQL", "sql", "Sql"],
    "JavaScript": ["JavaScript", "javascript", "JS", "js"],
    "React": ["React", "react", "React.js", "ReactJS"],
    "Machine Learning": ["Machine Learning", "ML", "ml"],
    "Excel": ["Excel", "excel", "MS Excel"],
    "Power BI": ["Power BI", "powerbi", "PowerBI"],
    "Pandas": ["Pandas", "pandas"],
    "NumPy": ["NumPy", "numpy"],
    "Git": ["Git", "git", "GIT"],
    "MongoDB": ["MongoDB", "mongodb", "Mongo"],
    "Node.js": ["Node.js", "NodeJS", "nodejs"],
    "Docker": ["Docker", "docker"],
    "FastAPI": ["FastAPI", "fastapi"],
    "Statistics": ["Statistics", "statistics", "Stats"]
}

JOB_PROFILES = {
    "Data Analyst": [
        "SQL", "Excel", "Power BI", "Python"
    ],
    "Data Scientist": [
        "Python", "Machine Learning", "Statistics",
        "Pandas", "NumPy"
    ],
    "Frontend Developer": [
        "JavaScript", "React", "Git"
    ],
    "Backend Developer": [
        "Python", "SQL", "FastAPI", "Docker"
    ],
    "AI Engineer": [
        "Python", "Machine Learning", "FastAPI",
        "Docker"
    ],
    "Full Stack Developer": [
        "JavaScript", "React", "Node.js",
        "MongoDB", "Git"
    ]
}


def random_date(rng, start, end):
    days = (end - start).days
    return start + timedelta(days=rng.randint(0, days))


def generate_candidates(rng):
    candidates = []
    skills = list(SKILL_ALIASES.keys())

    for i in range(1, NUM_CANDIDATES + 1):

        years_exp = rng.randint(0, 10)

        # Include fresh graduates and sparse profiles
        if i % 5 == 0:
            years_exp = 0

        if i % 10 == 0:
            skill_count = rng.randint(0, 2)
        else:
            skill_count = rng.randint(3, 8)

        selected_skills = rng.sample(
            skills, skill_count
        )

        # Introduce inconsistent casing and aliases
        raw_skills = [
            rng.choice(SKILL_ALIASES[skill])
            for skill in selected_skills
        ]

        city = rng.choice(CITIES)

        if years_exp == 0:
            experience = "Fresh graduate"
        else:
            experience = (
                f"{years_exp} years of experience"
            )

        resume_text = (
            f"{experience}. "
            f"Based in {city}. "
            f"Skills: {', '.join(raw_skills)}."
        )

        candidates.append({
            "candidate_id": f"C{i:04d}",
            "city": city,
            "years_exp": years_exp,
            "raw_skills": raw_skills,
            "resume_text": resume_text
        })

    return candidates


def generate_jobs(rng):
    jobs = []
    titles = list(JOB_PROFILES.keys())
    all_skills = list(SKILL_ALIASES.keys())

    for i in range(1, NUM_JOBS + 1):

        title = rng.choice(titles)
        required_skills = JOB_PROFILES[title].copy()

        remaining_skills = [
            skill for skill in all_skills
            if skill not in required_skills
        ]

        preferred_skills = rng.sample(
            remaining_skills, 2
        )

        created_at = random_date(
            rng, START_DATE, END_DATE
        )

        jobs.append({
            "job_id": f"J{i:04d}",
            "title": title,
            "required_skills": required_skills,
            "preferred_skills": preferred_skills,
            "created_at": created_at.date().isoformat()
        })

    return jobs


def generate_applications(rng, candidates, jobs):
    applications = []

    alias_lookup = {
        alias.lower(): skill
        for skill, aliases in SKILL_ALIASES.items()
        for alias in aliases
    }

    # Generate unique candidate-job pairs
    pairs = rng.sample(
        [
            (c_index, j_index)
            for c_index in range(len(candidates))
            for j_index in range(len(jobs))
        ],
        NUM_APPLICATIONS
    )

    for c_index, j_index in pairs:

        candidate = candidates[c_index]
        job = jobs[j_index]

        job_date = datetime.fromisoformat(
            job["created_at"]
        )

        applied_at = random_date(
            rng, job_date, END_DATE
        )

        candidate_skills = {
            alias_lookup[skill.lower()]
            for skill in candidate["raw_skills"]
        }

        required_skills = set(
            job["required_skills"]
        )

        matched_skills = (
            candidate_skills & required_skills
        )

        match_score = (
            len(matched_skills) / len(required_skills)
        )

        probability = min(
            0.95,
            0.05
            + 0.70 * match_score
            + 0.02 * candidate["years_exp"]
        )

        shortlisted = int(
            rng.random() < probability
        )

        applications.append({
            "candidate_id": candidate["candidate_id"],
            "job_id": job["job_id"],
            "applied_at": applied_at.date().isoformat(),
            "shortlisted": shortlisted
        })

    return applications


def save_jsonl(filename, records, output_dir):

    output_dir.mkdir(parents=True, exist_ok=True)

    file_path = output_dir / filename

    with file_path.open(
        "w", encoding="utf-8", newline="\n"
    ) as file:

        for record in records:
            file.write(
                json.dumps(record, sort_keys=True)
                + "\n"
            )

    print(f"Generated {len(records)} records: {file_path}")


def generate_data(seed=SEED, output_dir=OUTPUT_DIR):

    rng = random.Random(seed)
    output_dir = Path(output_dir)

    candidates = generate_candidates(rng)
    jobs = generate_jobs(rng)

    applications = generate_applications(
        rng, candidates, jobs
    )

    save_jsonl(
        "candidates.jsonl", candidates, output_dir
    )

    save_jsonl(
        "jobs.jsonl", jobs, output_dir
    )

    save_jsonl(
        "applications.jsonl", applications, output_dir
    )


if __name__ == "__main__":
    generate_data()
