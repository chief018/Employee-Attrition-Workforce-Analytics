# Employee Attrition & Workforce Analytics using Python

## Problem statement
A company is experiencing employee turnover and wants to understand the factors associated with employee attrition. This project analyses employee-related data, identifies patterns in workforce behaviour and explores factors that may be associated with employee retention.

## Objectives
- Measure the overall employee attrition rate.
- Compare attrition across departments and job roles.
- Explore overtime, monthly income, job satisfaction, work-life balance, age and distance-from-home patterns.
- Compare employees who left with employees who stayed.
- Check data quality, distributions, outliers and numeric relationships.
- Translate descriptive findings into evidence-based retention questions and actions.

## Dataset
The included dataset is `Data/WA_Fn-UseC_-HR-Employee-Attrition.csv`. It contains 1,470 employee records and 35 source columns, including the `Attrition` Yes/No outcome. The script validates the required columns before analysing the file.

**Data dictionary note:** A separate data dictionary was not included with the uploaded materials. The program therefore keeps integer-coded fields such as `JobSatisfaction` and `WorkLifeBalance` as their original observed codes and does not invent labels for those codes. Add the authoritative data dictionary before assigning semantic labels to coded values.

## Technologies
Python, pandas, NumPy, Matplotlib, Seaborn and SciPy. Excel input is supported through openpyxl and xlrd.

## Methodology
1. Automatically identify exactly one matching CSV or Excel worksheet in `Data` using the required employee-attrition columns.
2. Load and validate the dataset without modifying the original source.
3. Review dimensions, data types, missing values, exact duplicate rows and category frequencies.
4. Produce numerical summaries and IQR-based outlier checks for quantitative fields.
5. Calculate attrition rates for department, overtime, job role, satisfaction codes, work-life-balance codes, age groups, distance bands and other workforce segments.
6. Compare numerical characteristics of employees who left and stayed.
7. Use chi-square tests for categorical associations, Mann-Whitney U tests for quantitative group comparisons and a numeric correlation heatmap.
8. Save charts and machine-readable reports in `outputs`.

## Findings from the included dataset
The script was executed against the included CSV and produced these descriptive results:

- **Overall attrition:** 237 of 1,470 employees left, an attrition rate of **16.12%**. There are no missing cells and no exact duplicate rows.
- **Department:** Sales has the highest observed department attrition rate (**20.63%**, 92 of 446 employees), followed by Human Resources (19.05%) and Research & Development (13.84%).
- **Overtime:** attrition is **30.53%** for employees recorded as working overtime and **10.44%** for those not recorded as working overtime.
- **Monthly income:** the median is **3,202** for employees who left and **5,204** for employees who stayed. These differences may reflect role and job-level composition; they do not establish that income caused attrition.
- **Job satisfaction:** observed code 1 has a 22.84% attrition rate and code 4 has an 11.33% rate. The code labels are intentionally not interpreted without the dictionary.
- **Job role:** Sales Representative has the highest role-level rate (**39.76%**, 33 of 83); Research Director has the lowest (**2.50%**, 2 of 80).
- **Distance from home:** the median recorded distance is 9 for leavers and 7 for stayers. The correlation with the binary attrition flag is weak (Pearson r = **0.078**).
- **Age:** employees who left have a mean age of 33.6 years, compared with 37.6 years among those who stayed. The 18–25 age band has the highest rate (**35.77%**, 44 of 123).
- **Work-life balance:** observed code 1 has a 31.25% attrition rate, compared with 14.22% for code 3. The score labels are not inferred without a dictionary.

These findings are also written to `outputs/reports/eda_summary.md` by the script. All percentages are group-level descriptive rates, not causal effects.

## Business insights and recommended actions
- Review workload, scheduling and support in groups with elevated attrition. The overtime group has a materially higher observed rate, so compare hours, staffing levels and exit-interview feedback before changing policy.
- Review pay bands, role mix and internal progression. The income gap is descriptive and should be assessed alongside job role and job level rather than treated as an isolated cause.
- Prioritise retention conversations in roles with high observed attrition, especially where group sizes are sufficient to support a stable comparison.
- Review employee feedback for satisfaction and work-life-balance score groups. Obtain the authoritative codebook before naming or interpreting score levels.
- Monitor age and commuting-distance patterns as potential segmentation signals, not as causal explanations or grounds for individual decisions.

## Run in Visual Studio Code
Open this project folder in VS Code. Use the integrated terminal and run:

```bash
python -m pip install -r requirements.txt
python analysis.py
```

On Windows, `py` can be used instead of `python`:

```powershell
py -m pip install -r requirements.txt
py analysis.py
```

Place one matching employee-attrition dataset in the `Data` folder. The script supports delimited CSV files and Excel `.xlsx`/`.xls` workbooks. CSV delimiter detection is automatic. If more than one file or worksheet matches the required schema, the script stops with a clear error rather than choosing arbitrarily. A data-dictionary workbook can be stored alongside the dataset; sheets that do not match the required employee-attrition schema are ignored during dataset selection.

## Outputs
- `outputs/charts/`: 12 PNG charts saved at 220 DPI.
- `outputs/reports/data_quality_report.txt`: source data quality checks.
- `outputs/reports/eda_summary.md`: generated investigation findings, business insights and limitations.
- Other CSV reports: missing values, categorical frequencies, numerical summaries, group-level attrition rates, attrition comparisons, statistical tests, IQR outlier counts and correlation matrix.

## Limitations
- This is descriptive EDA. Relationships and statistical-test results do not establish causation.
- A separate data dictionary was not supplied; coded integer categories are presented as codes rather than assigned invented meanings.
- Very small groups can produce unstable percentages.
- This dataset does not directly measure all possible drivers of attrition, such as manager behaviour, external offers or personal circumstances.
- `EmployeeNumber` is treated as an identifier and is not analysed as a measured quantity.

## GitHub
Before publishing, check the dataset's licence and sharing terms and remove any confidential or personally identifying data if applicable.
