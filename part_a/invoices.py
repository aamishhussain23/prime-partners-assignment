"""
Part A — invoice processing, fixed.

Three bugs were fixed here:
  1. SQL injection in get_invoices_for_client   (security)
  2. Off-by-one in the total loop               (logic)
  3. Money in float + rounded to whole number   (precision)

The README explains each one.
"""

import sqlite3
from decimal import Decimal, ROUND_HALF_UP


# Bug 1 (security): SQL injection
def get_invoices_for_client(client_name, db_path="invoices.db"):
    """Fetch all invoices for a given client.

    The old version built the query with an f-string, so a name like
    "x'; DROP TABLE invoices;--" would run as SQL and drop the table.
    Now the value goes in through a ? placeholder, so it's always data.
    """
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        query = "SELECT * FROM invoices WHERE client_name = ?"
        cursor.execute(query, (client_name,))
        return cursor.fetchall()
    finally:
        conn.close()  # don't leak the connection


# Bug 2 (logic): off-by-one   +   Bug 3 (precision): money math
def calculate_invoice_total(line_items, tax_rate="0.18"):
    """
    line_items: list of dicts like {"description": "...", "amount": 1050.50}
    Returns the total including tax, as a Decimal with 2 decimals.

    Fixes:
      - The old loop ran range(len(line_items) - 1), which skipped the last
        item every time. Now it goes over all of them.
      - The old code did money math in float and then round(total) to a whole
        number, losing the cents. Now it uses Decimal and rounds to 2 places.
    """
    subtotal = Decimal("0")
    for item in line_items:                       # was: range(len(line_items) - 1)
        subtotal += Decimal(str(item["amount"]))  # str() so float doesn't sneak in

    tax = subtotal * Decimal(str(tax_rate))
    total = subtotal + tax
    return total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)  # keep the cents


# This one wasn't buggy. Just kept it in Decimal so the money stays consistent.
def apply_bulk_discount(invoices, discount_percent):
    """
    Applies a discount to a batch of invoices.
    Mutates and returns the list.
    """
    rate = Decimal(str(discount_percent)) / Decimal("100")
    for invoice in invoices:
        total = Decimal(str(invoice["total"]))
        invoice["total"] = (total - (total * rate)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    return invoices


if __name__ == "__main__":
    # Quick check: the last item is no longer skipped and the cents survive.
    items = [
        {"description": "Design", "amount": 1050.50},
        {"description": "Dev", "amount": 2000.00},
        {"description": "QA", "amount": 499.99},  # used to be ignored
    ]
    print("Total:", calculate_invoice_total(items))  # -> 4189.58

    sample = [{"total": 1000.00}]
    print("Discounted:", apply_bulk_discount(sample, 10))  # -> 900.00
