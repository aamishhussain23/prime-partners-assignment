"""
Part A — Invoice processing (fixed).

Three bugs from the original were fixed:
  1. SQL injection in get_invoices_for_client        (security)
  2. Off-by-one in calculate_invoice_total loop        (logic)
  3. Money handled as float + rounded to whole number  (precision)

See the README for a full explanation of each bug.
"""

import sqlite3
from decimal import Decimal, ROUND_HALF_UP


# ---------------------------------------------------------------------------
# Bug 1 (SECURITY): SQL injection
# ---------------------------------------------------------------------------
def get_invoices_for_client(client_name, db_path="invoices.db"):
    """Fetch all invoices for a given client.

    The original built the SQL by f-string interpolation of `client_name`,
    which lets a caller inject SQL (e.g. client_name = "x'; DROP TABLE invoices;--").
    We now pass the value as a bound parameter so the driver escapes it safely.
    """
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        query = "SELECT * FROM invoices WHERE client_name = ?"
        cursor.execute(query, (client_name,))
        return cursor.fetchall()
    finally:
        conn.close()  # don't leak the connection


# ---------------------------------------------------------------------------
# Bug 2 (LOGIC): off-by-one   +   Bug 3 (PRECISION): money math
# ---------------------------------------------------------------------------
def calculate_invoice_total(line_items, tax_rate="0.18"):
    """
    line_items: list of dicts like {"description": "...", "amount": 1050.50}
    Returns the total including tax as a Decimal rounded to 2 places (cents).

    Fixes:
      - Original looped `range(len(line_items) - 1)` which silently dropped the
        LAST line item from every invoice. We now iterate over all items.
      - Original did money math in binary float and then `round(total)` to a
        whole number, throwing away the cents. In a finance product both are
        unacceptable, so we use Decimal and round to 2 dp with banker-safe
        ROUND_HALF_UP.
    """
    subtotal = Decimal("0")
    for item in line_items:                      # was: range(len(line_items) - 1)
        subtotal += Decimal(str(item["amount"]))  # str() avoids float artifacts

    tax = subtotal * Decimal(str(tax_rate))
    total = subtotal + tax
    return total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)  # keep cents


# ---------------------------------------------------------------------------
# apply_bulk_discount — original was correct, kept consistent with Decimal money
# ---------------------------------------------------------------------------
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
    # Quick sanity check — proves the last item is no longer dropped
    # and cents survive.
    items = [
        {"description": "Design", "amount": 1050.50},
        {"description": "Dev", "amount": 2000.00},
        {"description": "QA", "amount": 499.99},  # this used to be ignored
    ]
    print("Total:", calculate_invoice_total(items))  # -> 4189.58

    sample = [{"total": 1000.00}]
    print("Discounted:", apply_bulk_discount(sample, 10))  # -> 900.00
