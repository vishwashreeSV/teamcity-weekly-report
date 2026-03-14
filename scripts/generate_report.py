import requests
import os
import pandas as pd
from dotenv import load_dotenv
import smtplib
from email.message import EmailMessage

load_dotenv()

# TeamCity server details
TEAMCITY_URL = os.getenv("TEAMCITY_URL", "http://localhost:8111")

# Single output file
OUTPUT_FILE = "weekly_status.xlsx"


def get_auth():
    """
    Use Basic auth only if TOKEN is NOT set.
    """
    token = os.getenv("TEAMCITY_TOKEN")
    if token:
        return None  # Do NOT use auth when token exists
    username = os.getenv("TEAMCITY_USERNAME")
    password = os.getenv("TEAMCITY_PASSWORD")
    if username and password:
        return (username, password)

    return None


def get_headers():
    """
    Always attach Bearer header if token exists.
    """
    headers = {"Accept": "application/json"}

    token = os.getenv("TEAMCITY_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token.strip()}"

    return headers


def fetch_projects():
    url = f"{TEAMCITY_URL}/app/rest/projects"
    response = requests.get(
        url,
        auth=get_auth(),
        headers=get_headers()
    )
    # You can inspect what requests sends:
    #print("Request Headers Sent:")
    #print(response.request.headers)

    if response.status_code == 200:
        return response.json().get("project", [])
    else:
        raise Exception(f"Failed to fetch projects: {response.status_code} - {response.text}")


def fetch_build_types(project_id):
    url = f"{TEAMCITY_URL}/app/rest/buildTypes?locator=project:{project_id}"
    response = requests.get(
        url,
        auth=get_auth(),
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
        auth=get_auth(),
        headers=get_headers()
    )

    if response.status_code == 200:
        steps = response.json().get("step", [])
        return [step.get("name", "") for step in steps]
    else:
        print(f"Failed to fetch steps for {build_type_id}")
        return []


def fetch_last_build_status(build_type_id):
    url = (
        f"{TEAMCITY_URL}/app/rest/builds"
        f"?locator=buildType:{build_type_id},defaultFilter:false,count:1"
    )

    response = requests.get(
        url,
        auth=get_auth(),
        headers=get_headers()
    )

    if response.status_code == 200:
        builds = response.json().get("build", [])
        if builds and builds[0].get("status") == "SUCCESS":
            return "Success"

    return ""


def send_weekly_report_email():
    smtp_server = os.getenv("EMAIL_SMTP_SERVER", "smtp.gmail.com")
    smtp_port = int(os.getenv("EMAIL_SMTP_PORT", 587))
    sender_email = os.getenv("EMAIL_SENDER")
    sender_password = os.getenv("EMAIL_PASSWORD")
    recipients = os.getenv("EMAIL_RECIPIENTS", "").split(",")

    if not os.path.exists(OUTPUT_FILE):
        print(f"Attachment not found: {OUTPUT_FILE}")
        return

    msg = EmailMessage()
    msg["From"] = sender_email
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = "TeamCity Weekly Build Report"
    msg.set_content("Please find attached the weekly TeamCity build report.")

    with open(OUTPUT_FILE, "rb") as f:
        file_data = f.read()
        file_name = os.path.basename(OUTPUT_FILE)

    msg.add_attachment(
        file_data,
        maintype="application",
        subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=file_name
    )

    try:
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.send_message(msg)
        print(f"Email sent successfully to {recipients}")
    except Exception as e:
        print(f"Failed to send email: {e}")


def main():
    try:
        print("Fetching projects...")

        print("Token present:", os.getenv("TEAMCITY_TOKEN") is not None)

        # Automatically detect current TeamCity project
        current_project_id = os.getenv("TEAMCITY_PROJECT_ID")

        projects = fetch_projects()

        all_data = []
        all_step_names = set()

        for project in projects:

            # Skip current report project
            if current_project_id and project["id"] == current_project_id:
                print(f"Skipping current project: {project['name']}")
                continue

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

        df.to_excel(OUTPUT_FILE, index=False)
        print(f"Weekly report generated/updated: {OUTPUT_FILE}")

        send_weekly_report_email()

    except Exception as e:
        print(f"Error: {str(e)}")


if __name__ == "__main__":
    main()