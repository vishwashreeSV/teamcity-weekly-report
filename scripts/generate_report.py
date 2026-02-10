import requests
import os
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

# TeamCity server details
TEAMCITY_URL = os.getenv("TEAMCITY_URL", "http://localhost:8111")

# 🔹 Single output file (no template)
OUTPUT_FILE = "weekly_status.xlsx"

def get_auth():
    token = os.getenv("TEAMCITY_TOKEN")
    if token:
        return {"Authorization": f"Bearer {token}"}
    username = os.getenv("TEAMCITY_USERNAME")
    password = os.getenv("TEAMCITY_PASSWORD")
    if username and password:
        return (username, password)
    return None

def get_headers():
    headers = {"Accept": "application/json"}
    auth = get_auth()
    if isinstance(auth, dict):
        headers.update(auth)
    return headers

def fetch_projects():
    url = f"{TEAMCITY_URL}/app/rest/projects"
    response = requests.get(
        url,
        auth=get_auth() if not isinstance(get_auth(), dict) else None,
        headers=get_headers()
    )
    if response.status_code == 200:
        return response.json().get("project", [])
    else:
        raise Exception(f"Failed to fetch projects: {response.status_code} - {response.text}")

def fetch_build_types(project_id):
    url = f"{TEAMCITY_URL}/app/rest/buildTypes?locator=project:{project_id}"
    response = requests.get(
        url,
        auth=get_auth() if not isinstance(get_auth(), dict) else None,
        headers=get_headers()
    )
    if response.status_code == 200:
        return response.json().get("buildType", [])
    else:
        print(f"Failed to fetch build types for {project_id}")
        return []

def fetch_build_steps(build_type_id):
    url = f"{TEAMCITY_URL}/app/rest/buildTypes/{build_type_id}/steps"
    response = requests.get(
        url,
        auth=get_auth() if not isinstance(get_auth(), dict) else None,
        headers=get_headers()
    )
    if response.status_code == 200:
        steps = response.json().get("step", [])
        return [step.get("name", "") for step in steps]
    else:
        print(f"Failed to fetch steps for {build_type_id}")
        return []

# 🔹 ADDED FUNCTION — untouched logic
def fetch_last_build_status(build_type_id):
    url = (
        f"{TEAMCITY_URL}/app/rest/builds"
        f"?locator=buildType:{build_type_id},defaultFilter:false,count:1"
    )

    response = requests.get(
        url,
        auth=get_auth() if not isinstance(get_auth(), dict) else None,
        headers=get_headers()
    )

    if response.status_code == 200:
        builds = response.json().get("build", [])
        if builds and builds[0].get("status") == "SUCCESS":
            return "Success"
    return ""

def main():
    try:
        print("Fetching projects...")
        projects = fetch_projects()

        all_data = []
        all_step_names = set()

        for project in projects:
            project_name = project["name"]
            project_id = project["id"]

            build_types = fetch_build_types(project_id)
            for bt in build_types:
                build_name = bt["name"]
                build_id = bt["id"]

                steps = fetch_build_steps(build_id)
                all_step_names.update(steps)

                build_status = fetch_last_build_status(build_id)

                row = {
                    "Project": project_name,
                    "Build": build_name,
                    "Build_Status": build_status
                }

                for step in steps:
                    row[step] = "Done"

                all_data.append(row)

        df = pd.DataFrame(all_data)

        if "Build_Status" not in df.columns:
            df["Build_Status"] = ""

        for step in all_step_names:
            if step not in df.columns:
                df[step] = ""

        columns = ["Project", "Build", "Build_Status"] + sorted(all_step_names)
        df = df[columns]

        # 🔹 First run → creates file
        # 🔹 Subsequent runs → updates file
        df.to_excel(OUTPUT_FILE, index=False)
        print(f"Weekly report generated/updated: {OUTPUT_FILE}")

    except Exception as e:
        print(f"Error: {str(e)}")

if __name__ == "__main__":
    main()
