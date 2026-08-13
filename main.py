import random
import time
import pandas as pd
from datetime import datetime
from playwright.sync_api import sync_playwright

# Configuration & Credentials
cc2_url = "https://docs.google.com/spreadsheets/d/1x0ThNqrIiYtTRmpYa03D0o9pg1VlfgrVETSblxWUWJ4/"
adsa_url = "https://docs.google.com/spreadsheets/d/1OhawI8sLkgEv2PDeqf0SivL7vfgHur2hp4dGJIVsGPU/"
eid = "E19842"
password = "Derek@3017S"
login_url = "https://staff.cuchd.in/Login.aspx"
mark_attendance_url = "https://staff.cuchd.in/frmStudentAttendanceMultiple.aspx?type=etgkYfqBdH1fSfc255iYGw=="

def parse_time(t_str):
    return datetime.strptime(t_str.strip(), '%I:%M %p')

def parse_sheet_time(t_str):
    h, m = map(int, t_str.strip().split(':'))
    if h < 8:  # Afternoon time slots (e.g., 1:55, 2:45, 1:05)
        h += 12
    return h * 60 + m

def get_tab_name(section, group):
    section = section.strip()
    group = group.strip()
    if section.startswith('25'):
        return f"{section}{group}"
    else:
        sec_num = section.split('-')[-1]
        return f"{sec_num}{group}"

def get_sheet_df(section, group):
    tab = get_tab_name(section, group)
    base_url = adsa_url if section.startswith('25') else cc2_url
    url = f"{base_url.rstrip('/')}/gviz/tq?tqx=out:csv&sheet={tab}"
    return pd.read_csv(url)

def extract_absent_uids(df, start_s, end_s, today_date_str):
    t1 = parse_time(start_s)
    t2 = parse_time(end_s)
    m1 = t1.hour * 60 + t1.minute
    m2 = t2.hour * 60 + t2.minute

    # Locate UID column
    uid_col = None
    for col in df.columns:
        if str(df.iloc[1][col]).strip().upper() == 'UID':
            uid_col = col
            break

    if uid_col is None:
        return set()

    # Locate time columns matching today's date and time window
    time_cols = []
    for col in df.columns:
        d = str(df.iloc[0][col]).strip()
        t = str(df.iloc[1][col]).strip()
        if d == today_date_str and ':' in t:
            if m1 <= parse_sheet_time(t) < m2:
                time_cols.append(col)

    # Fallback to all today date columns if no specific time slot matched
    if not time_cols:
        time_cols = [col for col in df.columns if str(df.iloc[0][col]).strip() == today_date_str]

    absent_uids = set()
    for col in time_cols:
        for idx in range(2, len(df)):
            val = str(df.iloc[idx][col]).strip().upper()
            if val == 'A':
                uid = str(df.iloc[idx][uid_col]).strip()
                if uid and uid != 'NAN':
                    absent_uids.add(uid)
    return absent_uids

