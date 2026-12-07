from fastapi import HTTPException
from app.database import get_db
from app.schemas.otpschema import Otp
from app.controllers.mails import otpremove


def verifyotp(body: Otp):
    try:
        db = get_db()
        result = db["otps"].find_one({"Email": body.email}, {"_id": 0, "OTPCode": 1})
        if result is None or result.get("OTPCode") != body.otp:
            raise HTTPException(status_code=401, detail="Invalid OTP")
        else:
            otpremove(body.email)
            return {"message": "OTP verified successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error {e}")
