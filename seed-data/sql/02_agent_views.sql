-- The only ERP surface agents may read. vendor_bank_accounts is deliberately absent.
-- Both schemas are owned by dbo, so SELECT on SCHEMA::agent is enough to read the
-- views and grants nothing on the tables behind them.
IF SCHEMA_ID('agent') IS NULL EXEC('CREATE SCHEMA agent AUTHORIZATION dbo');
GO
-- The email is for the workflow's write step: it is the only address a supplier email may go to.
CREATE OR ALTER VIEW agent.vendors AS
SELECT vendor_id, name, email, is_confidential
FROM dbo.vendors;
GO
CREATE OR ALTER VIEW agent.po_summary AS
SELECT po.po_number, po.vendor_id, po.order_date, po.status,
       l.line_no, l.item_code, l.description, l.qty_ordered, l.unit_price
FROM dbo.purchase_orders po
JOIN dbo.po_lines l ON l.po_number = po.po_number;
GO
CREATE OR ALTER VIEW agent.receipts AS
SELECT receipt_number, po_number, line_no, item_code, qty_received, received_on
FROM dbo.goods_receipts;
GO
CREATE OR ALTER VIEW agent.invoice_history AS
SELECT invoice_number, vendor_id, po_number, receipt_number, invoice_date,
       total, match_status, payment_status, scan_path
FROM dbo.invoices;
GO
CREATE OR ALTER VIEW agent.rate_card AS
SELECT vendor_id, item_code, description, contract_price,
       price_tolerance_pct, qty_tolerance_pct, effective_from
FROM dbo.rate_card;
GO
