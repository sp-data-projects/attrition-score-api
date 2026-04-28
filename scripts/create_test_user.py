"""
Create test users in Cognito for local testing.

Usage:
    python scripts/create_test_user.py --pool-id us-east-1_xxx --client-id xxx --password 'YourPassword123!'
"""

import argparse

import boto3


def create_user(
    pool_id: str, client_id: str, email: str, password: str, role: str, employee_id: str
) -> None:
    cognito = boto3.client("cognito-idp")

    cognito.admin_create_user(
        UserPoolId=pool_id,
        Username=email,
        UserAttributes=[
            {"Name": "email", "Value": email},
            {"Name": "email_verified", "Value": "true"},
            {"Name": "custom:role", "Value": role},
            {"Name": "custom:employee_id", "Value": employee_id},
        ],
        MessageAction="SUPPRESS",
    )

    cognito.admin_set_user_password(
        UserPoolId=pool_id,
        Username=email,
        Password=password,
        Permanent=True,
    )

    print(f"Created user: {email} (role={role}, employee_id={employee_id})")

    resp = cognito.initiate_auth(
        ClientId=client_id,
        AuthFlow="USER_PASSWORD_AUTH",
        AuthParameters={"USERNAME": email, "PASSWORD": password},
    )
    token = resp["AuthenticationResult"]["IdToken"]
    print(f"ID Token:\n{token}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pool-id", required=True)
    parser.add_argument("--client-id", required=True)
    parser.add_argument("--password", required=True, help="Password for test users")
    args = parser.parse_args()

    create_user(
        args.pool_id,
        args.client_id,
        email="hr.admin@example.com",
        password=args.password,
        role="hr",
        employee_id="HR001",
    )
    create_user(
        args.pool_id,
        args.client_id,
        email="manager@example.com",
        password=args.password,
        role="manager",
        employee_id="MGR001",
    )
