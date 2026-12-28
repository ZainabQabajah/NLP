# The knowledge base: faqs.csv -> a SQLite table -> a Whoosh index (Code 16.3 and 16.4)
import csv
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from whoosh.fields import ID, STORED, TEXT, Schema
from whoosh.filedb.filestore import RamStorage
from whoosh.qparser import OrGroup, QueryParser

FOLDER = Path(__file__).parent
DB_PATH = FOLDER / "faqs.db"

LETTERS = str.maketrans("أإآىؤئة", "ااايويه")
# Words that say how a question is asked, not what it is about. Without this list
# "قديش البيتزا؟" would match the price of bread through the word "قديش".
STOP_WORDS = set("""في من علي عن هل ما هي هو يا لو او مع كل انا انت انتو عندكم عندك عندي لديكم يوجد فيه
                    شو كيف كم اي لاي متي وين اين قديش بكم سعر حق ممكن بدي بقدر اريد اطلب اذا""".split())


def normalize(text):
    """One spelling for the question and the FAQ: no tashkeel, one alef, and no "ال" at the start of a word."""
    text = re.sub(r"[\u064B-\u0652\u0640]", "", text.lower()).translate(LETTERS)
    words = [re.sub(r"^(وال|بال|لل|ال)(?=\w{3})", "", word) for word in re.findall(r"\w+", text)]
    return " ".join(word for word in words if word not in STOP_WORDS)


# ---------- SQLite ----------
def load_faqs(csv_path=FOLDER / "faqs.csv"):
    """The table is filled again from the CSV at every start, so editing the CSV is enough to update the bot."""
    with open(csv_path, encoding="utf-8-sig", newline="") as file:
        rows = [(row["question"], row["keywords"], row["answer"]) for row in csv.DictReader(file)]
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS faqs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL, keywords TEXT NOT NULL, answer TEXT NOT NULL
            )
        """)
        conn.execute("DELETE FROM faqs")
        conn.executemany("INSERT INTO faqs (question, keywords, answer) VALUES (?, ?, ?)", rows)


def get_faqs():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        return conn.execute("SELECT question, keywords, answer FROM faqs").fetchall()


# ---------- Whoosh ----------
def build_faq_index(rows):
    index = RamStorage().create_index(Schema(doc_id=ID(stored=True), words=TEXT, answer=STORED))
    writer = index.writer()
    for i, (question, keywords, answer) in enumerate(rows):
        writer.add_document(doc_id=str(i), words=normalize(f"{question} {keywords}"), answer=answer)
    writer.commit()
    return index


def find_answer(question, index, threshold=2.0):
    parser = QueryParser("words", index.schema, group=OrGroup, plugins=[])   # no plugins: "?" and "*" are plain text
    with index.searcher() as searcher:
        results = searcher.search(parser.parse(normalize(question)), limit=1)
        if not results or results.score(0) < threshold:
            return None
        return results[0]["answer"]
