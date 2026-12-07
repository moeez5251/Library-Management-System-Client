from fastapi import HTTPException, Request
from app.database import get_db
from app.utils.passwords.verify import hash_password, verify_password
from app.schemas.changepass import changebyotpclass, changebyoldpassclass
from app.controllers.notifications import add_notification
from app.schemas.notifications import Notification_ADD
from datetime import datetime


def changebyotp(body: changebyotpclass, request: Request):
    try:
        db = get_db()
        user_id = request.state.user["user_id"]
        user = db["users"].find_one({"User_id": user_id}, {"_id": 0, "Password": 1, "password": 1})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        stored_pass = user.get("Password") or user.get("password")
        if verify_password(body.password, stored_pass):
            raise HTTPException(status_code=401, detail="New Password must be different from old password")

        db["users"].update_one(
            {"User_id": user_id},
            {"$set": {"Password": hash_password(body.password)}},
        )
        add_notification(
            Notification_ADD(
                UserId=user_id,
                Message="Your password has been changed",
                IsRead=0,
                CreatedAt=datetime.now().strftime("%d/%m/%Y, %H:%M:%S"),
            ),
            request,
        )
        return {"message": "Password changed successfully"}
    except HTTPException:
        raise
    except Exception as e:
        print(e)
        raise HTTPException(status_code=500, detail=f"Database error {e}")


def change_by_oldpassword(body: changebyoldpassclass, request: Request):
    try:
        db = get_db()
        user_id = request.state.user["user_id"]
        user = db["users"].find_one({"User_id": user_id}, {"_id": 0, "Password": 1, "password": 1})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        stored_pass = user.get("Password") or user.get("password")
        if verify_password(body.old_password, stored_pass):
            if verify_password(body.new_password, stored_pass):
                raise HTTPException(status_code=401, detail="New Password must be different from old password")
            db["users"].update_one(
                {"User_id": user_id},
                {"$set": {"Password": hash_password(body.new_password)}},
            )
            add_notification(
                Notification_ADD(
                    UserId=user_id,
                    Message="Your password has been changed",
                    IsRead=0,
                    CreatedAt=datetime.now().strftime("%d/%m/%Y, %H:%M:%S"),
                ),
                request,
            )
            return {"message": "Password changed successfully"}
        else:
            raise HTTPException(status_code=401, detail="Invalid old password")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error {e}")
