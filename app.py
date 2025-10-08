
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Course Co‑Enrollment Explorer", layout="wide")

@st.cache_data
def load_data(file, sheet=None):
    if isinstance(file, str):
        # local path
        df = pd.read_excel(file, sheet_name=sheet or 0)
    else:
        df = pd.read_excel(file, sheet_name=sheet or 0)
    # standardize column names
    df.columns = [c.strip() for c in df.columns]
    # enforce required columns
    required = {"Student No", "Course Name"}
    missing = required - set(df.columns)
    if missing:
        st.error(f"Missing required columns: {missing}. Make sure your file has at least 'Student No' and 'Course Name'.")
        st.stop()
    # clean types
    df["Student No"] = df["Student No"].astype(str)
    return df

def co_enrollment(df, chosen_course):
    # students in chosen course
    students = (
        df.loc[df["Course Name"] == chosen_course, "Student No"]
        .dropna()
        .astype(str)
        .unique()
    )
    selected_count = len(students)

    # other courses those students take
    co = (
        df[df["Student No"].isin(students)]
        .loc[df["Course Name"] != chosen_course, ["Course Name", "Student No"]]
        .drop_duplicates()
        .groupby("Course Name")["Student No"]
        .nunique()
        .sort_values(ascending=False)
        .rename("# Common Students")
    )
    return selected_count, pd.Series(students, name="Student No"), co

st.title("📊 Course Co‑Enrollment Explorer")

with st.sidebar:
    st.header("⚙️ Data Input")
    uploaded = st.file_uploader("Upload Excel (.xlsx)", type=["xlsx"])
    sheet = st.text_input("Sheet name (optional)", value="Sheet1")
    use_sample = st.checkbox("Use bundled sample (Engineering.xlsx)", value=not bool(uploaded))

if uploaded:
    df = load_data(uploaded, sheet or None)
elif use_sample:
    df = load_data("Engineering.xlsx", sheet or None)
else:
    st.info("Please upload an Excel file or check 'Use bundled sample'.")
    st.stop()

# Optional high-level filters (if present in data)
with st.sidebar:
    st.header("🔎 Filters (optional)")
    def add_filter(col_name, label=None):
        if col_name in df.columns:
            values = ["(All)"] + sorted([str(x) for x in df[col_name].dropna().unique()])
            return st.selectbox(label or col_name, values, index=0)
        return None

    academic_year = add_filter("Academic Year")
    level_name = add_filter("Level Name")
    specialization = add_filter("Specialization Name")
    section_no = add_filter("Section No")

# Apply filters
fdf = df.copy()
if academic_year and academic_year != "(All)":
    fdf = fdf[fdf["Academic Year"].astype(str) == academic_year]
if level_name and level_name != "(All)":
    fdf = fdf[fdf["Level Name"].astype(str) == level_name]
if specialization and specialization != "(All)":
    fdf = fdf[fdf["Specialization Name"].astype(str) == specialization]
if section_no and section_no != "(All)":
    # Normalize section to string for comparison
    fdf = fdf[fdf["Section No"].astype(str) == section_no]

# Guard: ensure columns exist
if "Course Name" not in fdf.columns or fdf["Course Name"].dropna().empty:
    st.error("No courses found after applying filters. Adjust filters or data.")
    st.stop()

# Course selector
courses = sorted([c for c in fdf["Course Name"].dropna().unique()])
chosen_course = st.selectbox("🎯 Select a course", options=courses)

# Compute report
selected_count, student_list, co_table = co_enrollment(fdf, chosen_course)

# Top metrics
left, right = st.columns(2)
with left:
    st.metric("Students in selected course", selected_count)
with right:
    st.metric("Distinct courses in co‑enrollment", int(co_table.shape[0]))

# Visuals
st.subheader("📈 Co‑enrolled courses by common students")
if co_table.empty:
    st.info("No other courses found for these students (or filters removed them).")
else:
    st.bar_chart(co_table)
    st.dataframe(co_table.reset_index(), use_container_width=True)

# Students list
with st.expander("👥 View students in selected course"):
    st.dataframe(student_list.to_frame(), use_container_width=True)

# Downloads
st.subheader("⬇️ Export")
col1, col2 = st.columns(2)
with col1:
    st.download_button(
        "Download co‑enrollment table (CSV)",
        co_table.reset_index().to_csv(index=False).encode("utf-8"),
        file_name="co_enrollment_report.csv",
        mime="text/csv",
    )
with col2:
    st.download_button(
        "Download student list (CSV)",
        student_list.to_csv(index=False).encode("utf-8"),
        file_name="students_in_selected_course.csv",
        mime="text/csv",
    )

st.caption("Tip: Use the sidebar filters to slice by Academic Year, Level, Specialization, or Section.")
