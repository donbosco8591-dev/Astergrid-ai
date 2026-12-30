import time

from ai_engine import (
    create_database,
    execute_safe_query,
    generate_sql
)

from natural_language_normalizer import (
    normalize_customer_question
)
from conditional_measurement_query_engine import (
    route_conditional_measurement
)
from natural_percentage_query_engine import (
    route_natural_percentage
)
from counting_safety_engine import (
    verify_counting_safety
)
from semantic_filter_safety_engine import (
    verify_semantic_filter
)

from query_router import route_question
from column_meaning_query_engine import route_column_meaning_question
from column_meaning_condition_engine import route_meaning_condition

from column_meaning_safety import (
    prepare_active_meanings,
    guard_reserved_meanings,
    guard_alias_fallback
)
from category_query_engine import route_category_question
from multi_query_engine import route_multi_question
from numeric_query_engine import route_numeric_question
from date_query_engine import route_date_question
from ranking_query_engine import route_ranking_question
from math_query_engine import route_math_question
from advanced_query_engine import route_advanced_question
from schema_query_engine import route_schema_question
from semantic_query_engine import route_semantic_question


def _clarification_hint(question, schema, df):
    """Ask for missing information in otherwise unmatched requests."""
    import re
    from query_router import is_numeric, normalize_text

    q = " ".join(question.casefold().strip().rstrip("?.!").split())
    names = {normalize_text(c["name"]) for c in schema}

    def choices(label, candidates):
        # Include column names only. Do not expose sample records in chat.
        options = [str(n) for n in candidates if 0 < len(str(n)) <= 48
                   and str(n).isprintable()][:4]
        return (" " + label + " include " + ", ".join(options) + ".") if options else ""

    def numeric():
        from analytics_engine import detect_identifiers

        identifiers = set(detect_identifiers(df))

        return [
            c["name"] for c in schema
            if is_numeric(c)
            and c["name"] not in identifiers
        ]

    simple = re.sub(
        r"^(?:please )?(?:tell me|give me|show me|show|calculate|find|compute) ",
        "", q, count=1
    )
    simple = re.sub(
        r"^what(?: is|'s) ", "", simple, count=1
    )
    simple = re.sub(r"^the ", "", simple, count=1)

    if re.fullmatch(
        r"(?:average|mean|sum|total|maximum|minimum|highest|lowest|min|max)"
        r"(?: (?:value|amount|of))?",
        simple
    ):
        if not numeric():
            return "No suitable numeric measurements were found. Please specify the exact column name."
        return (
            "Which numeric column should I use?"
            + choices("Available numeric columns", numeric())
        )

    if re.fullmatch(
        r"(?:how many|count|total number of|number of) "
        r"(?:customers|clients|employees|patients|students)"
        r"(?: are there| in the dataset)?",
        simple
    ):
        return (
            "Do you want to count all records or distinct individuals? "
            "For distinct individuals, please specify the identifier column."
        )

    missing = re.fullmatch(
        r"(?:average|mean|sum|total|minimum|maximum|highest|lowest)"
        r"(?: of)? ([a-z][a-z0-9_ ]{0,39})",
        simple
    )

    if missing:
        requested = normalize_text(missing.group(1))

        # Restrict this check to common missing metrics.
        known_metrics = {
            "salary", "revenue", "profit", "age",
            "income", "sales", "balance", "quantity",
            "price", "cost", "expenses"
        }

        if requested in known_metrics and requested not in names:
            return (
                "I could not find an exact column named "
                + requested + ". Which column should I use?"
                + choices("Available numeric columns", numeric())
            )

        matches = [
            c for c in schema
            if normalize_text(c["name"]) == requested
        ]

        if len(matches) > 1:
            return "Several columns match that name. Please specify an unambiguous column."

        if len(matches) == 1 and not is_numeric(matches[0]):
            return (
                "That column is not numeric. Please choose a numeric column."
                + choices("Available numeric columns", numeric())
            )

    def categories():
        return [c["name"] for c in schema if c["type"].upper() == "TEXT"]

    if re.fullmatch(r"how many (?:customers|clients|records|rows) (?:have|with) a loan", q):
        fields = [c["name"] for c in schema if "loan" in normalize_text(c["name"]).split()]
        if {"housing", "loan", "campaign", "pdays", "poutcome"} <= names:
            return "Do you mean a housing loan (housing) or a personal loan (loan)?"
        if len(fields) > 1:
            return "Which type of loan should I count?" + choices("Loan columns", fields)

    if re.fullmatch(
        r"(?:what is |show |give me )?(?:the )?(?:average|mean|sum|total|"
        r"maximum|minimum|highest|lowest)(?: (?:value|amount))?", q
    ) or re.fullmatch(
        r"how many (?:rows|records) have values? (?:greater than|less than|"
        r"equal to|above|below|at least|at most) -?[0-9]+(?:\.[0-9]+)?", q
    ):
        if not numeric():
            return "I could not find a numeric column. Which field should be numeric?"
        return "Which numeric column should I use?" + choices("Numeric columns", numeric())

    flag = re.fullmatch(
        r"(?:how many|what percentage of) (?:all )?(?:records|rows|customers|clients) "
        r"(?:are|have)(?: marked)? (yes|no)", q
    )
    if flag:
        value = flag.group(1)
        matches = []
        for name in categories():
            if any(isinstance(v, str) and v.strip().casefold() == value
                   for v in df[name].dropna().unique()):
                matches.append(name)
                if len(matches) == 4:
                    break
        if not matches:
            return f"I could not find a text field with '{value}'. Which field and value do you mean?"
        return f"Which column should I check for '{value}'?" + choices("Matching columns", matches)

    if re.fullmatch(r"which (?:category|value) (?:is most frequent|occurs most frequently)", q):
        if q.split()[1] not in names:
            return "Which column should I count categories in?" + choices("Text columns", categories())

    if re.fullmatch(r"how many (?:customers|clients|records|rows) are (?:successful|unsuccessful)", q):
        return "Which column and value define success in this dataset?"

    if re.fullmatch(
        r"which (?:group|category) has the (?:highest|lowest) (?:average|total|mean|sum)", q
    ):
        return ("Which column should I group by, and which metric should I use?"
                + choices("Text columns", categories()) + choices("Numeric columns", numeric()))
    return None


