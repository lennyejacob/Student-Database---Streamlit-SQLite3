
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
import sqlite3
import io

# --------------------------------------------------
# 1. STREAMLIT PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Student Dashboard",
    layout="wide"
)

st.title("Student Stat Dashboard")
st.header("Student Performance Overview")


# --------------------------------------------------
# 2. DATABASE CONNECTION AND TABLE CREATION
# --------------------------------------------------

conn = sqlite3.connect(
    "student_performance.db",
    check_same_thread=False
)

cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS student (
    student_id INTEGER PRIMARY KEY AUTOINCREMENT,
    gender TEXT,
    age INTEGER,
    hours_studied REAL,
    attendance REAL,
    sleep_hours REAL,
    parental_involvement TEXT,
    exam_score REAL,
    access_to_resources TEXT,
    motivation_level TEXT,
    performance_category TEXT
)
""")

conn.commit()


# --------------------------------------------------
# 3. INSERT CSV RECORDS INTO SQLITE DATABASE
# --------------------------------------------------

df_csv = pd.read_csv("StudentPerformanceFactors.csv")

tq_filler = df_csv["Teacher_Quality"].mode()
df_csv.fillna(tq_filler, inplace=True)

pel_filler = df_csv["Parental_Education_Level"].mode()
df_csv.fillna(pel_filler, inplace=True)

dfh_filler = df_csv["Distance_from_Home"].mode()
df_csv.fillna(dfh_filler, inplace=True)

# Generate performance category if not present
if "Performance_Category" not in df_csv.columns:

    df_csv["Performance_Category"] = pd.cut(
        df_csv["Exam_Score"],
        bins=[-np.inf, 60, 80, np.inf],
        labels=[
            "Needs Improvement",
            "Good",
            "Excellent"
        ],
        right=False
    ).astype(str)

cursor.execute("SELECT COUNT(*) FROM student")
count = cursor.fetchone()[0]

# Insert CSV records only if database is empty
if count == 0:

    for _, row in df_csv.iterrows():

        cursor.execute("""
        INSERT INTO student (
            gender, age, hours_studied, attendance,
            sleep_hours, parental_involvement, exam_score,
            access_to_resources, motivation_level,
            performance_category
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            row["Gender"],
            None,
            row["Hours_Studied"],
            row["Attendance"],
            row["Sleep_Hours"],
            row["Parental_Involvement"],
            row["Exam_Score"],
            row["Access_to_Resources"],
            row["Motivation_Level"],
            row["Performance_Category"]
        ))

    conn.commit()


# --------------------------------------------------
# 4. READ DATA FROM SQLITE DATABASE
# --------------------------------------------------

def get_students():

    return pd.read_sql_query(
        "SELECT * FROM student",
        conn
    )


df = get_students()


# --------------------------------------------------
# 5. SIDEBAR FILTERS
# --------------------------------------------------

st.sidebar.header("Filters")

gender_filter = st.sidebar.multiselect(
    "Gender",
    options=df["gender"].dropna().unique(),
    default=df["gender"].dropna().unique()
)

parental_filter = st.sidebar.multiselect(
    "Parental Involvement",
    options=df["parental_involvement"].dropna().unique(),
    default=df["parental_involvement"].dropna().unique()
)

resources_filter = st.sidebar.multiselect(
    "Access to Resources",
    options=df["access_to_resources"].dropna().unique(),
    default=df["access_to_resources"].dropna().unique()
)

motivation_filter = st.sidebar.multiselect(
    "Motivation Level",
    options=df["motivation_level"].dropna().unique(),
    default=df["motivation_level"].dropna().unique()
)


# --------------------------------------------------
# 6. FILTER DATA
# --------------------------------------------------

filtered_df = df[
    (df["gender"].isin(gender_filter)) &
    (df["parental_involvement"].isin(parental_filter)) &
    (df["access_to_resources"].isin(resources_filter)) &
    (df["motivation_level"].isin(motivation_filter))
]


