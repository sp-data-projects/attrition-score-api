"""
Get a fresh Cognito ID token for an existing user.

Usage:
    python scripts/get_token.py --pool-id us-east-1_xxx --client-id xxx --email hr.admin@example.com --password 'YourPassword123!'
"""

import argparse

import boto3


def get_token(client_id: str, email: str, password: str) -> str:
    cognito = boto3.client("cognito-idp")
    resp = cognito.initiate_auth(
        ClientId=client_id,
        AuthFlow="USER_PASSWORD_AUTH",
        AuthParameters={"USERNAME": email, "PASSWORD": password},
    )
    return resp["AuthenticationResult"]["IdToken"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--client-id", required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    args = parser.parse_args()

    token = get_token(args.client_id, args.email, args.password)
    print(token)
