# Prime Partners — Full Stack Take-Home

Solution to the invoice bug-fix + RAG design assignment.

```
part_a/   Python invoice fixes + pytest tests
part_b/   React InvoiceList fix
README.md this file (Parts C & D live here)
```

## Running it

**Part A (Python):**
```bash
python -m venv .venv
.venv/Scripts/activate        # Windows;  source .venv/bin/activate on mac/linux
pip install pytest
cd part_a
python invoices.py            # demo output
pytest test_invoices.py -q    # 4 passing tests, one per fix
```

**Part B (React):** `part_b/InvoiceList.jsx` is a drop-in replacement for the buggy component.

---

## Part A — The three Python bugs

**1. SQL injection (security).**
`get_invoices_for_client` built the query with an f-string:
`f"...WHERE client_name = '{client_name}'"`. A client name like
`x'; DROP TABLE invoices;--` would execute as SQL. In a finance product that's
data loss / data theft. **Fix:** use a parameterized query
(`WHERE client_name = ?` with `(client_name,)`) so the driver escapes the value.
Also close the connection in a `finally` so we don't leak handles.

**2. Off-by-one loop (logic).**
`for i in range(len(line_items) - 1)` iterates one short, so the **last line item
of every invoice was silently dropped** — every total was under-billed. **Fix:**
iterate over all items (`for item in line_items`). Silent under-counting is the
worst kind: no error, just wrong money.

**3. Money as float, rounded to whole number (precision).**
Two problems: the math ran in binary `float` (e.g. `0.1 + 0.2 != 0.3`), and
`round(total)` rounded to the **nearest whole unit**, throwing away the cents.
On an invoice product both are unacceptable. **Fix:** use `Decimal` throughout,
build amounts from `str()` to avoid float artifacts, and `quantize` to 2 decimal
places with explicit `ROUND_HALF_UP`.

## Part B — The two React issues

**1. Filter lags one keystroke behind.**
`handleSearch` called `setSearchTerm(e.target.value)` and then filtered using
`searchTerm` — but `setState` is asynchronous, so on that render `searchTerm`
still holds the *previous* value. Result: the list always reflects the
second-to-last keystroke. **Fix:** filter against the fresh `e.target.value`
(and I derive the list with `useMemo` instead of a second stale `filtered`
state — single source of truth).

> Minimal-diff alternative (same fix, no refactor):
> ```js
> const value = e.target.value;
> setSearchTerm(value);
> setFiltered(invoices.filter(inv =>
>   inv.clientName.toLowerCase().includes(value.toLowerCase())));
> ```

**2. Missing `key` on list items.**
`{filtered.map(inv => <li>...)}` renders list children without a `key`, so
React can't match elements across renders — console warning plus buggy
reconciliation when the filtered list changes. **Fix:** `key={inv.id}` (a
stable unique id, not the array index).

---

## Part C — RAG design

**1. Chunking.**
I'd chunk **prose** semantically — by section/paragraph, ~300–500 tokens with a
small overlap (~50 tokens) so sentences aren't cut mid-thought — and attach rich
**metadata** to every chunk (doc type, vendor, date, quarter, source page,
`invoice_id`). Tables are different: splitting a table by token count destroys
its meaning, so I'd keep each **table (or logical row group) as one chunk** and
store it in a structured form — markdown/CSV plus a short natural-language
summary of what the table holds — so the embedding captures both the numbers and
their intent. Scanned PDFs go through OCR (with layout detection) first; I'd flag
low-confidence OCR so bad text doesn't silently pollute retrieval.

**2. "What did we spend with Vendor X in Q2?"**
Embed the question → **metadata pre-filter** to `vendor = X` and
`quarter = Q2` (this is the key move: don't rely on vector similarity alone for
hard filters) → vector search within that filtered set to pull the relevant
invoice/expense chunks → pass them to the LLM. But summing money is arithmetic,
not language: I'd have the model return the **structured line items** it found
and do the actual **sum in code** (or via a tool/SQL call over the extracted
figures), then answer with the total **and cite the source documents** so the
user can verify.

**3. Failure mode I'd worry about.**
**Confidently wrong numbers** — naive RAG retrieves *some* relevant chunks, the
LLM adds them up, and it looks authoritative but is incomplete (missed an
invoice) or hallucinated a figure. In finance, a plausible-but-wrong total is
worse than "I don't know." Mitigations: do the arithmetic in code not the LLM;
**always cite sources** and show the underlying rows; return retrieval
confidence and say "I found N invoices totalling …, verify against the source"
rather than a bare number; and prefer metadata filtering + completeness checks
(did I retrieve *all* Q2 Vendor-X docs?) over pure top-k similarity, which can
silently drop matching documents.

---

## Part D — Assumptions & what I'd do differently

**Assumptions**
- `invoices` table has at least `client_name` and `total` columns; exact schema
  unknown, so `SELECT *` is kept but the input is parameterized.
- `amount` values are provided as numbers/strings safely convertible to
  `Decimal`; tax rate defaults to 18%.
- React invoices have a unique `id` field to use as the list key.

**With more time I'd**
- Store money as integer cents (or a DB `NUMERIC`/`DECIMAL` column) end-to-end so
  no float ever touches a currency value.
- Add input validation + typed schemas (Pydantic on the Python side, TS/PropTypes
  on the React side).
- Debounce the search input and paginate/virtualize long invoice lists.
- Return columns explicitly instead of `SELECT *`, and add DB-level constraints.
- Add CI to run the pytest suite and a React test (React Testing Library) on push.