# --------------------------------------------------
# 7. DISPLAY PERFORMANCE METRICS
# --------------------------------------------------

st.subheader("Student Performance Metrics")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Average Exam Score",
    f"{filtered_df['exam_score'].mean():.2f}"
)

col2.metric(
    "Average Hours Studied",
    f"{filtered_df['hours_studied'].mean():.2f}"
)

col3.metric(
    "Average Attendance",
    f"{filtered_df['attendance'].mean():.2f}%"
)

col4.metric(
    "Average Sleep Hours",
    f"{filtered_df['sleep_hours'].mean():.2f}"
)


# --------------------------------------------------
# 8. MATPLOTLIB VISUALIZATIONS
# --------------------------------------------------

st.subheader("Student Performance Visualizations")

col1, col2 = st.columns(2)

# Bar chart
with col1:

    st.write("Average Exam Score by Gender")

    avg_gender = filtered_df.groupby(
        "gender"
    )["exam_score"].mean()

    fig, ax = plt.subplots()

    ax.bar(avg_gender.index, avg_gender.values)

    ax.set_xlabel("Gender")
    ax.set_ylabel("Average Exam Score")

    st.pyplot(fig)
    plt.close(fig)


# Pie chart
with col2:

    st.write("Performance Category Distribution")

    category_counts = filtered_df[
        "performance_category"
    ].value_counts()

    fig, ax = plt.subplots()

    if len(category_counts) > 0:

        ax.pie(
            category_counts,
            labels=category_counts.index,
            autopct="%1.1f%%",
            startangle=90
        )

    st.pyplot(fig)
    plt.close(fig)


col1, col2 = st.columns(2)

# Histogram
with col1:

    st.write("Distribution of Exam Scores")

    fig, ax = plt.subplots()

    ax.hist(
        filtered_df["exam_score"].dropna(),
        bins=20,
        edgecolor="black"
    )

    ax.set_xlabel("Exam Score")
    ax.set_ylabel("Frequency")

    st.pyplot(fig)
    plt.close(fig)


# Scatter plot
with col2:

    st.write("Hours Studied vs Exam Score")

    fig, ax = plt.subplots()

    ax.scatter(
        filtered_df["hours_studied"],
        filtered_df["exam_score"],
        alpha=0.7
    )

    ax.set_xlabel("Hours Studied")
    ax.set_ylabel("Exam Score")

    st.pyplot(fig)
    plt.close(fig)


# --------------------------------------------------
# 9. PARENTAL INVOLVEMENT SUMMARY
# --------------------------------------------------

st.subheader("Average Exam Scores by Parental Involvement")

parental_avg = filtered_df.groupby(
    "parental_involvement"
)["exam_score"].mean().reset_index()

st.dataframe(
    parental_avg,
    use_container_width=True
)


# --------------------------------------------------
# 10. NUMPY AND PANDAS DATA ANALYSIS
# --------------------------------------------------

st.header("Data Analysis")

# Display first 10 records
st.subheader("First 10 Records")

st.dataframe(
    df.head(10),
    use_container_width=True
)


# Display dataframe information
st.subheader("Dataset Information")

buffer = io.StringIO()

df.info(buf=buffer)

st.text(buffer.getvalue())


# Mean, median and standard deviation
st.subheader("Exam Score Statistics")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Mean",
    f"{np.mean(df['exam_score']):.2f}"
)

col2.metric(
    "Median",
    f"{np.median(df['exam_score']):.2f}"
)

col3.metric(
    "Standard Deviation",
    f"{np.std(df['exam_score']):.2f}"
)


# Minimum and maximum hours studied
st.subheader("Study Hours Analysis")

col1, col2 = st.columns(2)

col1.metric(
    "Minimum Hours Studied",
    f"{np.min(df['hours_studied']):.2f}"
)

