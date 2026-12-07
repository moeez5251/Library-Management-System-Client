from fastapi import HTTPException, Request
from pymongo import ReturnDocument
from app.schemas.lenders import ReturnBook
from app.database import get_db, get_next_sequence
from datetime import date, timedelta, datetime
from app.controllers.notifications import add_notification
from app.schemas.notifications import Notification_ADD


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
        return datetime.fromisoformat(val).date()
    raise ValueError(f"Unsupported date value: {val}")


def get_lendings(request: Request):
    try:
        db = get_db()
        user_id = request.state.user["user_id"]
        lendings = list(db["borrower"].find({"user_id": user_id}, {"_id": 0}))
        return lendings
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error {e}")


def return_book(lender: ReturnBook, request: Request):
    try:
        db = get_db()
        user_id = request.state.user["user_id"]

        borrower_record = db["borrower"].find_one_and_update(
            {
                "user_id": user_id,
                "Book_ID": lender.book_id,
                "Borrower_ID": lender.borrower_id,
            },
            {"$set": {"Status": "Returned"}},
            return_document=ReturnDocument.AFTER,
        )
        if not borrower_record:
            raise HTTPException(status_code=404, detail="Borrower record not found")

        copies_lent = int(borrower_record["CopiesLent"])

        user_doc = db["users"].find_one({"User_id": user_id}, {"_id": 0, "Cost": 1})
        if not user_doc:
            raise HTTPException(status_code=404, detail="User not found")

        issued_d = _parse_date(borrower_record["IssuedDate"])
        due_d = _parse_date(borrower_record["DueDate"])
        days = (due_d - issued_d).days
        new_cost = int(user_doc["Cost"]) - int(borrower_record["CopiesLent"]) * int(borrower_record["Price"]) * days
        db["users"].update_one({"User_id": user_id}, {"$set": {"Cost": new_cost}})

        reservation = db["reserved"].find_one(
            {"Book_ID": lender.book_id},
            sort=[("Reservation_ID", 1)],
        )

        if copies_lent == 1:
            if not reservation:
                book_doc = db["books"].find_one(
                    {"Book_ID": lender.book_id},
                    {"_id": 0, "Available": 1, "Book_Title": 1},
                )
                db["books"].update_one(
                    {"Book_ID": lender.book_id},
                    {"$set": {"Status": "Available", "Available": int(book_doc["Available"]) + 1}},
                )
                add_notification(
                    Notification_ADD(
                        UserId=user_id,
                        Message=f"Book {book_doc['Book_Title']} returned on {date.today().strftime('%d/%m/%Y')}",
                        IsRead=0,
                        CreatedAt=datetime.now().strftime("%d/%m/%Y, %H:%M:%S"),
                    ),
                    request,
                )
                return {"message": "Book returned successfully"}

            book_info = db["books"].find_one(
                {"Book_ID": lender.book_id},
                {"_id": 0, "Book_Title": 1, "Category": 1, "Author": 1, "Price": 1},
            )
            reserved_user = db["users"].find_one(
                {"User_id": reservation["User_ID"]},
                {"_id": 0, "User_Name": 1},
            )
            new_borrower_id = get_next_sequence("Borrower_ID")
            db["borrower"].insert_one(
                {
                    "Borrower_ID": new_borrower_id,
                    "Book_ID": str(lender.book_id),
                    "user_id": str(reservation["User_ID"]),
                    "Name": str(reserved_user["User_Name"]),
                    "BookTitle": str(book_info["Book_Title"]),
                    "Author": str(book_info["Author"]),
                    "IssuedDate": date.today().strftime("%Y-%m-%d"),
                    "DueDate": (date.today() + timedelta(days=2)).strftime("%Y-%m-%d"),
                    "CopiesLent": 1,
                    "FinePerDay": 100,
                    "Price": float(book_info["Price"]),
                    "Category": str(book_info["Category"]),
                    "Status": "Not Returned",
                }
            )
            db["reserved"].delete_one({"Reservation_ID": reservation["Reservation_ID"]})
        else:
            if reservation:
                book_info = db["books"].find_one(
                    {"Book_ID": lender.book_id},
                    {"_id": 0, "Book_Title": 1, "Category": 1, "Author": 1, "Price": 1, "Available": 1},
                )
                reserved_user = db["users"].find_one(
                    {"User_id": reservation["User_ID"]},
                    {"_id": 0, "User_Name": 1},
                )
                new_borrower_id = get_next_sequence("Borrower_ID")
                db["borrower"].insert_one(
                    {
                        "Borrower_ID": new_borrower_id,
                        "Book_ID": str(lender.book_id),
                        "user_id": str(reservation["User_ID"]),
                        "Name": str(reserved_user["User_Name"]),
                        "BookTitle": str(book_info["Book_Title"]),
                        "Author": str(book_info["Author"]),
                        "IssuedDate": date.today().strftime("%Y-%m-%d"),
                        "DueDate": (date.today() + timedelta(days=2)).strftime("%Y-%m-%d"),
                        "CopiesLent": 1,
                        "FinePerDay": 100,
                        "Price": float(book_info["Price"]),
                        "Category": str(book_info["Category"]),
                        "Status": "Not Returned",
                    }
                )
                db["reserved"].delete_one({"Reservation_ID": reservation["Reservation_ID"]})
                db["books"].update_one(
                    {"Book_ID": lender.book_id},
                    {"$set": {"Available": copies_lent + int(book_info["Available"]) - 1, "Status": "Available"}},
                )
                add_notification(
                    Notification_ADD(
                        UserId=user_id,
                        Message=f"Book {book_info['Book_Title']} returned on {date.today().strftime('%d/%m/%Y')}",
                        IsRead=0,
                        CreatedAt=datetime.now().strftime("%d/%m/%Y, %H:%M:%S"),
                    ),
                    request,
                )
                return {"message": "Book returned successfully"}

        book_doc = db["books"].find_one(
            {"Book_ID": lender.book_id},
            {"_id": 0, "Available": 1, "Book_Title": 1},
        )
        db["books"].update_one(
            {"Book_ID": lender.book_id},
            {"$set": {"Available": copies_lent + int(book_doc["Available"]), "Status": "Available"}},
        )
        add_notification(
            Notification_ADD(
                UserId=user_id,
                Message=f"Book {book_doc['Book_Title']} returned on {date.today().strftime('%d/%m/%Y')}",
                IsRead=0,
                CreatedAt=datetime.now().strftime("%d/%m/%Y, %H:%M:%S"),
            ),
            request,
        )
        return {"message": "Book returned successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error {e}")
