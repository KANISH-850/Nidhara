from datetime import datetime
from decimal import Decimal
from sqlalchemy.orm import Session

from app.models.entities import (
    Document,
    EconomicEvent,
    EvidenceEdge,
    EvidenceNode,
    Transaction,
)
from app.services.financial_service import NON_REVENUE_SPECIAL


def rebuild_evidence_graph_and_income_floor(db: Session, business_id: str) -> dict:
    # Clear previous derived graph nodes/edges/events for clean deterministic rebuild
    db.query(EvidenceEdge).filter(EvidenceEdge.business_id == business_id).delete()
    db.query(EvidenceNode).filter(EvidenceNode.business_id == business_id).delete()
    db.query(EconomicEvent).filter(EconomicEvent.business_id == business_id).delete()
    db.flush()

    txs = (
        db.query(Transaction)
        .filter(Transaction.business_id == business_id, Transaction.is_voided == False)
        .order_by(Transaction.tx_date.asc(), Transaction.created_at.asc())
        .all()
    )
    docs = db.query(Document).filter(Document.business_id == business_id).all()

    doc_node_map: dict[str, EvidenceNode] = {}
    for d in docs:
        node = EvidenceNode(
            business_id=business_id,
            node_type="document",
            ref_id=d.id,
            label=f"{d.doc_type}: {d.filename}",
            amount=Decimal(str(d.extracted_fields.get("amount"))) if d.extracted_fields.get("amount") else None,
            metadata_json={"status": d.status, "is_duplicate_file": d.is_duplicate_file},
        )
        db.add(node)
        db.flush()
        doc_node_map[d.id] = node

    included_events: list[dict] = []
    excluded_records: list[dict] = []
    income_clusters: list[list[Transaction]] = []
    documented_expenses = Decimal("0.00")

    for tx in txs:
        amt = Decimal(str(tx.amount))
        if tx.tx_type == "special" or tx.special_classification in NON_REVENUE_SPECIAL:
            excluded_records.append({
                "transaction_id": tx.id,
                "amount": float(amt),
                "tx_type": tx.tx_type,
                "reason": f"Excluded non-business classification: {tx.special_classification or tx.category}",
            })
            continue

        if tx.tx_type == "expense":
            documented_expenses += amt
            tx_node = EvidenceNode(
                business_id=business_id,
                node_type="transaction",
                ref_id=tx.id,
                label=f"Expense: {tx.category} (₹{amt})",
                amount=amt,
                metadata_json={"payment_method": tx.payment_method, "source": tx.source},
            )
            db.add(tx_node)
            db.flush()
            if tx.document_id and tx.document_id in doc_node_map:
                db.add(EvidenceEdge(
                    business_id=business_id,
                    source_node_id=doc_node_map[tx.document_id].id,
                    target_node_id=tx_node.id,
                    relation_type="supports",
                    confidence_note="Document supports recorded business expense",
                ))
            continue

        # Income transaction: cluster with existing economic event if same ref_id OR same amount within 2 days
        matched_cluster = None
        for cluster in income_clusters:
            rep = cluster[0]
            same_ref = bool(tx.reference_id and rep.reference_id and tx.reference_id == rep.reference_id)
            same_amt_near_date = (
                Decimal(str(rep.amount)) == amt
                and abs((tx.tx_date - rep.tx_date).days) <= 2
                and (tx.payment_method != rep.payment_method or tx.source != rep.source)
            )
            if same_ref or same_amt_near_date:
                matched_cluster = cluster
                break

        if matched_cluster is not None:
            matched_cluster.append(tx)
        else:
            income_clusters.append([tx])

    evidence_supported_revenue = Decimal("0.00")
    for cluster in income_clusters:
        rep = cluster[0]
        amt = Decimal(str(rep.amount))
        is_corroborated = len(cluster) > 1
        status = "corroborated" if is_corroborated else "single_source"
        explanation = (
            f"Economic event of ₹{amt} corroborated by {len(cluster)} independent records (counted once)."
            if is_corroborated
            else f"Single-source recorded income of ₹{amt} ({rep.source}/{rep.payment_method})."
        )

        ev = EconomicEvent(
            business_id=business_id,
            event_type="revenue",
            canonical_amount=amt,
            event_date=rep.tx_date,
            corroboration_status=status,
            supporting_sources_count=len(cluster),
            explanation=explanation,
        )
        db.add(ev)
        db.flush()

        ev_node = EvidenceNode(
            business_id=business_id,
            node_type="economic_event",
            ref_id=ev.id,
            label=f"Revenue Event ₹{amt} ({status})",
            amount=amt,
            metadata_json={"sources_count": len(cluster)},
        )
        db.add(ev_node)
        db.flush()

        evidence_supported_revenue += amt
        source_ids = []
        for idx, ctx in enumerate(cluster):
            ctx.economic_event_id = ev.id
            ctx.evidence_status = "corroborated" if is_corroborated and idx == 0 else ("duplicate" if idx > 0 else "user_confirmed")
            source_ids.append(ctx.id)

            tx_node = EvidenceNode(
                business_id=business_id,
                node_type="transaction",
                ref_id=ctx.id,
                label=f"Income ({ctx.source}/{ctx.payment_method}): ₹{ctx.amount}",
                amount=Decimal(str(ctx.amount)),
                metadata_json={"status": ctx.evidence_status},
            )
            db.add(tx_node)
            db.flush()

            db.add(EvidenceEdge(
                business_id=business_id,
                source_node_id=tx_node.id,
                target_node_id=ev_node.id,
                relation_type="corroborates" if idx == 0 else "duplicate_of",
                confidence_note="Primary event record" if idx == 0 else "Corroborating/duplicate representation; not double-counted",
            ))

            if idx > 0:
                excluded_records.append({
                    "transaction_id": ctx.id,
                    "amount": float(ctx.amount),
                    "tx_type": ctx.tx_type,
                    "reason": f"Corroborating/duplicate representation of Economic Event {ev.id[:8]} (counted once as ₹{amt})",
                })

            if ctx.document_id and ctx.document_id in doc_node_map:
                db.add(EvidenceEdge(
                    business_id=business_id,
                    source_node_id=doc_node_map[ctx.document_id].id,
                    target_node_id=tx_node.id,
                    relation_type="supports",
                    confidence_note="Document supports transaction",
                ))

        included_events.append({
            "economic_event_id": ev.id,
            "canonical_amount": float(amt),
            "event_date": rep.tx_date.isoformat(),
            "corroboration_status": status,
            "supporting_sources_count": len(cluster),
            "source_transaction_ids": source_ids,
            "explanation": explanation,
        })

    db.commit()

    nodes = db.query(EvidenceNode).filter(EvidenceNode.business_id == business_id).all()
    edges = db.query(EvidenceEdge).filter(EvidenceEdge.business_id == business_id).all()

    return {
        "calculation_version": "income_floor_v1.0",
        "timestamp": datetime.utcnow().isoformat(),
        "status": "sufficient_evidence" if evidence_supported_revenue > 0 else "insufficient_evidence",
        "evidence_supported_revenue": float(evidence_supported_revenue),
        "documented_operating_expenses": float(documented_expenses),
        "included_events": included_events,
        "excluded_records": excluded_records,
        "assumptions": [
            "Each economic event is counted at most once regardless of how many documents/UPI/bank entries corroborate it.",
            "Personal transfers, internal transfers, loan receipts, and capital contributions are excluded from business revenue.",
            "This is an evidence-supported revenue indicator, not an audited financial statement or bank-certified income.",
        ],
        "graph": {
            "nodes": [
                {"id": n.id, "node_type": n.node_type, "ref_id": n.ref_id, "label": n.label, "amount": float(n.amount) if n.amount is not None else None}
                for n in nodes
            ],
            "edges": [
                {"id": e.id, "source": e.source_node_id, "target": e.target_node_id, "relation_type": e.relation_type, "note": e.confidence_note}
                for e in edges
            ],
        },
    }
