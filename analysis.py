from pathlib import Path
import sys
import warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import chi2_contingency, mannwhitneyu

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "Data"
OUTPUT_DIR = ROOT / "outputs"
CHART_DIR = OUTPUT_DIR / "charts"
REPORT_DIR = OUTPUT_DIR / "reports"
REQUIRED_COLUMNS = {"Attrition", "Department", "OverTime", "MonthlyIncome", "JobSatisfaction", "JobRole", "DistanceFromHome", "Age", "WorkLifeBalance"}
ID_COLUMNS = {"EmployeeNumber"}
CONSTANT_COLUMNS = {"EmployeeCount", "StandardHours", "Over18"}
QUANTITATIVE_CANDIDATES = ["Age", "DailyRate", "DistanceFromHome", "HourlyRate", "MonthlyIncome", "MonthlyRate", "NumCompaniesWorked", "PercentSalaryHike", "TotalWorkingYears", "TrainingTimesLastYear", "YearsAtCompany", "YearsInCurrentRole", "YearsSinceLastPromotion", "YearsWithCurrManager"]


def find_dataset():
    candidates = sorted([p for p in DATA_DIR.iterdir() if p.is_file() and p.suffix.lower() in {".csv", ".xlsx", ".xls"}]) if DATA_DIR.exists() else []
    if not candidates:
        raise FileNotFoundError(f"No CSV or Excel dataset found in {DATA_DIR}. Place one dataset file in the Data folder.")
    matches = []
    inspected = []
    for path in candidates:
        try:
            if path.suffix.lower() == ".csv":
                header = pd.read_csv(path, sep=None, engine="python", nrows=0, encoding="utf-8-sig").columns
                missing = REQUIRED_COLUMNS - set(str(c).strip() for c in header)
                inspected.append((path.name, "CSV", missing))
                if not missing:
                    matches.append((path, None))
            else:
                book = pd.ExcelFile(path)
                for sheet in book.sheet_names:
                    header = pd.read_excel(path, sheet_name=sheet, nrows=0).columns
                    missing = REQUIRED_COLUMNS - set(str(c).strip() for c in header)
                    inspected.append((f"{path.name} [{sheet}]", "Excel", missing))
                    if not missing:
                        matches.append((path, sheet))
        except Exception as exc:
            inspected.append((path.name, f"Unreadable: {exc}", REQUIRED_COLUMNS))
    if len(matches) != 1:
        detail = "\n".join(f"- {name}: missing required columns {sorted(missing)} ({kind})" for name, kind, missing in inspected)
        if len(matches) > 1:
            selected = [f"{p.name}" + (f" [{s}]" if s else "") for p, s in matches]
            raise ValueError("Multiple dataset candidates match the required employee-attrition fields: " + ", ".join(selected) + ". Keep exactly one matching dataset in Data.")
        raise ValueError("Could not uniquely identify an employee-attrition dataset. Exactly one file/sheet must contain all required columns.\n" + detail)
    return matches[0]


def load_dataset(path, sheet):
    if path.suffix.lower() == ".csv":
        try:
            data = pd.read_csv(path, sep=None, engine="python", encoding="utf-8-sig")
        except UnicodeDecodeError:
            data = pd.read_csv(path, sep=None, engine="python", encoding="latin-1")
    else:
        data = pd.read_excel(path, sheet_name=sheet)
    data.columns = [str(c).strip() for c in data.columns]
    missing = REQUIRED_COLUMNS - set(data.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing)}")
    for column in data.select_dtypes(include="object").columns:
        data[column] = data[column].map(lambda value: value.strip() if isinstance(value, str) else value)
    if data.empty:
        raise ValueError("The selected dataset contains no records.")
    attrition_values = data["Attrition"].dropna().astype(str).str.strip().str.casefold().unique()
    if set(attrition_values) - {"yes", "no"} or data["Attrition"].isna().any():
        raise ValueError(f"Attrition must contain only Yes/No values and no missing values. Found: {sorted(attrition_values)}")
    for column in ["MonthlyIncome", "JobSatisfaction", "DistanceFromHome", "Age", "WorkLifeBalance"]:
        converted = pd.to_numeric(data[column], errors="coerce")
        if converted.isna().any():
            raise ValueError(f"Required analysis column '{column}' contains missing or non-numeric values.")
        data[column] = converted
    return data


def save_csv(data, name):
    data.to_csv(REPORT_DIR / name, index=False)


