# Attendance Automation Instructions

This document outlines the step-by-step workflow for automated attendance tracking and marking using pandas DataFrames and Playwright.

---

## 1. Overview & Setup

* **Credentials & Configuration:** Defined in [`main.py`](file:///Users/d/Downloads/attendance-automation/main.py) (`eid`, `password`, `login_url`, `mark_attendance_url`, `adsa_url`, `cc2_url`).
* **Timetable Data:** Stored in [`tt.csv`](file:///Users/d/Downloads/attendance-automation/tt.csv) (columns: `Day`, `Start Time`, `End Time`, `Section`, `Group`).
* **Browser Automation Framework:** Playwright (Python).

---

## 2. Process Workflow

### Step 1: Read & Map Timetable
1. Determine the current day of the week (e.g., `Monday`, `Tuesday`, `Friday`).
2. Read the timetable from [`tt.csv`](file:///Users/d/Downloads/attendance-automation/tt.csv) into a pandas DataFrame for the current day.
3. Save all timetable schedule entries (including start/end times, section, and group `A`, `B`, or `ALL`) into memory.

   > **Note:** A section + group combination may have **multiple lectures** on the same day. Each lecture time slot is processed individually.

### Step 2: Extract Absentee UIDs (pandas DataFrame Integration)
1. **Target URL & Sheet Export:**
   * If the section code starts with `25` (e.g., `25AML-1`), fetch CSV export from `adsa_url`.
   * Otherwise, fetch CSV export from `cc2_url`.
2. **Sheet Tab Selection:**
   * **Batch 25:** Fetch tabs formatted as `25AML-1A`, `25AML-1B`, `25AML-2A`, `25AML-2B`, etc. (without extra dashes).
   * **Batch 24:** Fetch tabs formatted as section number + group (e.g., `7B` for `24AML-7`, `4B` for `24AML-4`).
   * **Group ALL:** When scheduled for `Group = ALL`, fetch both Group `A` and `B` DataFrames and combine them into a single unified DataFrame using `pd.concat()`.
3. **DataFrame Filtering (Date & Time Matching):**
   * Format today's date matching Google Sheets row 0 (e.g., `11-Aug`).
   * Parse scheduled `Start Time` and `End Time` from [`tt.csv`](file:///Users/d/Downloads/attendance-automation/tt.csv).
   * Filter DataFrame columns to include `UID`, `NAME`, and only the time slot columns (row 1) falling within the scheduled lecture window (e.g., `10:20`, `12:10`, `1:55`, `2:45`).
4. **Extract Absent UIDs:**
   * Identify student rows where attendance status under the target lecture column is marked as `'A'` (Absent).
   * Save the list of absent UIDs mapped to each specific lecture slot in memory for portal marking.

### Step 3: Portal Login & Navigation (Playwright)
1. Launch Playwright browser instance (`playwright.chromium.launch()`).
2. Open a new browser page and navigate to `login_url`.
3. Fill authentication fields (`eid`, `password`) using Playwright input selectors and submit.
4. Navigate to `mark_attendance_url`.

### Step 4: Mark Attendance on Portal (Playwright Automation)
1. Iterate through **each scheduled lecture slot** for today extracted from the timetable.
2. **Marking Entry via Playwright:**
   * Locate the scheduled Section + Group row on the portal table.
   * Click **Action** for the corresponding row.
   * Open the **Date** dropdown and select today's date in `MM/DD/YYYY` format (e.g., `08/11/2026`).
   * Open the **Time** dropdown and select the specific lecture time matching the slot.
   * Select **Group** (if clickable/applicable).
   * Click **Show** to load the student checklist table.
   * **Uncheck Absent UIDs:** Locate student checkboxes by UID and uncheck those UIDs present in the absent list extracted from the DataFrame for this lecture slot.
   * **Lecture Selection:**
     * Open **Select your lecture** dropdown.
     * If section starts with `25` (`adsa_url`), randomly select a lecture number between **1 and 15** (inclusive).
     * Otherwise, randomly select a lecture number between **1 and 8** (inclusive).
   * Submit / Save the attendance entry.
3. Close Playwright browser page and context once all attendance entries are submitted.
