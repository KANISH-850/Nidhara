from collections import defaultdict
from decimal import Decimal
from sqlalchemy.orm import Session
from app.models.entities import Document, Transaction

NON_REVENUE_SPECIAL = {
    "personal_transfer",
    "internal_transfer",
    "loan_receipt",
    "capital_contribution",
    "refund",
    "unclassified",
}


def compute_financial_summary(db: Session, business_id: str) -> dict:
    txs = (
        db.query(Transaction)
        .filter(Transaction.business_id == business_id, Transaction.is_voided == False)
        .order_by(Transaction.tx_date.desc(), Transaction.created_at.desc())
        .all()
    )

    cash_inflows = Decimal("0.00")
    cash_outflows = Decimal("0.00")
    business_revenue = Decimal("0.00")
    business_expenses = Decimal("0.00")
    excluded_total = Decimal("0.00")

    daily_map: dict[str, dict[str, Decimal]] = defaultdict(lambda: {"income": Decimal("0.00"), "expense": Decimal("0.00")})
    expense_by_cat: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    income_by_cat: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))

    for tx in txs:
        amt = Decimal(str(tx.amount))
        day_key = tx.tx_date.isoformat()

        if tx.tx_type == "income":
            cash_inflows += amt
            if tx.evidence_status not in ("duplicate", "excluded") and (tx.special_classification not in NON_REVENUE_SPECIAL):
                business_revenue += amt
                daily_map[day_key]["income"] += amt
                income_by_cat[tx.category] += amt
            else:
                excluded_total += amt
        elif tx.tx_type == "expense":
            cash_outflows += amt
            if tx.evidence_status not in ("duplicate", "excluded"):
                business_expenses += amt
                daily_map[day_key]["expense"] += amt
                expense_by_cat[tx.category] += amt
        elif tx.tx_type == "special":
            # Special classifications (e.g. personal transfer, loan receipt) affect cash flow if inflow, but NOT business revenue
            if tx.special_classification in ("personal_transfer", "loan_receipt", "capital_contribution"):
                cash_inflows += amt
            excluded_total += amt

    net_cash_flow = cash_inflows - cash_outflows
    operating_result = business_revenue - business_expenses

    docs_count = db.query(Document).filter(Document.business_id == business_id).count()
    confirmed_docs = db.query(Document).filter(Document.business_id == business_id, Document.status == "confirmed").count()

    daily_trends = [
        {
            "date": d,
            "income": float(vals["income"]),
            "expense": float(vals["expense"]),
        }
        for d, vals in sorted(daily_map.items())[-14:]
    ]

    return {
        "recorded_cash_inflows": float(cash_inflows),
        "recorded_cash_outflows": float(cash_outflows),
        "recorded_net_cash_flow": float(net_cash_flow),
        "recorded_business_revenue": float(business_revenue),
        "recorded_business_expenses": float(business_expenses),
        "business_operating_result": float(operating_result),
        "excluded_non_business_total": float(excluded_total),
        "transaction_count": len(txs),
        "document_count": docs_count,
        "confirmed_document_count": confirmed_docs,
        "daily_trends": daily_trends,
        "expense_breakdown": [{"category": k, "amount": float(v)} for k, v in expense_by_cat.items()],
        "income_breakdown": [{"category": k, "amount": float(v)} for k, v in income_by_cat.items()],
    }
