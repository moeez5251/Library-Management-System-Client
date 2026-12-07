from fastapi import HTTPException, Request
from app.database import get_db
from datetime import datetime, date


def _parse_date(val):
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    if isinstance(val, str):
        for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y"):
            try:
                return datetime.strptime(val[:10], fmt).date()
            except ValueError:
                continue
        try:
            return datetime.fromisoformat(val).date()
        except ValueError:
            return None
    return None


def chart_details(request: Request):
    try:
        db = get_db()
        user_id = request.state.user["user_id"]
        returned = db["borrower"].count_documents({"user_id": user_id, "Status": "Returned"})

        today = date.today()
        not_returned = db["borrower"].find(
            {"user_id": user_id, "Status": {"$regex": "^not returned$", "$options": "i"}},
            {"_id": 0, "DueDate": 1},
        )
        overdue = sum(
            1 for b in not_returned if (d := _parse_date(b.get("DueDate"))) is not None and d < today
        )
        return {"returned": returned, "overdue": overdue}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error {e}")


def lending_activity(request: Request):
    try:
        db = get_db()
        user_id = request.state.user["user_id"]
        records = db["borrower"].find({"user_id": user_id}, {"_id": 0, "IssuedDate": 1})

        months = {
            "January": 0, "February": 0, "March": 0, "April": 0,
            "May": 0, "June": 0, "July": 0, "August": 0,
            "September": 0, "October": 0, "November": 0, "December": 0,
        }
        for rec in records:
            d = _parse_date(rec.get("IssuedDate"))
            if d:
                m_name = d.strftime("%B")
                if m_name in months:
                    months[m_name] += 1

        return months
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error {e}")


def other_get(request: Request):
    try:
        db = get_db()
        user_id = request.state.user["user_id"]
        today = date.today()

        not_returned = list(
            db["borrower"].find(
                {"user_id": user_id, "Status": {"$regex": "^not returned$", "$options": "i"}},
                {"_id": 0, "DueDate": 1},
            )
        )
        lended = len(not_returned)
        overdue = sum(
            1 for b in not_returned if (d := _parse_date(b.get("DueDate"))) is not None and d < today
        )
        reserved = db["reserved"].count_documents({"User_ID": user_id})
        return {"lended": lended, "overdue": overdue, "reserved": reserved}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error {e}")
