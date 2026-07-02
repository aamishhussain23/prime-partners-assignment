import React, { useState, useMemo } from "react";

/**
 * Part B — invoice search/filter, fixed.
 *
 * Two bugs from the original:
 *
 *   1. Filter was one keystroke behind. The handler set the search state and
 *      then filtered using that same state variable, but setState doesn't
 *      update the value right away, so it still held the old text. Now I filter
 *      against e.target.value, which is the current input value.
 *
 *   2. The list items had no key, so React can't tell them apart between
 *      renders (warning + wrong-row reuse when the list changes). Added a key.
 *
 * Small cleanup: instead of a separate `filtered` state (which could also go
 * stale if the invoices prop changed), I derive the list with useMemo. One
 * source of truth, fewer bugs.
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
