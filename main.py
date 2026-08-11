cc2_url = "https://docs.google.com/spreadsheets/d/1x0ThNqrIiYtTRmpYa03D0o9pg1VlfgrVETSblxWUWJ4/"
adsa_url = "https://docs.google.com/spreadsheets/d/1OhawI8sLkgEv2PDeqf0SivL7vfgHur2hp4dGJIVsGPU/"
eid = "E19842"
password = "Derek@3017S"
login_url = "https://staff.cuchd.in/Login.aspx"
mark_attendance_url = "https://staff.cuchd.in/frmStudentAttendanceMultiple.aspx?type=etgkYfqBdH1fSfc255iYGw=="

import pandas as pd
from datetime import datetime

def parse_time(t_str):
    return datetime.strptime(t_str.strip(), '%I:%M %p')

def parse_sheet_time(t_str):
    h, m = map(int, t_str.strip().split(':'))
    if h < 8:  # Afternoon time slots (e.g. 1:55, 2:45, 1:05)
        h += 12
    return h * 60 + m

# 1. Fetch timetable dataframe
tt = pd.read_csv('tt.csv') 

# Get today's day and date string
day = datetime.now().strftime('%A')
today_date_str = f"{datetime.now().day}-{datetime.now().strftime('%b')}"

# Filter timetable for today
today_tt = tt[tt['Day'] == day]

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

def extract_attendance(df, start_s, end_s):
    t1 = parse_time(start_s)
    t2 = parse_time(end_s)
    m1 = t1.hour * 60 + t1.minute
    m2 = t2.hour * 60 + t2.minute

    # Identifier columns (UID, NAME) from Row 1
    id_cols = [col for col in df.columns if str(df.iloc[1][col]).strip().upper() in ['UID', 'NAME']]

    # Filter columns matching today's date and scheduled time slot window
    time_cols = []
    for col in df.columns:
        d = str(df.iloc[0][col]).strip()
        t = str(df.iloc[1][col]).strip()
        if d == today_date_str and ':' in t:
            if m1 <= parse_sheet_time(t) < m2:
                time_cols.append(col)

    # Fallback if no specific time matched but date matched
    if not time_cols:
        time_cols = [col for col in df.columns if str(df.iloc[0][col]).strip() == today_date_str]

    selected_cols = id_cols + time_cols
    res = df[selected_cols].copy()
    res.columns = df.iloc[1][selected_cols].values
    return res.iloc[2:].reset_index(drop=True)

# 2. Process timetable entries for today
for _, row in today_tt.iterrows():
    section = str(row['Section']).strip()
    group = str(row['Group']).strip()
    start_s = str(row['Start Time']).strip()
    end_s = str(row['End Time']).strip()

    if group == 'ALL':
        df_a = get_sheet_df(section, 'A')
        df_b = get_sheet_df(section, 'B')

        res_a = extract_attendance(df_a, start_s, end_s)
        res_b = extract_attendance(df_b, start_s, end_s)

        combined = pd.concat([res_a, res_b], ignore_index=True)
        print(f"\n--- Combined Attendance for {section} (Group ALL) [{start_s} - {end_s}] ({today_date_str}) ---")
        print(combined)
    else:
        df_group = get_sheet_df(section, group)
        res = extract_attendance(df_group, start_s, end_s)
        tab_name = get_tab_name(section, group)
        print(f"\n--- Attendance for {tab_name} [{start_s} - {end_s}] ({today_date_str}) ---")
        print(res)