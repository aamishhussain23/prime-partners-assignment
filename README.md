# Prime Partners — Full Stack Take-Home

My solution for the invoice bug fixes and the RAG design question.

```
part_a/   Python fixes + tests
part_b/   React InvoiceList fix
README.md this file (Parts C and D are here too)
```

## Running it

**Part A (Python):**
```bash
python -m venv .venv
.venv/Scripts/activate        # Windows;  use source .venv/bin/activate on mac/linux
pip install pytest
cd part_a
python invoices.py            # prints a quick demo
pytest test_invoices.py -q    # 4 tests, one per fix
```

**Part B (React):** `part_b/InvoiceList.jsx` replaces the buggy component as-is.

---

## Part A — the three Python bugs

**1. SQL injection (security).**
The query was built with an f-string, so the client name was dropped straight
into the SQL text. If someone passed `x'; DROP TABLE invoices;--` as the name,
the database would run it and delete the table. I switched to a parameterized
query (`WHERE client_name = ?` and pass the value separately) so the value is
always treated as data, never as SQL. I also close the connection in a `finally`
so it doesn't leak.

**2. Off-by-one in the loop (logic).**
The loop ran `range(len(line_items) - 1)`, which stops one item early, so the
last line item was never added to the subtotal. Every invoice came out a bit too
low. I just loop over all the items instead. It's a nasty bug because nothing
crashes, the total is quietly wrong.

**3. Money as float, rounded to a whole number (precision).**
Two things were off. The math ran in float, which can't hold values like 0.1
exactly, and `round(total)` rounded to the nearest whole number so the cents were
gone. On an invoice app that's real money. I moved everything to `Decimal`, built
the amounts from strings so no float sneaks in, and rounded to 2 decimals with
`ROUND_HALF_UP` (normal rounding people expect on a bill).

## Part B — the two React issues

**1. Filter is one keystroke behind.**
The handler set the search state and then filtered using that same state
variable. But `setState` doesn't update the value right away, so on that render
it still held the old text. The list always showed the previous keystroke. I
filter against `e.target.value` instead, which is the current value from the
input. I also derive the filtered list with `useMemo` instead of keeping a second
`filtered` state, so there's only one source of truth.

> If you want the smallest possible change instead of the refactor:
> ```js
> const value = e.target.value;
> setSearchTerm(value);
> setFiltered(invoices.filter(inv =>
>   inv.clientName.toLowerCase().includes(value.toLowerCase())));
> ```

**2. No `key` on the list items.**
The `<li>` elements had no `key`, so React can't tell the items apart between
renders. That gives a console warning and can cause the wrong row to be reused
when the list changes. I added `key={inv.id}` (a stable id, not the array index).

---

## Part C — RAG design

**1. Chunking.**
For plain text I'd split by section or paragraph, around 300–500 tokens with a
small overlap so a sentence doesn't get cut in half. Tables are different, if you
split a table by token count you lose what it means, so I'd keep each table (or a
group of rows) as one chunk and store it as markdown/CSV plus a short summary of
what it holds. Every chunk also gets metadata: doc type, vendor, date, quarter,
page, invoice id. That metadata is what makes precise lookups possible later.
Scanned PDFs get OCR first, and I'd flag low-confidence pages so bad text doesn't
quietly end up in the index.

**2. "What did we spend with Vendor X in Q2?"**
Embed the question, then filter by metadata first (`vendor = X`, `quarter = Q2`)
because I don't want to trust vector similarity for a hard filter like a vendor
name or a date range. Then run vector search inside that filtered set to pull the
right invoice chunks. Pull out the line items, and do the actual sum in code, not
in the LLM, since adding numbers is exact and models aren't. Finally show the
total along with the source documents so the user can check it.

**3. A failure mode I'd worry about.**
Confidently wrong numbers. Naive RAG grabs some relevant chunks, the model adds
them up, and the answer looks solid but is missing an invoice or made a number
up. In finance a wrong total that looks right is worse than "I don't know." So I
do the math in code, always cite the sources and show the rows, and lean on
metadata filtering so I actually get all of Vendor X's Q2 invoices instead of
just the top few similar ones.

---

## Part D — assumptions and what I'd do with more time

**Assumptions**
- The invoices table has at least `client_name` and `total`. The exact schema
  wasn't given, so I kept `SELECT *` but made the input safe.
- `amount` values convert cleanly to `Decimal`, and tax defaults to 18%.
- React invoices have a unique `id` to use as the list key.

**With more time**
- Store money as integer cents (or a DECIMAL column) everywhere, so no float ever
  touches a currency value.
- Add input validation, Pydantic on the Python side and TypeScript/PropTypes on
  the React side.
- Debounce the search and virtualize the list if it gets long.
- Select specific columns instead of `SELECT *`.
- Add CI to run the tests on every push.
