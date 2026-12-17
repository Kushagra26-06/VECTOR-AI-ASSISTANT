import subprocess
import sys
from typing import Dict
import requests


def run_python_code(code: str) -> Dict[str, str]:
    """Execute a Python snippet in a short-lived subprocess and return stdout/stderr."""
    try:
        proc = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return {
            "returncode": str(proc.returncode),
            "stdout": proc.stdout[:3000],
            "stderr": proc.stderr[:3000],
        }
    except subprocess.TimeoutExpired:
        return {"returncode": "-1", "stdout": "", "stderr": "Execution timed out (10s limit)."}


def github_repo_info(repo: str) -> Dict:
    """Fetch public GitHub repository metadata (e.g. 'owner/repo')."""
    url = f"https://api.github.com/repos/{repo.strip('/')}"
    resp = requests.get(url, timeout=10, headers={"Accept": "application/vnd.github+json"})
    if resp.status_code != 200:
        return {"error": f"GitHub API returned {resp.status_code}"}
    data = resp.json()
    return {
        "full_name": data.get("full_name"),
        "description": data.get("description"),
        "language": data.get("language"),
        "stars": data.get("stargazers_count"),
        "forks": data.get("forks_count"),
        "open_issues": data.get("open_issues_count"),
        "url": data.get("html_url"),
    }
