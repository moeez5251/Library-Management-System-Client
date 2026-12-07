from fastapi import HTTPException, Request
from app.schemas.notifications import Notification_ADD
from app.database import get_db, get_next_sequence


def get_notification(request: Request):
    try:
        db = get_db()
        user_id = request.state.user["user_id"]
        notifications = list(
            db["notifications"].find(
                {"UserId": user_id, "IsRead": False},
                {"_id": 0},
            )
        )
        return notifications
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error {e}")


def mark_as_read(request: Request):
    try:
        db = get_db()
        user_id = request.state.user["user_id"]
        db["notifications"].update_many({"UserId": user_id}, {"$set": {"IsRead": True}})
        db["notifications"].delete_many({"UserId": user_id})
        return {"message": "Notifications marked as read"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error {e}")


def add_notification(notification: Notification_ADD, request: Request):
    try:
        db = get_db()
        user_id = request.state.user["user_id"]
        notif_id = get_next_sequence("Notification_Id")
        created_at = (
            notification.CreatedAt.strftime("%d/%m/%Y, %H:%M:%S")
            if hasattr(notification.CreatedAt, "strftime")
            else str(notification.CreatedAt)
        )
        db["notifications"].insert_one(
            {
                "Id": notif_id,
                "UserId": user_id,
                "Message": notification.Message,
                "IsRead": bool(notification.IsRead),
                "CreatedAt": created_at,
            }
        )
        return {"message": "Notification added successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error {e}")
