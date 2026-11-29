from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.business import get_user_business
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.entities import User
from app.services.evidence_engine import rebuild_evidence_graph_and_income_floor

router = APIRouter(prefix="/api/evidence", tags=["EvidenceGraph & Income Floor"])


@router.get("/graph")
def get_evidence_graph(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    biz = get_user_business(user, db)
    return rebuild_evidence_graph_and_income_floor(db, biz.id)


@router.post("/reconcile")
def reconcile_evidence(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    biz = get_user_business(user, db)
    return rebuild_evidence_graph_and_income_floor(db, biz.id)
