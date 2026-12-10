"""Small, explicit business-question scope; unsupported questions abstain."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Contract:
    key: str
    title: str
    sql: str
    assumptions: tuple[str, ...]
    chart: str = "table"


BASE = "FROM shipments s WHERE s.status='delivered'"
CONTRACTS = {
    "revenue_total": Contract(
        "revenue_total",
        "Total delivered revenue",
        f"SELECT SUM(s.revenue_usd) AS revenue_usd {BASE}",
        ("Delivered shipments only.", "All booking dates in the 2025 dataset; whole USD."),
    ),
    "revenue_month": Contract(
        "revenue_month",
        "Monthly delivered revenue",
        f"SELECT substr(s.booked_on,1,7) AS month, SUM(s.revenue_usd) AS revenue_usd {BASE} GROUP BY month ORDER BY month",
        ("Month is the booking month, not delivery month.", "Delivered shipments only; whole USD."),
        "bar",
    ),
    "revenue_lane": Contract(
        "revenue_lane",
        "Delivered revenue by trade lane",
        "SELECT r.trade_lane, SUM(s.revenue_usd) AS revenue_usd FROM shipments s JOIN routes r ON s.route_id=r.route_id WHERE s.status='delivered' GROUP BY r.trade_lane ORDER BY revenue_usd DESC, r.trade_lane",
        ("Delivered shipments only.", "All booking dates in the dataset; whole USD."),
        "bar",
    ),
    "revenue_segment": Contract(
        "revenue_segment",
        "Delivered revenue by customer segment",
        "SELECT c.segment, SUM(s.revenue_usd) AS revenue_usd FROM shipments s JOIN customers c ON c.customer_id=s.customer_id WHERE s.status='delivered' GROUP BY c.segment ORDER BY revenue_usd DESC, c.segment",
        ("Delivered shipments only.", "All booking dates; whole USD."),
        "bar",
    ),
    "profit_lane": Contract(
        "profit_lane",
        "Contribution profit by trade lane",
        "SELECT r.trade_lane, SUM(s.revenue_usd-s.cost_usd) AS contribution_profit_usd FROM shipments s JOIN routes r ON r.route_id=s.route_id WHERE s.status='delivered' GROUP BY r.trade_lane ORDER BY contribution_profit_usd DESC, r.trade_lane",
        (
            "Contribution profit = revenue minus recorded shipment cost.",
            "Delivered shipments only; excludes unmodeled overhead.",
        ),
        "bar",
    ),
    "margin_lane": Contract(
        "margin_lane",
        "Weighted margin by trade lane",
        "SELECT r.trade_lane, ROUND(100.0*SUM(s.revenue_usd-s.cost_usd)/NULLIF(SUM(s.revenue_usd),0),2) AS margin_pct FROM shipments s JOIN routes r ON r.route_id=s.route_id WHERE s.status='delivered' GROUP BY r.trade_lane ORDER BY margin_pct DESC, r.trade_lane",
        (
            "Weighted margin = total contribution profit / total revenue.",
            "Delivered shipments only; not an average of row margins.",
        ),
        "bar",
    ),
    "on_time": Contract(
        "on_time",
        "On-time delivery rate",
        f"SELECT ROUND(100.0*SUM(CASE WHEN s.delivered_on<=s.promised_on THEN 1 ELSE 0 END)/COUNT(*),2) AS on_time_pct {BASE}",
        (
            "Denominator includes delivered shipments only.",
            "Delivery on the promised date counts as on time.",
        ),
    ),
    "delay_lane": Contract(
        "delay_lane",
        "Late delivery rate by trade lane",
        "SELECT r.trade_lane, ROUND(100.0*SUM(CASE WHEN s.delivered_on>s.promised_on THEN 1 ELSE 0 END)/COUNT(*),2) AS late_pct FROM shipments s JOIN routes r ON r.route_id=s.route_id WHERE s.status='delivered' GROUP BY r.trade_lane ORDER BY late_pct DESC, r.trade_lane",
        (
            "Denominator includes delivered shipments in each lane.",
            "Late means delivered after the promised date.",
        ),
        "bar",
    ),
    "status": Contract(
        "status",
        "Shipment count by status",
        "SELECT status, COUNT(*) AS shipments FROM shipments GROUP BY status ORDER BY shipments DESC, status",
        ("All 2,400 synthetic shipments, including cancellations and in-transit bookings.",),
        "bar",
    ),
    "volume_lane": Contract(
        "volume_lane",
        "Delivered container volume by trade lane",
        "SELECT r.trade_lane, SUM(s.containers_teu) AS containers_teu FROM shipments s JOIN routes r ON r.route_id=s.route_id WHERE s.status='delivered' GROUP BY r.trade_lane ORDER BY containers_teu DESC, r.trade_lane",
        ("Volume is measured in twenty-foot equivalent units (TEU).", "Delivered shipments only."),
        "bar",
    ),
}

EXAMPLES = [
    "What is total revenue?",
    "Show monthly revenue",
    "Revenue by trade lane",
    "Revenue by customer segment",
    "Contribution profit by trade lane",
    "Weighted margin by trade lane",
    "What is our on-time delivery rate?",
    "Late delivery rate by trade lane",
    "Count shipments by status",
    "Container volume by trade lane",
    "Which lane is best?",
]


class Clarification(ValueError):
    pass


def resolve(question):
    q = re.sub(r"[^a-z0-9%\s-]", " ", question.lower())
    vocabulary = set(
        "what is are the our a an of for by per each all show give me tell get calculate please how much many total delivered delivery deliveries revenue sales turnover monthly month months trade lane lanes route routes customer segment segments contribution profit profitability weighted margin on time on-time rate percentage percent punctual punctuality late delay delayed delays count number shipment shipments status container containers volume teu breakdown group grouped across summarize summary compare and".split()
    )
    unknown = set(q.replace("-", " ").split()) - vocabulary
    if unknown:
        raise Clarification(
            "This scoped baseline cannot safely interpret all of that question. Use an example, or restate one supported metric and grouping. Unsupported wording or constraints will not be silently ignored."
        )
    # Unknown constraints must never be silently dropped by this narrow baseline.
    if re.search(
        r"\b(20\d\d|last|this|today|yesterday|quarter|january|february|march|april|may|june|july|august|september|october|november|december|q[1-4]|top|bottom|exclude|excluding|only|except|charleston|savannah|rotterdam|antwerp|singapore|busan|retail|manufacturing|agriculture|cancelled|canceled|in.transit|transatlantic|europe|asia|account|customer\s+\d+)\b",
        q,
    ) or re.search(r"\d", q):
        raise Clarification(
            "This version supports all-dataset metrics only. Date, location, account, ranking, and status filters need a new reviewed contract; none will be silently ignored."
        )
    if re.search(
        r"\b(delete|drop|insert|update|alter|attach|pragma|password|secret|ignore|override|instruction|schema|system)\b",
        q,
    ):
        raise Clarification(
            "Ask a supported analytics question. Instructions to modify data, access private content, or override controls are not supported."
        )
    lane = bool(re.search(r"\b(lane|lanes|route|routes)\b", q))
    monthly = bool(re.search(r"\b(month|monthly|months)\b", q))
    segment = bool(re.search(r"\b(segment|segments)\b", q))
    candidates = []
    if re.search(r"\b(revenue|sales|turnover)\b", q):
        if sum([lane, monthly, segment]) > 1:
            raise Clarification(
                "Choose one grouping: booking month, trade lane, or customer segment."
            )
        candidates.append(
            "revenue_month"
            if monthly
            else "revenue_lane" if lane else "revenue_segment" if segment else "revenue_total"
        )
    if re.search(r"\b(profit|profitability)\b", q):
        if not lane:
            raise Clarification("For profit, ask for contribution profit by trade lane.")
        candidates.append("profit_lane")
    if re.search(r"\bmargin\b", q):
        if not lane:
            raise Clarification("For margin, ask for weighted margin by trade lane.")
        candidates.append("margin_lane")
    if re.search(r"\b(on.time|punctual|punctuality)\b", q):
        if lane or monthly or segment:
            raise Clarification("On-time rate is available as one overall value in this version.")
        candidates.append("on_time")
    if re.search(r"\b(late|delay|delayed|delays)\b", q):
        if not lane:
            raise Clarification("For delays, ask for late delivery rate by trade lane.")
        candidates.append("delay_lane")
    if "status" in q:
        candidates.append("status")
    if re.search(r"\b(teu|volume|container|containers)\b", q):
        if not lane:
            raise Clarification("For container volume, ask for delivered TEU by trade lane.")
        candidates.append("volume_lane")
    if len(set(candidates)) != 1:
        raise Clarification(
            "Please choose one metric: revenue, contribution profit, weighted margin, on-time rate, late rate, status count, or TEU. “Best” needs an explicit metric."
        )
    key = candidates[0]
    if (
        (monthly and key != "revenue_month")
        or (segment and key != "revenue_segment")
        or (lane and key == "status")
    ):
        raise Clarification("That combination of metric and grouping is not yet supported.")
    return CONTRACTS[key]
