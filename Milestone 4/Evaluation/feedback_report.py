"""Read-only summary of locally submitted feedback. No comments or IDs are exported."""
import os
import sqlite3
from pathlib import Path
from contextlib import closing


def report(path):
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)) as db:
        rows = db.execute("""SELECT rating,solved,rated_status FROM feedback""").fetchall()
    count = len(rows)
    positive = sum(rating >= 4 for rating, _, _ in rows)
    ai = [solved for _,solved,status in rows if status=="AI Resolved"]
    print(f"Valid responses: {count}")
    if not count:
        print("Satisfaction target (85%): not measured")
        return
    print(f"CSAT: {positive}/{count} ({100*positive/count:.2f}%)")
    print("85% target:", "met" if positive*100>=85*count else "below target")
    print("Rating distribution:",{n:sum(r==n for r,_,_ in rows) for n in range(1,6)})
    print("Confirmed AI fixes:", f"{sum(ai)}/{len(ai)}" if ai else "not measured")


if __name__=="__main__":
    db = Path(os.getenv("M4_DATABASE",Path(__file__).resolve().parents[1]/"milestone4.sqlite3"))
    if db.is_file():
        report(db)
    else:
        print("No local database yet. Satisfaction target (85%): not measured")
