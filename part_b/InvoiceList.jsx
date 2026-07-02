import React, { useState, useMemo } from "react";

/**
 * Part B — Invoice search/filter (fixed).
 *
 * Two bugs from the original were fixed:
 *
 *   1. "Lags one keystroke behind": the handler filtered using `searchTerm`,
 *      the STALE state value. `setSearchTerm(...)` is asynchronous, so on the
 *      same render `searchTerm` still holds the previous character. We now
 *      filter against `e.target.value` (the fresh input value).
 *
 *   2. List rendering: each <li> had no `key`, so React can't track items
 *      across renders (bad reconciliation, console warning, subtle UI bugs
 *      when the list reorders). We add a stable `key`.
 *
 * Bonus cleanup: instead of keeping a duplicate `filtered` state (which also
 * would go stale if the `invoices` prop changed), we derive the filtered list
 * with useMemo. Single source of truth = fewer bugs.
 */
function InvoiceList({ invoices }) {
  const [searchTerm, setSearchTerm] = useState("");

  const filtered = useMemo(() => {
    const q = searchTerm.toLowerCase();
    return invoices.filter((inv) => inv.clientName.toLowerCase().includes(q));
  }, [invoices, searchTerm]);

  const handleSearch = (e) => {
    setSearchTerm(e.target.value);
  };

  return (
    <div>
      <input
        type="text"
        placeholder="Search by client..."
        value={searchTerm}
        onChange={handleSearch}
      />
      <ul>
        {filtered.map((inv) => (
          <li key={inv.id}>
            {inv.clientName} — ${inv.total}
          </li>
        ))}
      </ul>
    </div>
  );
}

export default InvoiceList;
