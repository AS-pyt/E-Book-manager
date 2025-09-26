import sqlite3
import json
from datetime import datetime

DB_PATH = "ebooks.db"

# === Fancy Colors ===
class Colors:
    HEADER = "\033[95m"
    OKBLUE = "\033[94m"
    OKCYAN = "\033[96m"
    OKGREEN = "\033[92m"
    WARNING = "\033[93m"
    FAIL = "\033[91m"
    ENDC = "\033[0m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"


def print_banner():
    print(Colors.OKCYAN + Colors.BOLD)
    print("=" * 40)
    print("📚  E-Book Management System  📚")
    print("=" * 40 + Colors.ENDC)


def print_separator():
    print(Colors.OKBLUE + "-" * 40 + Colors.ENDC)


class EbookManager:
    def __init__(self, db_path=DB_PATH):
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self):
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT,
                description TEXT,
                tags TEXT,
                added_at TEXT,
                is_borrowed INTEGER DEFAULT 0,
                borrower TEXT,
                borrowed_at TEXT
            )
            """
        )
        self.conn.commit()

    def add_book(self, title, author="", description="", tags=None):
        tags = tags or []
        self.conn.execute(
            "INSERT INTO books (title, author, description, tags, added_at) VALUES (?, ?, ?, ?, ?)",
            (title, author, description, json.dumps(tags), datetime.utcnow().isoformat()),
        )
        self.conn.commit()

    def list_books(self, only_available=False):
        cur = self.conn.cursor()
        if only_available:
            cur.execute("SELECT * FROM books WHERE is_borrowed = 0 ORDER BY title")
        else:
            cur.execute("SELECT * FROM books ORDER BY title")
        return [dict(row) for row in cur.fetchall()]

    def search(self, q):
        q_like = f"%{q}%"
        cur = self.conn.cursor()
        cur.execute(
            "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? OR description LIKE ? ORDER BY title",
            (q_like, q_like, q_like),
        )
        return [dict(row) for row in cur.fetchall()]

    def borrow_book(self, book_id, borrower_name):
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM books WHERE id=?", (book_id,))
        book = cur.fetchone()
        if not book:
            print(Colors.FAIL + "❌ Book not found." + Colors.ENDC)
            return
        if book["is_borrowed"]:
            print(Colors.WARNING + "⚠️ Book is already borrowed." + Colors.ENDC)
            return
        self.conn.execute(
            "UPDATE books SET is_borrowed=1, borrower=?, borrowed_at=? WHERE id=?",
            (borrower_name, datetime.utcnow().isoformat(), book_id),
        )
        self.conn.commit()
        print(Colors.OKGREEN + "✅ Book borrowed successfully." + Colors.ENDC)

    def return_book(self, book_id):
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM books WHERE id=?", (book_id,))
        book = cur.fetchone()
        if not book:
            print(Colors.FAIL + "❌ Book not found." + Colors.ENDC)
            return
        if not book["is_borrowed"]:
            print(Colors.WARNING + "⚠️ Book is not borrowed." + Colors.ENDC)
            return
        self.conn.execute(
            "UPDATE books SET is_borrowed=0, borrower=NULL, borrowed_at=NULL WHERE id=?",
            (book_id,),
        )
        self.conn.commit()
        print(Colors.OKGREEN + "✅ Book returned successfully." + Colors.ENDC)

    def stats(self):
        cur = self.conn.cursor()
        cur.execute("SELECT COUNT(*) as total FROM books")
        total = cur.fetchone()["total"]
        cur.execute("SELECT COUNT(*) as borrowed FROM books WHERE is_borrowed=1")
        borrowed = cur.fetchone()["borrowed"]
        return {"total": total, "borrowed": borrowed, "available": total - borrowed}

    def close(self):
        self.conn.close()


def menu():
    manager = EbookManager()

    while True:
        print_banner()
        print("1. ➕ Add Book")
        print("2. 📖 List All Books")
        print("3. 🔍 Search Book")
        print("4. 📥 Borrow Book")
        print("5. 📤 Return Book")
        print("6. 📊 Show Stats")
        print("7. 🚪 Exit")
        print_separator()

        choice = input("Enter choice: ").strip()

        if choice == "1":
            title = input("Title: ")
            author = input("Author: ")
            desc = input("Description: ")
            tags = input("Tags (comma separated): ").split(",")
            tags = [t.strip() for t in tags if t.strip()]
            manager.add_book(title, author, desc, tags)
            print(Colors.OKGREEN + "✅ Book added." + Colors.ENDC)

        elif choice == "2":
            books = manager.list_books()
            if not books:
                print(Colors.WARNING + "⚠️ No books found." + Colors.ENDC)
            else:
                for b in books:
                    tags = json.loads(b["tags"]) if b["tags"] else []
                    status = (
                        Colors.FAIL + "Borrowed" + Colors.ENDC
                        if b["is_borrowed"]
                        else Colors.OKGREEN + "Available" + Colors.ENDC
                    )
                    print(
                        f'{Colors.BOLD}#{b["id"]}{Colors.ENDC} "{b["title"]}" by {b["author"]} | {status} | Tags: {tags}'
                    )

        elif choice == "3":
            q = input("Search query: ")
            results = manager.search(q)
            if not results:
                print(Colors.WARNING + "⚠️   No matches found." + Colors.ENDC)
            else:
                for b in results:
                    print(f'#{b["id"]} "{b["title"]}" by {b["author"]}')

        elif choice == "4":
            book_id = int(input("Book ID: "))
            borrower = input("Borrower Name: ")
            manager.borrow_book(book_id, borrower)

        elif choice == "5":
            book_id = int(input("Book ID: "))
            manager.return_book(book_id)

        elif choice == "6":
            stats = manager.stats()
            print(
                f'{Colors.OKCYAN}📊 Total: {stats["total"]}, Borrowed: {stats["borrowed"]}, Available: {stats["available"]}{Colors.ENDC}'
            )

        elif choice == "7":
            manager.close()
            print(Colors.OKBLUE + "👋  Goodbye and Happy Reading." + Colors.ENDC)
            break

        else:
            print(Colors.WARNING + "⚠️ Invalid choice. Try again." + Colors.ENDC)


if __name__ == "__main__":
    menu()