col2.metric(
    "Maximum Hours Studied",
    f"{np.max(df['hours_studied']):.2f}"
)


# Number of students scoring above 80
above_80 = np.sum(df["exam_score"] > 80)

st.metric(
    "Students Scoring Above 80",
    int(above_80)
)


# Study efficiency
df["study_efficiency"] = np.where(
    df["hours_studied"] > 0,
    df["exam_score"] / df["hours_studied"],
    np.nan
)


# Performance category using Pandas
df["performance_category"] = pd.cut(
    df["exam_score"],
    bins=[-np.inf, 60, 80, np.inf],
    labels=[
        "Needs Improvement",
        "Good",
        "Excellent"
    ],
    right=False
)


st.subheader("Study Efficiency and Performance Category")

st.dataframe(
    df[
        [
            "student_id",
            "hours_studied",
            "exam_score",
            "study_efficiency",
            "performance_category"
        ]
    ],
    use_container_width=True
)


# --------------------------------------------------
# 11. DOWNLOAD FILTERED DATASET
# --------------------------------------------------

st.subheader("Download Student Data")

csv = filtered_df.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    "Download CSV",
    data=csv,
    file_name="student_performance.csv",
    mime="text/csv"
)


# --------------------------------------------------
# 12. DATABASE CRUD OPERATIONS
# --------------------------------------------------

st.header("Student Database Management")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Add Student",
    "View Students",
    "Update Student",
    "Delete Student",
    "Search Student"
])


# --------------------------------------------------
# CREATE: ADD STUDENT
# --------------------------------------------------