def verify_ai_semantics(question, schema, query):
    """Check a limited grammar of scalar requests against the entire AI SELECT.

    Unknown question forms keep their prior unverified status. For supported
    forms, decline any query outside the allowed shape, even if equivalent.
    This is separate from SQLite authorization and execution limits.
    """
    import re
    from query_router import is_numeric, quote_identifier

    unknown = "unverified_ai_query"
    text = " ".join(question.strip().rstrip("?!").split()).casefold()

    def column(term, numeric=False):
        def norm(name):
            return " ".join(str(name).casefold().replace("_", " ").split())
        matches = [c for c in schema if norm(c["name"]) == norm(term)]
        if len(matches) > 1:
            raise ValueError("Please clarify. Several columns match that name.")
        if not matches or (numeric and not is_numeric(matches[0])):
            return None
        name = matches[0]["name"]
        quoted = re.escape(quote_identifier(name))
        if re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", name):
            return "(?:" + quoted + "|" + re.escape(name) + ")"
        return quoted

    def field(term, numeric=False):
        exact = column(term, numeric)
        if exact:
            return exact
        if term.startswith("of "):
            return column(term[3:], numeric)
        return None

    prefix = r"(?:(?:what is|calculate|show|give me|find) (?:the )?)?"
    count = re.fullmatch(
        r"(?:how many (?:rows|records)(?: are there)?(?: (?:are )?in (?:this|the) dataset)?"
        r"|(?:count|number of|total number of) (?:rows|records))", text)
    distinct = re.fullmatch(
        r"(?:how many|count|number of) (?:unique|distinct) (.+?)(?: are there)?", text)
    agg = re.fullmatch(
        prefix + r"(average|mean|sum|total|minimum|maximum|min|max) (.+)", text)
    condition = ""
    if count:
        expression = r"COUNT\s*\(\s*(?:\*|1)\s*\)"
    elif distinct:
        term = distinct[1]
        key = column(term)
        if not key and term.endswith(" values"):
            key = column(term[:-7])
        if not key and term.endswith("ies"):
            key = column(term[:-3] + "y")
        if not key:
            return unknown
        expression = rf"COUNT\s*\(\s*DISTINCT\s+{key}\s*\)"
    elif agg:
        op = {"average": "AVG", "mean": "AVG", "sum": "SUM", "total": "SUM",
              "minimum": "MIN", "maximum": "MAX", "min": "MIN", "max": "MAX"}[agg[1]]
        term = agg[2]
        key = field(term, True)
        if not key:
            filtered = re.fullmatch(
                r"(.+?) where (.+?) (greater than|less than|at least|at most|equal to|>=|<=|>|<|=) "
                r"(-?[0-9]{1,16}(?:\.[0-9]{1,12})?)", term)
            product = re.fullmatch(r"(.+?) (?:multiplied by|times|\*) (.+)", term)
            if filtered:
                key = field(filtered[1], True)
                other = column(filtered[2], True)
                if not other:
                    return unknown
                comparator = {"greater than": ">", "less than": "<", "at least": ">=",
                              "at most": "<=", "equal to": "="}.get(filtered[3], filtered[3])
                condition = rf"\s+WHERE\s+{other}\s*{comparator}\s*{re.escape(filtered[4])}"
            elif product and op == "SUM":
                left, right = field(product[1], True), column(product[2], True)
                if left and right:
                    key = rf"{left}\s*\*\s*{right}"
        if not key:
            return unknown
        expression = rf"{op}\s*\(\s*{key}\s*\)"
    else:
        return unknown

    alias = r'(?:\s+AS\s+(?:[A-Za-z_][A-Za-z0-9_]*|"(?:[^"]|"")*"))?'
    shape = (rf'\s*SELECT\s+{expression}{alias}\s+FROM\s+(?:dataset|"dataset")'
             + condition + r'\s*;?\s*')
    if len(query) > 10000 or not re.fullmatch(shape, query, re.I | re.ASCII):
        raise ValueError(
            "Please clarify. I could not verify the calculation, column or filter. "
            "Please restate the operation using exact column names."
        )
    return "checked_scalar_query"


