Overview
•	This project automatically:
•	Fetches all TeamCity projects and build configurations
•	Retrieves build steps dynamically
•	Gets the latest build status
•	Generates an Excel weekly report
•	Emails the report to configured recipients
•	Runs automatically via TeamCity scheduler
•	Stores demo video using Git LFS
•	This is a fully automated CI reporting pipeline.

Architecture

Bitbucket Repo
    ⬇
TeamCity Build Configuration
    ⬇
Python Script
    ⬇
TeamCity REST API
    ⬇
Excel Report Generation
    ⬇
Email Notification

Features

Dynamic Build Step Detection
•	Automatically creates Excel columns based on build step names.
•	If a new build step is added in TeamCity → column appears automatically.

Last Build Status Detection
•	Fetches the most recent build.
•	Marks:
        Success → if last build was successful
        Bank → otherwise

Self-Exclusion Logic
•	Weekly report project excludes itself from report.

Token-Based Authentication
•	Uses TeamCity Personal Access Token
•	Secure environment-based configuration

Email Integration
•	Sends Excel report as attachment
•	Uses SMTP (Gmail supported)

CI Automated Execution
•	Configured in TeamCity as scheduled build
•	The build is configured to run weekly
•	No manual execution required


🎥 Demo Video
The project demo video is stored using Git LFS.
Why Git LFS?
•	Large files are not stored directly in Git history
•	Keeps repository lightweight
•	Professional repository management
•	Tracked via:
        git lfs track "*.mp4"

Outcome
Fully automated weekly reporting pipeline integrated into CI/CD workflow.
No manual Excel updates.
No manual email sending.
No human intervention.