def main():
    # 1. Fetch timetable dataframe & process today's scheduled lectures
    print("=== Step 1: Reading Timetable & Extracting Absent UIDs from DataFrames ===")
    tt = pd.read_csv('tt.csv')
    day = datetime.now().strftime('%A')
    today_date_str = f"{datetime.now().day}-{datetime.now().strftime('%b')}"

    today_tt = tt[tt['Day'] == day]
    print(f"Today is {day} ({today_date_str}). Found {len(today_tt)} scheduled lecture slots.")

    lecture_tasks = []
    for _, row in today_tt.iterrows():
        section = str(row['Section']).strip()
        group = str(row['Group']).strip()
        start_s = str(row['Start Time']).strip()
        end_s = str(row['End Time']).strip()

        if group == 'ALL':
            df_a = get_sheet_df(section, 'A')
            df_b = get_sheet_df(section, 'B')
            absent_a = extract_absent_uids(df_a, start_s, end_s, today_date_str)
            absent_b = extract_absent_uids(df_b, start_s, end_s, today_date_str)
            absent_uids = absent_a.union(absent_b)
        else:
            df_group = get_sheet_df(section, group)
            absent_uids = extract_absent_uids(df_group, start_s, end_s, today_date_str)

        print(f"  - [{section} Group {group}] {start_s} - {end_s} -> Absent UIDs count: {len(absent_uids)} ({sorted(list(absent_uids))})")

        lecture_tasks.append({
            'section': section,
            'group': group,
            'start_s': start_s,
            'end_s': end_s,
            'absent_uids': absent_uids
        })

    # 2. Portal Attendance Marking via Playwright
    print("\n=== Step 2: Launching Playwright & Marking Attendance on Portal ===")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # Set to True for headless mode
        context = browser.new_context()
        page = context.new_page()

        # Login
        print(f"Navigating to login page: {login_url}")
        page.goto(login_url)
        page.fill('#txtUserId', eid)
        page.click('#btnNext')
        page.wait_for_selector('#txtLoginPassword')
        page.fill('#txtLoginPassword', password)
        page.click('#btnLogin')
        page.wait_for_load_state('networkidle')
        print("Login successful.")

        # Navigate to attendance marking page
        print(f"Navigating to attendance page: {mark_attendance_url}")
        page.goto(mark_attendance_url)
        page.wait_for_load_state('networkidle')

        portal_date = f"{datetime.now().month}/{datetime.now().day}/{datetime.now().year}"

        for i, task in enumerate(lecture_tasks, start=1):
            sec = task['section']
            grp = task['group']
            start_s = task['start_s']
            end_s = task['end_s']
            absent_uids = task['absent_uids']

            print(f"\nProcessing Task {i}/{len(lecture_tasks)}: {sec} Group {grp} [{start_s} - {end_s}]")

            # Locate matching row in #gvSections
            rows = page.query_selector_all('#gvSections tr')
            target_row = None
            for r in rows:
                cells = r.query_selector_all('td')
                if cells and len(cells) >= 5:
                    r_sec = cells[1].inner_text().strip()
                    r_grp = cells[4].inner_text().strip()
                    if r_sec == sec and r_grp.lower() == grp.lower():
                        target_row = r
                        break

            if not target_row:
                print(f"  [WARNING] Row for {sec} Group {grp} not found on portal table!")
                continue

            # Click checkbox in cell 0 to expand row
            chk = target_row.query_selector('td:first-child input[type="checkbox"]')
            if chk:
                with page.expect_navigation(timeout=10000):
                    chk.click()
                page.wait_for_load_state('networkidle')
                time.sleep(1)

            # Select Date
            if page.query_selector('#ddlDate'):
                date_options = [o.get_attribute('value') for o in page.query_selector_all('#ddlDate option')]
                if portal_date in date_options:
                    page.select_option('#ddlDate', value=portal_date)
                elif len(date_options) > 1:
                    page.select_option('#ddlDate', index=1)
                page.wait_for_load_state('networkidle')
                time.sleep(1)

            # Select Time slot
            if page.query_selector('#ddlTime'):
                time_opts = page.query_selector_all('#ddlTime option')
                matched_val = None
                parsed_target = start_s.split()[0]  # e.g., '12:10' from '12:10 PM'
                for opt in time_opts:
                    txt = opt.inner_text().strip()
                    val = opt.get_attribute('value')
                    if parsed_target in txt and val:
                        matched_val = val
                        break
                if matched_val:
                    page.select_option('#ddlTime', value=matched_val)
                elif len(time_opts) > 1:
                    page.select_option('#ddlTime', index=1)
                time.sleep(1)

            # Click Show button
            if page.query_selector('#btnShow'):
                page.click('#btnShow')
                page.wait_for_load_state('networkidle')
                time.sleep(2)

            # Uncheck absent UIDs
            student_checkboxes = page.query_selector_all('input[type="checkbox"][id*="chkPresent"]')
            for cb in student_checkboxes:
                # Find parent row text or attribute to check UID
                row_txt = cb.evaluate('el => el.closest("tr") ? el.closest("tr").innerText : ""')
                for uid in absent_uids:
                    if uid in row_txt:
                        if cb.is_checked():
                            cb.uncheck()
                            print(f"  Unchecked absent UID: {uid}")

            # Lecture selection
            lecture_num = random.randint(1, 15) if sec.startswith('25') else random.randint(1, 8)
            print(f"  Random lecture selected: {lecture_num}")
            if page.query_selector('#ddlLecture'):
                lecture_opts = [o.get_attribute('value') for o in page.query_selector_all('#ddlLecture option') if o.get_attribute('value')]
                if str(lecture_num) in lecture_opts:
                    page.select_option('#ddlLecture', value=str(lecture_num))

            print(f"  [SUCCESS] Completed preparation for {sec} Group {grp} [{start_s}].")

        print("\n=== Automation completed! Closing browser. ===")
        time.sleep(2)
        browser.close()

if __name__ == '__main__':
    main()