with tab1:

    st.subheader("Add New Student")

    with st.form("add_student_form"):

        gender = st.selectbox(
            "Gender",
            ["Male", "Female", "Other"]
        )

        age = st.number_input(
            "Age",
            min_value=1,
            max_value=100,
            value=18
        )

        hours = st.number_input(
            "Hours Studied",
            min_value=0.0,
            value=5.0
        )

        attendance = st.number_input(
            "Attendance (%)",
            min_value=0.0,
            max_value=100.0,
            value=80.0
        )

        sleep = st.number_input(
            "Sleep Hours",
            min_value=0.0,
            value=7.0
        )

        parental = st.selectbox(
            "Parental Involvement",
            ["Low", "Medium", "High"]
        )

        score = st.number_input(
            "Exam Score",
            min_value=0.0,
            max_value=100.0,
            value=60.0
        )

        resources = st.selectbox(
            "Access to Resources",
            ["Low", "Medium", "High", "Not specified"]
        )

        motivation = st.selectbox(
            "Motivation Level",
            ["Low", "Medium", "High", "Not specified"]
        )

        submitted = st.form_submit_button("Add Student")

        if submitted:

            if score >= 80:
                category = "Excellent"

            elif score >= 60:
                category = "Good"

            else:
                category = "Needs Improvement"

            cursor.execute("""
            INSERT INTO student (
                gender, age, hours_studied, attendance,
                sleep_hours, parental_involvement, exam_score,
                access_to_resources, motivation_level,
                performance_category
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                gender,
                age,
                hours,
                attendance,
                sleep,
                parental,
                score,
                resources,
                motivation,
                category
            ))

            conn.commit()

            st.success(
                f"Student added successfully! ID: {cursor.lastrowid}"
            )


# --------------------------------------------------
# READ: VIEW ALL STUDENTS
# --------------------------------------------------

with tab2:

    st.subheader("All Student Records")

    students = get_students()

    st.dataframe(
        students,
        use_container_width=True
    )

    st.write("Total Students:", len(students))


# --------------------------------------------------
# UPDATE: MODIFY STUDENT
# --------------------------------------------------

with tab3:

    st.subheader("Update Student Details")

    update_id = st.number_input(
        "Enter Student ID to Update",
        min_value=1,
        step=1,
        key="update_id"
    )

    cursor.execute(
        "SELECT * FROM student WHERE student_id = ?",
        (update_id,)
    )

    record = cursor.fetchone()

    if record:

        with st.form("update_student_form"):

            gender_options = ["Male", "Female", "Other"]

            gender = st.selectbox(
                "Gender",
                gender_options,
                index=gender_options.index(record[1])
                if record[1] in gender_options else 0
            )

            age = st.number_input(
                "Age",
                min_value=1,
                max_value=100,
                value=int(record[2]) if record[2] is not None else 18
            )

            hours = st.number_input(
                "Hours Studied",
                min_value=0.0,
                value=float(record[3])
            )

            attendance = st.number_input(
                "Attendance",
                min_value=0.0,
                max_value=100.0,
                value=float(record[4])
            )

            sleep = st.number_input(
                "Sleep Hours",
                min_value=0.0,
                value=float(record[5])
            )

            parental_options = ["Low", "Medium", "High"]

            parental = st.selectbox(
                "Parental Involvement",
                parental_options,
                index=parental_options.index(record[6])
                if record[6] in parental_options else 0
            )

            score = st.number_input(
                "Exam Score",
                min_value=0.0,
                max_value=100.0,
                value=float(record[7])
            )

            resources = st.text_input(
                "Access to Resources",
                value=record[8] or ""
            )

            motivation = st.text_input(
                "Motivation Level",
                value=record[9] or ""
            )

            update = st.form_submit_button("Update Student")

            if update:

                if score >= 80:
                    category = "Excellent"

                elif score >= 60:
                    category = "Good"

                else:
                    category = "Needs Improvement"

                cursor.execute("""
                UPDATE student
                SET gender=?, age=?, hours_studied=?,
                    attendance=?, sleep_hours=?,
                    parental_involvement=?, exam_score=?,
                    access_to_resources=?, motivation_level=?,
                    performance_category=?
                WHERE student_id=?
                """, (
                    gender,
                    age,
                    hours,
                    attendance,
                    sleep,
                    parental,
                    score,
                    resources,
                    motivation,
                    category,
                    update_id
                ))

                conn.commit()

                st.success(
                    "Student record updated successfully!"
                )

    else:

        st.warning("Student ID not found.")


# --------------------------------------------------
# DELETE: REMOVE STUDENT
# --------------------------------------------------

with tab4:

    st.subheader("Delete Student Record")

    with st.form("delete_student_form"):

        delete_id = st.number_input(
            "Enter Student ID to Delete",
            min_value=1,
            step=1
        )

        delete = st.form_submit_button("Delete Student")

        if delete:

            cursor.execute(
                "DELETE FROM student WHERE student_id = ?",
                (delete_id,)
            )

            conn.commit()

            if cursor.rowcount > 0:

                st.success("Student deleted successfully!")

            else:

                st.error("Student ID not found.")


# --------------------------------------------------
# SEARCH: FIND STUDENT
# --------------------------------------------------

with tab5:

    st.subheader("Search Student")

    with st.form("search_student_form"):

        search_id = st.number_input(
            "Enter Student ID",
            min_value=1,
            step=1
        )

        search = st.form_submit_button("Search")

        if search:

            cursor.execute(
                "SELECT * FROM student WHERE student_id = ?",
                (search_id,)
            )

            result = cursor.fetchone()

            if result:

                search_df = pd.DataFrame(
                    [result],
                    columns=[
                        "Student ID",
                        "Gender",
                        "Age",
                        "Hours Studied",
                        "Attendance",
                        "Sleep Hours",
                        "Parental Involvement",
                        "Exam Score",
                        "Access to Resources",
                        "Motivation Level",
                        "Performance Category"
                    ]
                )

                st.success("Student record found!")

                st.dataframe(
                    search_df,
                    use_container_width=True
                )

            else:

                st.error(
                    "No student found with this ID."
                )


# --------------------------------------------------
# 13. CLOSE DATABASE CONNECTION
# --------------------------------------------------

conn.close()