def grouped_attrition(data, column):
    result = data.groupby(column, dropna=False, observed=False).agg(
        employees=("AttritionFlag", "size"),
        attrition_count=("AttritionFlag", "sum"),
        attrition_rate_pct=("AttritionFlag", "mean")
    ).reset_index()
    result["attrition_rate_pct"] = result["attrition_rate_pct"] * 100
    return result.sort_values("attrition_rate_pct", ascending=False)


def save_bar(table, category, title, filename, xlabel=None):
    plot_data = table.copy()
    plot_data[category] = plot_data[category].astype(str)
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.barplot(data=plot_data, x=category, y="attrition_rate_pct", ax=ax, color="#4472C4")
    ax.set_title(title, weight="bold", pad=14)
    ax.set_xlabel(xlabel or category)
    ax.set_ylabel("Attrition rate (%)")
    ax.set_ylim(0, max(5, plot_data["attrition_rate_pct"].max() * 1.18))
    ax.tick_params(axis="x", rotation=30)
    for label in ax.get_xticklabels():
        label.set_ha("right")
    for container in ax.containers:
        ax.bar_label(container, fmt="%.1f%%", padding=3, fontsize=8)
    fig.tight_layout()
    fig.savefig(CHART_DIR / filename, dpi=220, bbox_inches="tight")
    plt.close(fig)


