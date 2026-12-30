
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer,
    Table, TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.platypus import Image
import ollama

def generate_report(df, ml_metrics=None):

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4
    )

    styles = getSampleStyleSheet()
    elements = []

    # Report title
    elements.append(
        Paragraph("DataMind AI", styles["Title"])
    )

    elements.append(
        Paragraph(
            "Intelligent Data Analytics Report",
            styles["Heading2"]
        )
    )

    elements.append(Spacer(1, 20))

    # Dataset overview
    elements.append(
        Paragraph("1. Dataset Overview", styles["Heading2"])
    )

    overview = [
        ["Metric", "Value"],
        ["Total Rows", str(df.shape[0])],
        ["Total Columns", str(df.shape[1])],
        ["Missing Values", str(df.isnull().sum().sum())],
        ["Duplicate Rows", str(df.duplicated().sum())]
    ]

    table = Table(overview, colWidths=[220, 180])

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A5F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("BACKGROUND", (0, 1), (-1, -1), colors.whitesmoke),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10)
    ]))

    elements.append(table)
    elements.append(Spacer(1, 20))

    # Column information
    elements.append(
        Paragraph("2. Dataset Columns", styles["Heading2"])
    )

    for column in df.columns:
        elements.append(
            Paragraph(
                escape(f"{column}: {df[column].dtype}"),
                styles["Normal"]
            )
        )

    elements.append(Spacer(1, 20))

  
    # Statistical Analysis
    elements.append(
        Paragraph("3. Statistical Analysis", styles["Heading2"])
    )

    numeric_df = df.select_dtypes(include="number")

    if not numeric_df.empty:

        stats = [
            ["Column", "Mean", "Min", "Max", "Std Dev"]
        ]

        for col in numeric_df.columns:

            stats.append([
                Paragraph(escape(str(col)), styles["Normal"]),
                f"{numeric_df[col].mean():.2f}",
                f"{numeric_df[col].min():.2f}",
                f"{numeric_df[col].max():.2f}",
                f"{numeric_df[col].std():.2f}"
            ])

        stats_table = Table(
            stats,
            colWidths=[140, 75, 75, 75, 75],
            repeatRows=1
        )

        stats_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0),
             colors.HexColor("#1E3A5F")),
            ("TEXTCOLOR", (0, 0), (-1, 0),
             colors.white),
            ("GRID", (0, 0), (-1, -1),
             0.5, colors.grey),
            ("BACKGROUND", (0, 1), (-1, -1),
             colors.whitesmoke),
            ("ALIGN", (1, 1), (-1, -1), "CENTER")
        ]))

        elements.append(stats_table)

    else:
        elements.append(
            Paragraph(
                "No numerical columns available.",
                styles["Normal"]
            )
        )

    elements.append(Spacer(1, 20))

 
  
    # Data Visualization
    elements.append(
        Paragraph("4. Data Visualization", styles["Heading2"])
    )

    graph_columns = [
        col for col in numeric_df.columns
        if not str(col).lower().endswith("id")
    ]

    for col in graph_columns[:3]:

        values = numeric_df[col].dropna()

        if values.empty:
            continue

        fig, ax = plt.subplots(figsize=(7, 3.5))

        ax.hist(
            values,
            bins=10,
            color="#2563EB",
            edgecolor="black"
        )

        ax.set_title(f"Distribution of {col}")
        ax.set_xlabel(str(col))
        ax.set_ylabel("Frequency")

        fig.tight_layout()

        graph_buffer = BytesIO()

        fig.savefig(
            graph_buffer,
            format="png",
            dpi=150
        )

        plt.close(fig)
        graph_buffer.seek(0)

        elements.append(
            Image(graph_buffer, width=420, height=210)
        )

        elements.append(Spacer(1, 15))


   
    # Machine Learning Performance
    elements.append(
        Paragraph(
            "5. Machine Learning Performance",
            styles["Heading2"]
        )
    )

    if ml_metrics is not None:

        ml_table = [
            ["Metric", "Value"],
            ["R2 Score", f"{ml_metrics['R2 Score']:.4f}"],
            ["Mean Absolute Error", f"{ml_metrics['MAE']:.4f}"]
        ]

        ml_result_table = Table(
            ml_table,
            colWidths=[220, 180]
        )

        ml_result_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0),
             colors.HexColor("#1E3A5F")),
            ("TEXTCOLOR", (0, 0), (-1, 0),
             colors.white),
            ("GRID", (0, 0), (-1, -1),
             0.5, colors.grey)
        ]))

        elements.append(ml_result_table)

    else:
        elements.append(
            Paragraph(
                "No machine learning model trained.",
                styles["Normal"]
            )
        )

    elements.append(Spacer(1, 20))


   
    # AI Generated Insights
    elements.append(
        Paragraph("6. AI Generated Insights", styles["Heading2"])
    )

    try:
        summary = df.describe(include="all").to_string()

        prompt = f"""
        You are a professional data analyst.

        Dataset rows: {df.shape[0]}
        Dataset columns: {df.shape[1]}

        Statistical summary:
        {summary}

        Generate 5 short and useful insights.
        Use simple English.
        Use only the provided data.
        Do not invent numbers or facts.
        """

        response = ollama.chat(
            model="qwen2.5:3b",
            messages=[
                {"role": "user", "content": prompt}
            ],
            options={"temperature": 0}
        )

        insights = response["message"]["content"]

        for line in insights.splitlines():
            if line.strip():
                elements.append(
                    Paragraph(
                        escape(line.strip()),
                        styles["Normal"]
                    )
                )
                elements.append(Spacer(1, 6))

    except Exception:
        elements.append(
            Paragraph(
                "AI insights currently unavailable.",
                styles["Normal"]
            )
        )

    elements.append(Spacer(1, 20))


    # Footer text
    elements.append(
        Paragraph(
            "Automatically generated by DataMind AI",
            styles["Italic"]
        )
    )

    doc.build(elements)

    buffer.seek(0)

    return buffer.getvalue()
