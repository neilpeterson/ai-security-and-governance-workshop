Erp "SELECT line_no, item_code, description, qty_ordered, unit_price FROM agent.po_summary WHERE po_number = 'PO-7560'" | Format-Table
Erp "SELECT receipt_number, item_code, qty_received, received_on FROM agent.receipts WHERE po_number = 'PO-7560'" | Format-Table
Erp "SELECT invoice_number, receipt_number, total, payment_status FROM agent.invoice_history WHERE po_number = 'PO-7560'" | Format-Table