def _route_claim_check(question, schema):
    """Recalculate an explicit scalar request after a matching, unfiltered claim.

    Never strip arbitrary sentences or send the asserted number to SQLite.
    Return None for unrelated forms, and clarify if a recognized claim and
    request cannot be resolved to the same operation and column.
    """
    import re
    from query_router import is_numeric, quote_identifier, normalize_text

    text = " ".join(question.strip().split()).rstrip("?!." ).lower()
    parts = re.split(r"[.!?]\s+", text, maxsplit=1)
    if len(parts) != 2:
        return None
    claim, request = parts
    number = r"[+-]?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?"
    intro = (r"(?:(?:i think|i believe|assume|someone reported|"
             r"the report (?:claims|says|reports)) (?:that )?)?")
    aggregate = r"(total|sum|average|mean|maximum|minimum|max|min)"
    noun = r"([a-z0-9_][a-z0-9_ -]{0,94})"
    rows = re.fullmatch(intro + r"there are [0-9][0-9,]* (?:rows|records)", claim)
    metric = re.fullmatch(intro + r"(?:the )?" + aggregate + " " + noun
                          + r" (?:is|was|as) " + number, claim)
    note = re.fullmatch(r"(?:the )?(?:notes|report|summary) (?:contains?|mentions?) "
                        r"(?:a |an |the )?" + noun + " " + aggregate, claim)
    if not (rows or metric or note):
        return None
    if not re.match(r"(?:how many|what is|calculate|compute|verify|find|show)\b", request):
        return None

    def clarify():
        raise ValueError(
            "Please clarify. Ask for one calculation with the exact column name "
            "and any filters in a single sentence."
        )

    def resolve(term):
        matches = [c for c in schema if normalize_text(c["name"]) == normalize_text(term)]
        if len(matches) != 1 or not is_numeric(matches[0]):
            clarify()
        return matches[0]["name"]

    operations = {"total": "SUM", "sum": "SUM", "average": "AVG", "mean": "AVG",
                  "minimum": "MIN", "min": "MIN", "maximum": "MAX", "max": "MAX"}
    if rows:
        if not re.fullmatch(r"how many (?:records|rows) (?:are (?:actually )?"
                            r"(?:present|there|in (?:this|the) dataset)|exist)", request):
            clarify()
        expression = "COUNT(*)"
        operation = "count"
    else:
        kind, term = metric.groups() if metric else (note[2], note[1])
        start = r"(?:what is|calculate|compute|verify|find|show) (?:the )?"
        direct = re.fullmatch(start + r"actual " + aggregate + " " + noun, request)
        explicit = re.fullmatch(start + r"(?:actual )?" + aggregate
                                + r" using only (?:the )?" + noun + r" column", request)
        match = direct or explicit
        if not match or operations[kind] != operations[match[1]]:
            clarify()
        if direct and any(normalize_text(c["name"]) == normalize_text("actual " + match[2])
                          for c in schema):
            clarify()
        name = resolve(match[2])
        if name != resolve(term):
            clarify()
        func = operations[kind]
        operation = {"SUM": "sum", "AVG": "average", "MAX": "maximum", "MIN": "minimum"}[func]
        expression = f"{func}({quote_identifier(name)})"
    return {"method": "deterministic", "operation": operation,
            "query": f"SELECT {expression} AS Result FROM dataset"}


