# Attendance Automation Instructions

This document outlines the step-by-step workflow for automated attendance tracking and marking.

---

## 1. Overview & Setup

* **Credentials & Configuration:** Defined in [`main.py`](file:///Users/d/Desktop/attendance-automation/main.py) (`eid`, `password`, `login_url`, `mark_attendance_url`, `adsa_url`, `cc2_url`).
* **Timetable Data:** Stored in [`tt.csv`](file:///Users/d/Desktop/attendance-automation/tt.csv) (columns: `Day`, `Start Time`, `End Time`, `Section`, `Group`).

---

## 2. Process Workflow

### Step 1: Read & Map Timetable
1. Determine the current day of the week (e.g., `Monday`, `Friday`).
2. Read the timetable from [`tt.csv`](file:///Users/d/Desktop/attendance-automation/tt.csv) for the current day.
3. Save all timetable schedule entries (including time slots, section details, and group `A`, `B`, or `ALL`) into an in-memory map.

   > **Note:** A section + group combination may have **multiple lectures** on the same day. Each lecture slot must be stored and processed individually.

### Step 2: Extract Absentee UIDs (Google Sheets Integration)
1. **Target URL Selection:**
   * If the section code starts with `25` (e.g., `25AML-1`), navigate to `adsa_url`.
   * Otherwise, navigate to the relevant sheet URL (e.g., `cc2_url`).
2. **Sheet Tab Selection:**
   * **Batch 24:** Switch to the tab matching the section (e.g., `4B`, `7B`).
   * **Batch 25:** Switch to tabs formatted as `25AML-1A`, `25AML-1B`, `25AML-2A`, `25AML-2B`, etc.
   * **Group ALL:** When scheduled for group `ALL` for a section, select and extract UIDs from both group `A` and `B` tabs.
3. **Date & Time Slot Matching:**
   * Dates start in cell `E2` and sequence horizontally across row 2 (`F2`, `G2`, etc.). Locate today's date column.
   * Time slots are located in row 3 directly below the date header.
   * Match each specific scheduled lecture time slot (e.g., `1:55`, ignoring `AM`/`PM` designation).
4. **Extract Absent UIDs:**
   * Student UIDs start in column B (`B4`, `B5`, ..., up to `B39`).
   * Attendance records are located directly below the corresponding time slot header.
   * Filter and collect UIDs marked as absent for each specific lecture time slot.
5. **Memory Storage:** Save the list of absent UIDs mapped to their respective lecture time slot in RAM for downstream processing.

### Step 3: Portal Login & Navigation
1. Navigate to `login_url`.
2. Authenticate using credentials (`eid`, `password`) from [`main.py`](file:///Users/d/Desktop/attendance-automation/main.py).
3. Navigate to `mark_attendance_url`.

### Step 4: Mark Attendance on Portal
1. Locate the scheduled sections and groups (`A`, `B`, or `ALL`) for today.
2. **Handling Multiple Lectures:** Iterate through **each scheduled lecture slot** for today. If a section + group has multiple lectures in a day, repeat the attendance marking process separately for each individual lecture time slot.
3. **Marking Entry:** For each lecture slot of a Section + Group row:
   * Click on **Action** for the corresponding Section + Group row.
   * Open the **Date** dropdown and select today's date in `MM/DD/YYYY` format (e.g., `7/21/2026`).
   * Open the **Time** dropdown and select the specific time corresponding to this lecture slot.
   * Select the **Group** (if clickable).
   * Click **Show**.
   * **Uncheck Absent UIDs:** Uncheck the UIDs retrieved from RAM for this specific lecture time slot.
   * **Lecture Selection:**
     * Open **Select your lecture**.
     * If using `adsa_url`, randomly select a lecture between **1 and 15** (inclusive).
     * Otherwise, randomly select a lecture between **1 and 8** (inclusive).
4. Close the browser session once all attendance entries are submitted.

