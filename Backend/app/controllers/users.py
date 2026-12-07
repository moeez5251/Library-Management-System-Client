from fastapi import HTTPException, Request
from app.database import get_db
from app.schemas.user import UserCreate, UserSignUp, EmailRequest
from app.utils.passwords.verify import hash_password, verify_password
from app.schemas.authusers import AuthUser
import uuid
import bcrypt
from app.utils.jwt_handler import create_token
from fastapi.responses import JSONResponse


def read_users(user: UserCreate):
    try:
        db = get_db()
        row_dict = db["users"].find_one(
            {"Email": user.email, "Role": "Standard-User"},
            {"_id": 0},
        )
        if row_dict is None:
            raise HTTPException(status_code=401, detail="Invalid credentials")

        stored_pass = row_dict.get("Password") or row_dict.get("password")
        if verify_password(user.password, stored_pass):
            token = create_token(
                {
                    "user_id": row_dict["User_id"],
                    "email": user.email,
                }
            )
            response = JSONResponse(content={"user_id": row_dict["User_id"]})
            response.set_cookie(
                key="token",
                value=token,
                httponly=True,
                secure=True,
                samesite="lax",
                max_age=60 * 60 * 24,
                path="/",
            )
            return response
        else:
            raise HTTPException(status_code=401, detail="Invalid credentials")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error {e}")


def sign_up(user: UserSignUp):
    try:
        db = get_db()
        olduser = db["users"].find_one({"Email": user.email}, {"_id": 1})
        if olduser is None:
            uid = str(uuid.uuid4())
            userid = user.name[0] + uid[0:7]
            db["users"].insert_one(
                {
                    "User_id": userid,
                    "User_Name": user.name,
                    "Email": user.email,
                    "Password": hash_password(user.password),
                    "Role": "Standard-User",
                    "Membership_Type": "English",
                    "Cost": 0,
                    "Status": "Active",
                }
            )
            token = create_token(
                {
                    "user_id": userid,
                    "email": user.email,
                }
            )
            response = JSONResponse(
                content={"message": "User created successfully", "user_id": userid}
            )
            response.set_cookie(
                key="token",
                value=token,
                httponly=True,
                secure=True,
                samesite="lax",
                max_age=60 * 60 * 24,
                path="/",
            )
            return response
        else:
            raise HTTPException(status_code=401, detail="User with this email already exist")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create user: {e}")


def exist(email: EmailRequest):
    try:
        db = get_db()
        result = db["users"].find_one({"Email": email.email}, {"_id": 1})
        return {"exist": result is not None}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error {e}")


def createuser(user: AuthUser):
    try:
        db = get_db()
        result2 = db["users"].find_one({"Email": user.email}, {"_id": 0})
        if result2 is not None:
            if result2.get("Role") == "Admin":
                raise HTTPException(status_code=401, detail="Only Users Allowed")
            token = create_token(
                {
                    "user_id": result2["User_id"],
                    "email": result2["Email"],
                }
            )
            response_data = {"userID": result2["User_id"]}
            response = JSONResponse(content=response_data)
            response.set_cookie(
                key="token",
                value=token,
                httponly=True,
                secure=True,
                samesite="lax",
                max_age=60 * 60 * 24,
                path="/",
            )
            return response
        else:
            uid = str(uuid.uuid4())
            userid = user.name[0] + uid[0:7]
            dummy_password = "google_oauth_user"
            hashed_password = bcrypt.hashpw(
                dummy_password.encode("utf-8"), bcrypt.gensalt()
            ).decode("utf-8")
            db["users"].insert_one(
                {
                    "User_id": userid,
                    "User_Name": user.name,
                    "Email": user.email,
                    "Password": hashed_password,
                    "Role": "Standard-User",
                    "Membership_Type": "English",
                    "Cost": 0,
                    "Status": "Active",
                }
            )
            token = create_token(
                {
                    "user_id": userid,
                    "email": user.email,
                }
            )
            response_data = {"userID": userid}
            response = JSONResponse(content=response_data)
            response.set_cookie(
                key="token",
                value=token,
                httponly=True,
                secure=True,
                samesite="lax",
                max_age=60 * 60 * 24,
                path="/",
            )
            return response
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error {e}")


def getbyid(request: Request):
    try:
        db = get_db()
        user_doc = db["users"].find_one(
            {"User_id": request.state.user["user_id"]},
            {"_id": 0, "User_Name": 1, "Email": 1, "Membership_Type": 1},
        )
        if not user_doc:
            return []
        return [user_doc]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error {e}")


def logout():
    response = JSONResponse(content={"message": "Logged out successfully "})
    response.delete_cookie(key="token", path="/")
    return response


def delete_user(request: Request):
    try:
        db = get_db()
        user_id = request.state.user["user_id"]
        result = db["borrower"].find_one(
            {"user_id": user_id, "Status": {"$regex": "^not returned$", "$options": "i"}},
            {"_id": 1},
        )
        if result is not None:
            raise HTTPException(status_code=401, detail="Return the book first")
        db["borrower"].delete_many({"user_id": user_id})
        db["reserved"].delete_many({"User_ID": user_id})
        db["notifications"].delete_many({"UserId": user_id})
        db["users"].delete_many({"User_id": user_id})
        logout()
        return {"message": "User deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error {e}")