def run_analysis(data, dataset_name):
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    data = data.copy()
    data["AttritionFlag"] = data["Attrition"].astype(str).str.casefold().eq("yes").astype(int)
    total = len(data)
    left = int(data["AttritionFlag"].sum())
    stayed = total - left
    overall_rate = left / total * 100

    missing = data.isna().sum().rename("missing_count").to_frame()
    missing["missing_pct"] = missing["missing_count"] / total * 100
    missing.index.name = "column"
    save_csv(missing.reset_index(), "missing_values.csv")

    quality_lines = [
        "EMPLOYEE ATTRITION DATA QUALITY REPORT",
        f"Dataset: {dataset_name}",
        f"Rows: {total}",
        f"Columns: {len(data.columns) - 1}",
        f"Exact duplicate rows: {int(data.drop(columns=['AttritionFlag']).duplicated().sum())}",
        f"Missing cells: {int(data.drop(columns=['AttritionFlag']).isna().sum().sum())}",
        f"Attrition values: {data['Attrition'].value_counts(dropna=False).to_dict()}",
        "Column types:",
        data.drop(columns=["AttritionFlag"]).dtypes.astype(str).to_string(),
        "Missing values by column:",
        missing["missing_count"].to_string(),
        "",
        "No rows are deleted or overwritten by this analysis."
    ]
    (REPORT_DIR / "data_quality_report.txt").write_text("\n".join(quality_lines), encoding="utf-8")

    numeric_columns = data.select_dtypes(include=np.number).columns.tolist()
    numeric_columns = [c for c in numeric_columns if c not in ID_COLUMNS and c not in CONSTANT_COLUMNS and c != "AttritionFlag"]
    numeric_summary = data[numeric_columns].describe().T.reset_index().rename(columns={"index": "variable"})
    save_csv(numeric_summary, "numeric_summary.csv")

    categorical_columns = [c for c in data.select_dtypes(exclude=np.number).columns if c not in ID_COLUMNS and c not in CONSTANT_COLUMNS]
    categorical_rows = []
    for column in categorical_columns:
        counts = data[column].fillna("<MISSING>").astype(str).value_counts(dropna=False)
        for value, count in counts.items():
            categorical_rows.append({"variable": column, "category": value, "count": int(count), "percentage": count / total * 100})
    save_csv(pd.DataFrame(categorical_rows), "categorical_frequency.csv")

    quantitative = [c for c in QUANTITATIVE_CANDIDATES if c in data.columns and pd.api.types.is_numeric_dtype(data[c])]
    outlier_rows = []
    for column in quantitative:
        series = data[column].dropna()
        q1, q3 = series.quantile([0.25, 0.75])
        iqr = q3 - q1
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        outlier_rows.append({"variable": column, "q1": q1, "q3": q3, "iqr": iqr, "lower_fence": low, "upper_fence": high, "outlier_count": int(((series < low) | (series > high)).sum()), "outlier_pct": float(((series < low) | (series > high)).mean() * 100)})
    save_csv(pd.DataFrame(outlier_rows), "outlier_summary.csv")

    group_columns = ["Department", "OverTime", "JobRole", "JobSatisfaction", "WorkLifeBalance", "Age", "DistanceFromHome", "BusinessTravel", "MaritalStatus", "JobLevel", "StockOptionLevel"]
    group_tables = {}
    for column in group_columns:
        if column in data.columns:
            table = grouped_attrition(data, column)
            group_tables[column] = table
            save_csv(table, f"attrition_by_{column.lower()}.csv")

    age_bins = [17, 25, 35, 45, 55, 100]
    age_labels = ["18-25", "26-35", "36-45", "46-55", "56+"]
    data["AgeBand"] = pd.cut(data["Age"], bins=age_bins, labels=age_labels, include_lowest=True)
    age_table = grouped_attrition(data, "AgeBand")
    save_csv(age_table, "attrition_by_age_band.csv")

    distance_bins = [0, 5, 10, 15, 20, np.inf]
    distance_labels = ["1-5", "6-10", "11-15", "16-20", "21+"]
    data["DistanceBand"] = pd.cut(data["DistanceFromHome"], bins=distance_bins, labels=distance_labels, include_lowest=True)
    distance_table = grouped_attrition(data, "DistanceBand")
    save_csv(distance_table, "attrition_by_distance_band.csv")

    comparison_columns = [c for c in quantitative if c in data.columns]
    comparison = data.groupby("Attrition")[comparison_columns].agg(["count", "mean", "median", "std"]).T
    comparison.to_csv(REPORT_DIR / "attrition_numeric_comparison.csv")

    test_rows = []
    for column in ["Department", "OverTime", "JobRole", "JobSatisfaction", "WorkLifeBalance", "BusinessTravel", "MaritalStatus"]:
        if column in data.columns:
            table = pd.crosstab(data[column], data["Attrition"])
            if table.shape[0] > 1 and table.shape[1] > 1:
                chi2, p_value, dof, _ = chi2_contingency(table)
                n = table.to_numpy().sum()
                denominator = min(table.shape[0] - 1, table.shape[1] - 1)
                cramer_v = float(np.sqrt(chi2 / (n * denominator))) if denominator > 0 else np.nan
                test_rows.append({"variable": column, "test": "Chi-square independence", "statistic": chi2, "degrees_of_freedom": dof, "p_value": p_value, "effect_size_cramers_v": cramer_v})
    numeric_test_rows = []
    for column in quantitative:
        yes = data.loc[data["AttritionFlag"].eq(1), column].dropna()
        no = data.loc[data["AttritionFlag"].eq(0), column].dropna()
        if len(yes) > 0 and len(no) > 0:
            stat, p_value = mannwhitneyu(yes, no, alternative="two-sided")
            numeric_test_rows.append({"variable": column, "test": "Mann-Whitney U", "left_median": yes.median(), "stayed_median": no.median(), "statistic": stat, "p_value": p_value})
    save_csv(pd.DataFrame(test_rows), "categorical_association_tests.csv")
    save_csv(pd.DataFrame(numeric_test_rows), "numeric_group_tests.csv")

    fig, ax = plt.subplots(figsize=(7, 5))
    sns.countplot(data=data, x="Attrition", order=["No", "Yes"], ax=ax, color="#4472C4")
    ax.set_title(f"Employee Attrition Overview (Rate: {overall_rate:.1f}%)", weight="bold")
    ax.set_xlabel("Attrition")
    ax.set_ylabel("Number of employees")
    for container in ax.containers:
        ax.bar_label(container, padding=3)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "01_overall_attrition.png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    save_bar(group_tables["Department"], "Department", "Attrition Rate by Department", "02_department_attrition_rate.png")
    save_bar(group_tables["OverTime"], "OverTime", "Attrition Rate by Overtime Status", "03_overtime_attrition_rate.png")
    save_bar(group_tables["JobRole"], "JobRole", "Attrition Rate by Job Role", "04_job_role_attrition_rate.png")
    save_bar(group_tables["JobSatisfaction"], "JobSatisfaction", "Attrition Rate by Job Satisfaction Code", "06_job_satisfaction_attrition_rate.png", "Job satisfaction code")
    save_bar(group_tables["WorkLifeBalance"], "WorkLifeBalance", "Attrition Rate by Work-Life Balance Code", "07_worklife_balance_attrition_rate.png", "Work-life balance code")
    save_bar(age_table, "AgeBand", "Attrition Rate by Age Group", "08_age_band_attrition_rate.png", "Age group (years)")
    save_bar(distance_table, "DistanceBand", "Attrition Rate by Distance from Home", "09_distance_band_attrition_rate.png", "Distance from home (dataset units)")

    fig, ax = plt.subplots(figsize=(9, 6))
    sns.boxplot(data=data, x="Attrition", y="MonthlyIncome", order=["No", "Yes"], ax=ax, color="#9DBAD5")
    ax.set_title("Monthly Income by Attrition Status", weight="bold")
    ax.set_xlabel("Attrition")
    ax.set_ylabel("Monthly income (dataset units)")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "05_monthly_income_by_attrition.png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 6))
    sns.boxplot(data=data, x="Attrition", y="DistanceFromHome", order=["No", "Yes"], ax=ax, color="#9DBAD5")
    ax.set_title("Distance from Home by Attrition Status", weight="bold")
    ax.set_xlabel("Attrition")
    ax.set_ylabel("Distance from home (dataset units)")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "10_distance_by_attrition.png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 6))
    sns.histplot(data=data, x="Age", hue="Attrition", bins=18, multiple="stack", ax=ax)
    ax.set_title("Employee Age Distribution by Attrition Status", weight="bold")
    ax.set_xlabel("Age (years)")
    ax.set_ylabel("Number of employees")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "11_age_distribution.png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    corr_cols = [c for c in numeric_columns if data[c].nunique(dropna=True) > 1]
    corr_data = data[corr_cols + ["AttritionFlag"]].corr(numeric_only=True)
    corr_data.to_csv(REPORT_DIR / "numeric_correlation_matrix.csv")
    fig, ax = plt.subplots(figsize=(13, 10))
    sns.heatmap(corr_data, cmap="coolwarm", center=0, annot=True, fmt=".2f", linewidths=0.35, ax=ax, cbar_kws={"label": "Correlation"})
    ax.set_title("Correlation Heatmap: Numeric Variables and Attrition Flag", weight="bold", pad=14)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "12_correlation_heatmap.png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    def record(table, column):
        return table.sort_values("attrition_rate_pct", ascending=False).iloc[0]

    dept_top = record(group_tables["Department"], "Department")
    overtime = group_tables["OverTime"].set_index("OverTime")
    role_top = record(group_tables["JobRole"], "JobRole")
    role_low = group_tables["JobRole"].sort_values("attrition_rate_pct").iloc[0]
    satisfaction = group_tables["JobSatisfaction"].sort_values("JobSatisfaction")
    wlb = group_tables["WorkLifeBalance"].sort_values("WorkLifeBalance")
    income = data.groupby("Attrition")["MonthlyIncome"].agg(["count", "mean", "median"])
    age_stats = data.groupby("Attrition")["Age"].agg(["mean", "median"])
    distance_stats = data.groupby("Attrition")["DistanceFromHome"].agg(["mean", "median"])
    age_top = record(age_table, "AgeBand")
    distance_r = data[["DistanceFromHome", "AttritionFlag"]].corr().iloc[0, 1]
    satisfaction_text = "; ".join(f"code {r.JobSatisfaction}: {r.attrition_rate_pct:.1f}% (n={int(r.employees)})" for r in satisfaction.itertuples())
    wlb_text = "; ".join(f"code {r.WorkLifeBalance}: {r.attrition_rate_pct:.1f}% (n={int(r.employees)})" for r in wlb.itertuples())
    report = [
        "# Employee Attrition & Workforce Analytics using Python",
        "",
        "## Dataset snapshot",
        f"- Source file: `{dataset_name}`",
        f"- Employees: **{total:,}**; employees who left: **{left:,}**; employees who stayed: **{stayed:,}**.",
        f"- Overall attrition rate: **{overall_rate:.2f}%**.",
        f"- Exact duplicate rows: **{int(data.drop(columns=['AttritionFlag', 'AgeBand', 'DistanceBand']).duplicated().sum())}**; missing cells in source columns: **{int(data.drop(columns=['AttritionFlag', 'AgeBand', 'DistanceBand']).isna().sum().sum())}**.",
        "",
        "## Investigation findings",
        f"1. **Overall attrition:** {left} of {total} employees left ({overall_rate:.2f}%).",
        f"2. **Department:** {dept_top['Department']} has the highest department attrition rate at {dept_top['attrition_rate_pct']:.2f}% ({int(dept_top['attrition_count'])}/{int(dept_top['employees'])}).",
        f"3. **Overtime:** the attrition rate is {overtime.loc['Yes', 'attrition_rate_pct']:.2f}% for overtime = Yes and {overtime.loc['No', 'attrition_rate_pct']:.2f}% for overtime = No.",
        f"4. **Monthly income:** employees who left had a median monthly income of {income.loc['Yes', 'median']:,.0f} and mean of {income.loc['Yes', 'mean']:,.0f}; employees who stayed had a median of {income.loc['No', 'median']:,.0f} and mean of {income.loc['No', 'mean']:,.0f}.",
        f"5. **Job satisfaction:** attrition rates by observed satisfaction code: {satisfaction_text}. These are shown as codes because no data dictionary was supplied to define the scale labels.",
        f"6. **Job role:** {role_top['JobRole']} has the highest role-level attrition rate ({role_top['attrition_rate_pct']:.2f}%, n={int(role_top['employees'])}); {role_low['JobRole']} has the lowest ({role_low['attrition_rate_pct']:.2f}%, n={int(role_low['employees'])}).",
        f"7. **Distance from home:** employees who left had a median distance value of {distance_stats.loc['Yes', 'median']:.1f}, versus {distance_stats.loc['No', 'median']:.1f} for employees who stayed. Pearson correlation between distance and the binary attrition flag is {distance_r:.3f}, indicating a weak linear association in this dataset.",
        f"8. **Age:** employees who left had a mean age of {age_stats.loc['Yes', 'mean']:.1f} years versus {age_stats.loc['No', 'mean']:.1f} for those who stayed. The highest age-band attrition rate is {age_top['AgeBand']} at {age_top['attrition_rate_pct']:.2f}% (n={int(age_top['employees'])}).",
        f"9. **Work-life balance:** attrition rates by observed code: {wlb_text}. The scale labels are not inferred without a data dictionary.",
        "10. **Leavers versus stayers:** see `attrition_numeric_comparison.csv` for counts, means, medians and standard deviations for quantitative fields, and the group-level CSV files for categorical comparisons.",
        "",
        "## Business insights and recommended actions",
        f"- Review workload, scheduling and support in roles/departments with elevated observed attrition; overtime is associated with a much higher rate in this dataset ({overtime.loc['Yes', 'attrition_rate_pct']:.1f}% vs {overtime.loc['No', 'attrition_rate_pct']:.1f}%). Validate this with team-level workload and exit-interview evidence before changing policy.",
        f"- Examine pay bands, progression paths and role mix: median monthly income is {income.loc['Yes', 'median']:,.0f} among leavers and {income.loc['No', 'median']:,.0f} among stayers. This is descriptive and may reflect job level or role composition rather than a pay effect.",
        "- Prioritise retention conversations and manager follow-up in role groups with the highest observed attrition, while checking each group's sample size and operating context.",
        "- Review employee feedback on satisfaction and work-life balance by their original score codes; obtain the authoritative codebook before naming or interpreting score levels.",
        "- Segment retention monitoring by age band and commuting distance, but avoid treating demographic or distance patterns as causal explanations.",
        "",
        "## Methodology and limitations",
        "- Loaded the unique dataset file/sheet in `Data`; CSV delimiter detection is automatic. The source file is never modified.",
        "- Checked missing values, exact duplicate rows, types, categorical frequencies, numerical summaries, group attrition rates, IQR outliers, distribution plots and numeric correlations.",
        "- Used chi-square tests for categorical associations and Mann-Whitney U tests for quantitative group comparisons. Statistical association does not establish causation; p-values should be considered alongside effect sizes and sample sizes.",
        "- `EmployeeNumber` is treated as an identifier, and constant fields are excluded from correlation analysis. Integer-coded categories (including satisfaction and work-life balance) are retained as observed codes; their meanings are not decoded because no separate data dictionary was provided.",
        "- The data is a cross-sectional employee dataset. It does not establish why any individual left, nor does it provide direct evidence about managerial causes, external job opportunities or actual work schedules beyond the available fields.",
        "- All rates are descriptive proportions within each group. Very small groups can have unstable percentages.",
        "",
        "## Output files",
        "- `outputs/charts/`: high-resolution PNG charts.",
        "- `outputs/reports/`: data-quality report, summaries, group tables, tests, outlier report and correlation matrix."
    ]
    (REPORT_DIR / "eda_summary.md").write_text("\n".join(report), encoding="utf-8")
    print(f"Analysis completed successfully for {dataset_name}")
    print(f"Employees: {total}; attrition cases: {left}; attrition rate: {overall_rate:.2f}%")
    print(f"Charts saved: {len(list(CHART_DIR.glob('*.png')))}")
    print(f"Reports saved: {len(list(REPORT_DIR.iterdir()))}")
    print(f"Output directory: {OUTPUT_DIR}")


def main():
    warnings.filterwarnings("ignore", category=FutureWarning)
    try:
        dataset_path, sheet = find_dataset()
        dataset = load_dataset(dataset_path, sheet)
        source_name = dataset_path.name + (f" [{sheet}]" if sheet else "")
        run_analysis(dataset, source_name)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
