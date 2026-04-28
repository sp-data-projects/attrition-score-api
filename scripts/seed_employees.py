"""
Seed DynamoDB with synthetic employee profile records.
These are the records the scoring pipeline reads to produce attrition scores.

Usage:
    python scripts/seed_employees.py
    python scripts/seed_employees.py --table attrition-scores-dev --count 100
"""

import argparse
import random
from decimal import Decimal

import boto3

DEPARTMENTS = ["Engineering", "Sales", "HR", "Finance", "Marketing", "Operations"]
JOB_ROLES = {
    "Engineering": ["Software Engineer", "Data Engineer", "QA Engineer", "DevOps Engineer"],
    "Sales": ["Account Executive", "Sales Manager", "SDR"],
    "HR": ["HR Specialist", "Recruiter", "HR Manager"],
    "Finance": ["Financial Analyst", "Accountant", "Controller"],
    "Marketing": ["Marketing Manager", "Content Strategist", "Growth Lead"],
    "Operations": ["Operations Manager", "Supply Chain Analyst", "Logistics Coordinator"],
}
FIRST_NAMES = [
    "James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael", "Linda",
    "David", "Elizabeth", "William", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
    "Thomas", "Sarah", "Charles", "Karen", "Daniel", "Lisa", "Matthew", "Nancy",
    "Anthony", "Betty", "Mark", "Margaret", "Donald", "Sandra",
]
LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin",
]

MANAGERS = ["MGR001", "MGR002", "MGR003", "MGR004", "MGR005", "MGR006"]


def generate_employee(employee_id: str) -> dict:
    dept = random.choice(DEPARTMENTS)
    return {
        "pk": f"EMP#{employee_id}",
        "sk": "PROFILE",
        "employee_id": employee_id,
        "employee_name": f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
        "department": dept,
        "job_role": random.choice(JOB_ROLES[dept]),
        "manager_id": random.choice(MANAGERS),
        "age": random.randint(22, 60),
        "daily_rate": random.randint(200, 1500),
        "distance_from_home": random.randint(1, 30),
        "environment_satisfaction": random.randint(1, 4),
        "hourly_rate": random.randint(30, 100),
        "job_involvement": random.randint(1, 4),
        "job_level": random.randint(1, 5),
        "job_satisfaction": random.randint(1, 4),
        "monthly_income": random.randint(2000, 20000),
        "monthly_rate": random.randint(2000, 27000),
        "num_companies_worked": random.randint(0, 9),
        "over_time": random.choice(["Yes", "No"]),
        "percent_salary_hike": random.randint(11, 25),
        "performance_rating": random.choice([3, 4]),
        "relationship_satisfaction": random.randint(1, 4),
        "stock_option_level": random.randint(0, 3),
        "total_working_years": random.randint(0, 40),
        "training_times_last_year": random.randint(0, 6),
        "work_life_balance": random.randint(1, 4),
        "years_at_company": random.randint(0, 40),
        "years_in_current_role": random.randint(0, 18),
        "years_since_last_promotion": random.randint(0, 15),
        "years_with_curr_manager": random.randint(0, 17),
    }


def seed(table_name: str, count: int) -> None:
    dynamodb = boto3.resource("dynamodb")
    table = dynamodb.Table(table_name)

    with table.batch_writer() as batch:
        for i in range(1, count + 1):
            emp_id = f"EMP{i:04d}"
            item = generate_employee(emp_id)
            for k, v in item.items():
                if isinstance(v, float):
                    item[k] = Decimal(str(round(v, 2)))
            batch.put_item(Item=item)
            if i % 25 == 0:
                print(f"  Seeded {i}/{count} employees")

    print(f"Done — {count} employee profiles written to {table_name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--table", default="attrition-scores-dev")
    parser.add_argument("--count", type=int, default=200)
    args = parser.parse_args()
    seed(args.table, args.count)
