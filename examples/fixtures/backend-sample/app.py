# Intentionally insecure sample backend for enterprise-backend-api & code-security-reviewer demos
import subprocess

api_key = "demo_hardcoded_secret_value_1234567890"
allow_origins = ["*"]
allow_credentials = True


def get_user(conn, user_id):
    return conn.execute(f"SELECT id, email FROM users WHERE id = {user_id}")


def run_ping(host):
    return subprocess.run(f"ping -c 1 {host}", shell=True)