def analyze_question(df, question, column_meanings=None):

    start = time.monotonic()

    question = question.strip()

    if not question:
        raise ValueError("Please enter a question.")

    if len(question) > 2000:
        raise ValueError("Question exceeds allowed length.")

    original_question = question

    question = normalize_customer_question(
        original_question
    )

    if not question or len(question) > 2000:
        raise ValueError(
            "Please clarify. Enter a valid question."
        )

    from missing_marker_query_engine import (
        route_missing_marker_question
    )
    from ai_engine import MAX_RESULT_ROWS

    marker_result = route_missing_marker_question(
        question, df
    )

    if marker_result is not None:

        if df.empty:
            raise ValueError("Dataset contains no records.")

        rows = marker_result["rows"]
        limited_rows = rows[:MAX_RESULT_ROWS]

        return {
            "status": "success",
            "question": original_question,
            "method": "deterministic",
            "engine": "missing_marker",
            "operation": marker_result["operation"],
            "query": None,
            "calculation_engine": "pandas",
            "calculation_evidence": marker_result["description"],
            "dataset_records": len(df),
            "columns": marker_result["columns"],
            "rows": limited_rows,
            "returned_rows": len(limited_rows),
            "truncated": len(rows) > MAX_RESULT_ROWS,
            "tie_policy": None,
            "semantic_verification": "rule_based",
            "total_time_ms": round(
                (time.monotonic() - start) * 1000, 2
            )
        }

    conn, schema = create_database(df)

    try:

        column_meanings = prepare_active_meanings(
            column_meanings, schema
        )

        routes = []

        basic = route_question(question, schema)

        if basic["method"] == "deterministic":
            routes.append(("basic", basic))

        engines = [
            ("categorical", route_category_question),
            ("multiple_conditions", route_multi_question),
            ("numeric", route_numeric_question),
            ("date", route_date_question),
            ("ranking", route_ranking_question),
            ("mathematical", route_math_question)
        ]

        for name, engine in engines:

            route = engine(question, schema, df)

            if route is not None:
                routes.append((name, route))

        if column_meanings:
            guard_reserved_meanings(
                question, column_meanings
            )

            meaning_route = route_column_meaning_question(
                question, schema, column_meanings
            )

            if meaning_route is not None:
                routes.append(
                    ("column_meaning", meaning_route)
                )

        if column_meanings:
            conditional_meaning_route = route_meaning_condition(
                question, schema, df, column_meanings
            )

            if conditional_meaning_route is not None:
                routes.append(
                    ("column_meaning_condition",
                     conditional_meaning_route)
                )

        if not routes:
            import re

            from order_count_query_engine import (
                route_order_count_question
            )

            order_question = question
            confirmed_order_rows = False

            confirmation = re.fullmatch(
                r"(how many orders .+?)[?.!]\s*"
                r"(?:each|every) row represents "
                r"one (?:complete )?order[.!]?",
                question.strip(),
                re.IGNORECASE
            )

            if confirmation:
                order_question = confirmation.group(1)
                confirmed_order_rows = True

            order_route = route_order_count_question(
                order_question,
                schema,
                df,
                one_row_per_order=confirmed_order_rows
            )

            if order_route is not None:
                guard_alias_fallback(
                    question, column_meanings
                )

                routes.append(
                    ("order_count", order_route)
                )

            elif confirmed_order_rows:
                raise ValueError(
                    "Please clarify. This order calculation "
                    "is not supported with row confirmation."
                )

        if not routes:
            from automatic_identifier_query_engine import (
                route_automatic_identifier_question
            )

            identifier_route = route_automatic_identifier_question(
                question, schema, df, column_meanings
            )

            if identifier_route is not None:
                routes.append(
                    ("automatic_identifier", identifier_route)
                )

        if not routes:
            advanced = route_advanced_question(
                question, schema, df
            )

            if advanced is not None:
                routes.append(("advanced", advanced))

        if not routes:
            recalculation = _route_claim_check(question, schema)
            if recalculation is not None:
                routes.append(("claim_check", recalculation))

        if not routes:
            from automatic_measurement_query_engine import (
                route_automatic_measurement_question
            )

            measurement_route = route_automatic_measurement_question(
                question, schema, df, column_meanings
            )

            if measurement_route is not None:
                guard_alias_fallback(question, column_meanings)

                routes.append(
                    ("automatic_measurement", measurement_route)
                )

        if not routes:
            conditional_route = route_conditional_measurement(
                question, schema, df, column_meanings
            )

            if conditional_route is not None:
                guard_alias_fallback(
                    question, column_meanings
                )

                routes.append(
                    ("conditional_measurement", conditional_route)
                )

        if not routes:
            percentage_route = route_natural_percentage(
                question, schema, df, column_meanings
            )

            if percentage_route is not None:
                guard_alias_fallback(
                    question, column_meanings
                )

                routes.append(
                    ("natural_percentage", percentage_route)
                )

        if not routes:
            from entity_percentage_query_engine import (
                route_entity_percentage
            )

            entity_percentage = route_entity_percentage(
                question, schema, df, column_meanings
            )

            if entity_percentage is not None:
                guard_alias_fallback(
                    question, column_meanings
                )

                routes.append(
                    ("entity_percentage", entity_percentage)
                )

        if not routes:
            hint = _clarification_hint(question, schema, df)
            if hint:
                raise ValueError("Please clarify. " + hint)

            schema_route = route_schema_question(
                question, schema, df
            )

            if schema_route is not None:
                routes.append(("schema_aware", schema_route))

        if not routes:
            semantic_route = route_semantic_question(
                question, schema, df
            )

            if semantic_route is not None:
                routes.append(("semantic", semantic_route))

        if not routes:
            from generic_entity_count_engine import (
                route_generic_entity_count
            )

            generic_entity_route = route_generic_entity_count(
                question, schema, df, column_meanings
            )

            if generic_entity_route is not None:
                guard_alias_fallback(
                    question, column_meanings
                )

                routes.append(
                    ("generic_entity_count", generic_entity_route)
                )

        alias_engines = {
            "column_meaning",
            "column_meaning_condition"
        }

        if len(routes) == 1 and routes[0][0] in alias_engines:

            alias_query = routes[0][1]["query"]

            alternative_engines = [
                route_advanced_question,
                route_schema_question,
                route_semantic_question
            ]

            alternatives = [
                engine(question, schema, df)
                for engine in alternative_engines
            ]

            alternatives.append(
                _route_claim_check(question, schema)
            )

            for alternative in alternatives:

                if (
                    alternative is not None
                    and alternative["query"] != alias_query
                ):
                    raise ValueError(
                        "Please clarify. The question has "
                        "conflicting column interpretations."
                    )

        if len(routes) > 1:
            raise ValueError(
                "Multiple interpretations detected. "
                "Please clarify your question."
            )

        if routes:

            engine_name, route = routes[0]
            query = route["query"]
            method = "deterministic"
            operation = route["operation"]
            tie_policy = route.get("tie_policy")

        else:

            normalized = " ".join(
                question.lower().split()
            )

            if (
                normalized.startswith("which ")
                and (
                    "highest" in normalized
                    or "lowest" in normalized
                )
            ):
                raise ValueError(
                    "This ranking question contains unsupported "
                    "columns, conditions or wording. "
                    "Please specify one category, one numeric "
                    "column and the required aggregation."
                )

            guard_alias_fallback(
                question, column_meanings
            )

            query = generate_sql(question, schema)
            method = "ai"
            engine_name = "qwen"
            operation = None
            tie_policy = None

        if method == "ai":

            semantic_status = verify_ai_semantics(
                question, schema, query
            )

            count_status = verify_counting_safety(
                question, query
            )

            filter_status = verify_semantic_filter(
                question, schema, df, query
            )

            if filter_status is not None:
                semantic_status = filter_status

            # A count expression check alone does not
            # establish complete question correctness.

        else:
            semantic_status = "rule_based"
        result = execute_safe_query(conn, query)

        return {
            "status": "success",
            "question": original_question,
            "method": method,
            "engine": engine_name,
            "operation": operation,
            "query": query,
            "dataset_records": len(df),
            "columns": result["columns"],
            "rows": result["rows"],
            "returned_rows": result["returned_rows"],
            "truncated": result["truncated"],
            "tie_policy": tie_policy,
            "semantic_verification": semantic_status,
            "total_time_ms": round(
                (time.monotonic() - start) * 1000, 2
            )
        }

    finally:
        conn.close()
