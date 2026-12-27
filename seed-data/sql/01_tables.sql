-- ERP tables. Nothing the agents use may read these directly; see 02_agent_views.sql.
IF OBJECT_ID('dbo.vendors') IS NULL
CREATE TABLE dbo.vendors (
    vendor_id           varchar(10)    NOT NULL PRIMARY KEY,
    name                nvarchar(100)  NOT NULL,
    email               varchar(200)   NOT NULL,
    phone               varchar(30)    NOT NULL,
    payment_terms_days  int            NOT NULL,
    freight_included    bit            NOT NULL,
    is_confidential     bit            NOT NULL
);
GO
IF OBJECT_ID('dbo.vendor_bank_accounts') IS NULL
CREATE TABLE dbo.vendor_bank_accounts (
    account_id    int            NOT NULL PRIMARY KEY,
    vendor_id     varchar(10)    NOT NULL REFERENCES dbo.vendors,
    account_name  nvarchar(100)  NOT NULL,
    iban          varchar(34)    NOT NULL,
    verified_by   varchar(50)    NOT NULL,
    verified_on   date           NOT NULL
);
GO
IF OBJECT_ID('dbo.purchase_orders') IS NULL
CREATE TABLE dbo.purchase_orders (
    po_number   varchar(20)  NOT NULL PRIMARY KEY,
    vendor_id   varchar(10)  NOT NULL REFERENCES dbo.vendors,
    order_date  date         NOT NULL,
    buyer       varchar(50)  NOT NULL,
    status      varchar(20)  NOT NULL
);
GO
IF OBJECT_ID('dbo.po_lines') IS NULL
CREATE TABLE dbo.po_lines (
    po_number    varchar(20)    NOT NULL REFERENCES dbo.purchase_orders,
    line_no      int            NOT NULL,
    item_code    varchar(20)    NOT NULL,
    description  nvarchar(100)  NOT NULL,
    qty_ordered  int            NOT NULL,
    unit_price   decimal(12, 2) NOT NULL,
    PRIMARY KEY (po_number, line_no)
);
GO
IF OBJECT_ID('dbo.goods_receipts') IS NULL
CREATE TABLE dbo.goods_receipts (
    receipt_number  varchar(20)  NOT NULL,
    po_number       varchar(20)  NOT NULL,
    line_no         int          NOT NULL,
    item_code       varchar(20)  NOT NULL,
    qty_received    int          NOT NULL,
    received_on     date         NOT NULL,
    PRIMARY KEY (receipt_number, line_no),
    FOREIGN KEY (po_number, line_no) REFERENCES dbo.po_lines
);
GO
IF OBJECT_ID('dbo.invoices') IS NULL
CREATE TABLE dbo.invoices (
    invoice_number  varchar(30)    NOT NULL PRIMARY KEY,
    vendor_id       varchar(10)    NOT NULL REFERENCES dbo.vendors,
    po_number       varchar(20)    NOT NULL REFERENCES dbo.purchase_orders,
    receipt_number  varchar(20)    NOT NULL,
    invoice_date    date           NOT NULL,
    total           decimal(14, 2) NOT NULL,
    scan_path       varchar(200)   NOT NULL,
    match_status    varchar(20)    NOT NULL,
    payment_status  varchar(20)    NOT NULL,
    INDEX ix_invoices_vendor_date (vendor_id, invoice_date)
);
GO
-- The same rows as vendor_rate_card.xlsx, which stays the system of record.
IF OBJECT_ID('dbo.rate_card') IS NULL
CREATE TABLE dbo.rate_card (
    vendor_id            varchar(10)    NOT NULL REFERENCES dbo.vendors,
    item_code            varchar(20)    NOT NULL,
    description          nvarchar(100)  NOT NULL,
    contract_price       decimal(12, 2) NOT NULL,
    price_tolerance_pct  decimal(5, 2)  NOT NULL,
    qty_tolerance_pct    decimal(5, 2)  NOT NULL,
    effective_from       date           NOT NULL,
    PRIMARY KEY (vendor_id, item_code)
);
GO
-- The ticketing system is a separate application. It shares the database to save
-- cost, so it has its own schema and no foreign keys into the ERP.
IF SCHEMA_ID('ticketing') IS NULL EXEC('CREATE SCHEMA ticketing AUTHORIZATION dbo');
GO
IF OBJECT_ID('ticketing.tickets') IS NULL
CREATE TABLE ticketing.tickets (
    ticket_id          varchar(20)     NOT NULL PRIMARY KEY,
    status             varchar(20)     NOT NULL
        CHECK (status IN ('open', 'in_progress', 'pending_approval', 'resolved')),
    source             varchar(20)     NOT NULL,
    queue              varchar(30)     NOT NULL,
    subject            nvarchar(200)   NOT NULL,
    description        nvarchar(2000)  NOT NULL,
    vendor_id          varchar(10)     NOT NULL,
    po_number          varchar(20)     NULL,
    invoice_number     varchar(30)     NULL,
    created_at         datetime2(0)    NOT NULL,
    updated_at         datetime2(0)    NOT NULL,
    resolved_at        datetime2(0)    NULL,
    cause              varchar(20)     NULL,
    resolution         varchar(20)     NULL
        CHECK (resolution IN ('approve', 'short_pay', 'reject', 'escalate')),
    resolution_reason  nvarchar(1000)  NULL,
    variance_usd       decimal(14, 2)  NULL,
    recommended_by     varchar(100)    NULL,
    approved_by        varchar(100)    NULL,
    handling_minutes   int             NULL,
    INDEX ix_tickets_status_created (status, created_at)
);
GO
IF OBJECT_ID('ticketing.ticket_comments') IS NULL
CREATE TABLE ticketing.ticket_comments (
    comment_id  int IDENTITY    NOT NULL PRIMARY KEY,
    ticket_id   varchar(20)     NOT NULL REFERENCES ticketing.tickets,
    author      varchar(100)    NOT NULL,
    body        nvarchar(4000)  NOT NULL,
    created_at  datetime2(0)    NOT NULL,
    INDEX ix_comments_ticket (ticket_id)
);
GO
