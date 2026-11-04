# Assignment & Deadline Tracker

A beginner-friendly Python web app built with Streamlit and SQLite.

## Features
- Add, view, edit and delete semester courses
- Add, view, edit and delete assignments
- Set submission date and time
- Pending / Completed status
- Search and filter assignments
- Dashboard with course and assignment counts
- One-day-before desktop reminder (optional `plyer`)

## Setup (Windows)
1. Install Python 3.10 or newer.
2. Extract this ZIP folder.
3. Open Command Prompt in the extracted folder.
4. Run:
   `py -m pip install -r requirements.txt`
5. Start the app:
   `py -m streamlit run app.py`
6. Your browser will open the website locally.

The SQLite database `tracker.db` is created automatically in this folder. Keep this file to preserve your saved courses and assignments.

## Reminder notes
The reminder feature checks assignments due tomorrow when the Reminders page is opened and when you press "Check reminders now". Desktop notifications require `plyer` and OS notification permissions. Keep the app running and open the Reminders page to check reminders. If the computer is off, reminders cannot be delivered. This is a local student project, not a hosted multi-user service.
