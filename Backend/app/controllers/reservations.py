from fastapi import HTTPException, Request
from app.schemas.reservations import ReservationCreate
from app.database import get_db, get_next_sequence
from app.utils.mailer.mail import send_email
from app.controllers.notifications import add_notification
from app.schemas.notifications import Notification_ADD
from datetime import datetime


def reserve_book(reservation: ReservationCreate, req: Request):
    try:
        db = get_db()
        user_id = req.state.user["user_id"]
        reservation_id = get_next_sequence("Reservation_ID")
        res_date = (
            reservation.reservation_date.strftime("%Y-%m-%d")
            if hasattr(reservation.reservation_date, "strftime")
            else str(reservation.reservation_date)
        )
        db["reserved"].insert_one(
            {
                "Reservation_ID": reservation_id,
                "User_ID": user_id,
                "Book_ID": reservation.book_id,
                "Reserved_Date": res_date,
            }
        )
        db["books"].update_one(
            {"Book_ID": reservation.book_id},
            {"$set": {"Status": "Reserved"}},
        )
        user = db["users"].find_one({"User_id": user_id}, {"_id": 0, "User_Name": 1, "Email": 1})
        book = db["books"].find_one({"Book_ID": reservation.book_id}, {"_id": 0, "Book_Title": 1})
        html_body = f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Reservation Confirmed</title>
</head>
<body style="font-family: Arial, sans-serif; margin:0; padding:0; background:#f4f4f6;">
  <table width="100%" cellpadding="0" cellspacing="0" role="presentation">
    <tr>
      <td align="center" style="padding:20px 10px;">
        <table width="600" cellpadding="0" cellspacing="0" role="presentation" style="background:#ffffff; border-radius:8px; overflow:hidden; box-shadow:0 2px 6px rgba(0,0,0,0.08);">
          <!-- Header -->
          <tr>
            <td style="padding:20px; text-align:left; background:#2b6cb0; color:#ffffff;">
              <h1 style="margin:0; font-size:20px;">Reservation Confirmed</h1>
            </td>
          </tr>

          <!-- Body -->
          <tr>
            <td style="padding:24px;">
              <p style="margin:0 0 16px 0; font-size:15px; color:#333333;">
                Hi <strong>{user['User_Name']}</strong>,
              </p>

              <p style="margin:0 0 18px 0; font-size:15px; color:#333333;">
                Thanks — your reservation for <strong>"{book['Book_Title']}"</strong> is confirmed.
              </p>

              <table cellpadding="0" cellspacing="0" role="presentation" style="width:100%; margin:12px 0;">
                <tr>
                  <td style="padding:10px; background:#f7fafc; border-radius:6px; font-size:14px; color:#333;">
                    <strong>Time Period:</strong> 1 Day<br>
                   
                  </td>
                </tr>
              </table>

              <p style="margin:0 0 18px 0; font-size:14px; color:#333;">
                When a copy becomes available, we'll issue it to you, 
              </p>

              <p style="margin:0 0 8px 0; font-size:14px; color:#333;">
                If you want to cancel the reservation or have questions, reply to this email or contact the library staff.
              </p>

              <p style="margin:24px 0 0 0; font-size:13px; color:#777;">
               XLMS
              </p>
            </td>
          </tr>

          <!-- Footer -->
          <tr>
            <td style="padding:14px 20px; background:#f1f5f9; font-size:12px; color:#666;">
              This is an automated message. Please do not reply to this email address.
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>
"""
        send_email(to_email=user["Email"], subject="Your Book Reservation is Confirmed", text_body=f"Hi {user['User_Name']},\n\nYour reservation for '{book['Book_Title']}' is confirmed.\n\nWhen a copy becomes available, we'll issue it to you.\n\nIf you want to cancel the reservation or have questions, reply to this email or contact the library staff.\n\nXLMS", html_body=html_body)
        add_notification(Notification_ADD(UserId=req.state.user["user_id"],Message="Your Book Reservation is Confirmed",IsRead=0,CreatedAt=datetime.now()), req)
        return {"message": "Book reserved successfully"}
    except Exception as e:  
        print(e)
        raise HTTPException(status_code=500, detail=f"Database error {e}",)

def get_reservation(request:Request):
    try:
       db = get_db()
       user_id = request.state.user["user_id"]
       reservation_dict_list = list(db["reserved"].find({"User_ID": user_id}, {"_id": 0}))
       for book in reservation_dict_list:
           book_doc = db["books"].find_one({"Book_ID": book["Book_ID"]}, {"_id": 0, "Book_Title": 1, "Author": 1})
           if book_doc:
               book["Book_Title"] = book_doc["Book_Title"]
               book["Author"] = book_doc["Author"]
       return reservation_dict_list
    except Exception as e:  
        raise HTTPException(status_code=500, detail=f"Database error {e}",)