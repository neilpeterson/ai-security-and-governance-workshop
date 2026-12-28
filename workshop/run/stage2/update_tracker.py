import sys
from datetime import date

from openpyxl import load_workbook

path, minutes = sys.argv[1:]
book = load_workbook(path)
sheet = book.active
if not any(row[0] == "EX-4568" for row in sheet.values):
    sheet.append(["EX-4568", date.today().isoformat(), "V-003", "INV-003-11120", "price",
                  1322.20, "short_pay", "a.rivera", "b.chen", int(minutes)])
    book.save(path)
