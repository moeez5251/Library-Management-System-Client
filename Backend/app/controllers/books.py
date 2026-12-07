from fastapi import HTTPException, Request
from app.database import get_db, get_next_sequence
from app.schemas.book import LendBook
from app.controllers.notifications import add_notification
from app.schemas.notifications import Notification_ADD
from datetime import datetime


def get_books():
    try:
        db = get_db()
        books = list(db["books"].find({}, {"_id": 0}))
        return [
            {
                "id": b.get("Book_ID"),
                "name": b.get("Book_Title"),
                "Author": b.get("Author"),
                "Category": b.get("Category"),
                "Language": b.get("Language"),
                "Status": b.get("Status"),
                "Pages": b.get("Pages"),
                "price": b.get("Price"),
                "Available_Copies": b.get("Available"),
            }
            for b in books
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error {e}")


def lend_book(book: LendBook, request: Request):
    try:
        db = get_db()
        user_id = request.state.user["user_id"]
        user = db["users"].find_one({"User_id": user_id}, {"_id": 0, "User_Name": 1, "Cost": 1})
        book_doc = db["books"].find_one(
            {"Book_ID": book.book_id},
            {"_id": 0, "Category": 1, "Price": 1, "Book_Title": 1, "Author": 1, "Available": 1},
        )
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")
        if not book_doc:
            raise HTTPException(status_code=404, detail="Book not found.")

        issued_str = (
            book.IssuedDate.strftime("%Y-%m-%d")
            if hasattr(book.IssuedDate, "strftime")
            else str(book.IssuedDate)[:10]
        )
        due_str = (
            book.DueDate.strftime("%Y-%m-%d")
            if hasattr(book.DueDate, "strftime")
            else str(book.DueDate)[:10]
        )

        borrower_id = get_next_sequence("Borrower_ID")
        db["borrower"].insert_one(
            {
                "Borrower_ID": borrower_id,
                "Book_ID": book.book_id,
                "user_id": user_id,
                "Name": user["User_Name"],
                "BookTitle": book_doc["Book_Title"],
                "Author": book_doc["Author"],
                "IssuedDate": issued_str,
                "DueDate": due_str,
                "CopiesLent": int(book.CopiesLent),
                "FinePerDay": int(book.FinePerDay),
                "Price": float(book_doc["Price"]),
                "Category": book_doc["Category"],
                "Status": "Not Returned",
            }
        )

        available_now = int(book_doc["Available"])
        copies_lent = int(book.CopiesLent)
        if available_now == copies_lent:
            db["books"].update_one(
                {"Book_ID": book.book_id},
                {"$set": {"Available": 0, "Status": "Borrowed"}},
            )
        else:
            db["books"].update_one(
                {"Book_ID": book.book_id},
                {"$set": {"Available": available_now - copies_lent}},
            )

        days = (book.DueDate - book.IssuedDate).days
        new_cost = int(user["Cost"]) + copies_lent * int(book_doc["Price"]) * days
        db["users"].update_one({"User_id": user_id}, {"$set": {"Cost": new_cost}})

        add_notification(
            Notification_ADD(
                UserId=user_id,
                Message=f"You have borrowed {book_doc['Book_Title']} from {book.IssuedDate.strftime('%d/%m/%Y')} to {book.DueDate.strftime('%d/%m/%Y')}   ",
                IsRead=0,
                CreatedAt=datetime.now().strftime("%d/%m/%Y, %H:%M:%S"),
            ),
            request,
        )
        return {"message": "Book lent successfully."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error {e}")
