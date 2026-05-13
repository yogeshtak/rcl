# Business Rules & Data Dictionary

## Fill Rate Metrics

- **UFR% (Unit Fill Rate)** = `Confirmed Qty` / `Order Quantity`
  - Measures what fraction of ordered units were confirmed for shipment.
  - 1.0 = fully confirmed; 0.0 = completely unconfirmed (blocked).
  - Stored as a decimal (0.0–1.0). Multiply by 100 to display as percentage.

- **FR% (Financial Fill Rate)** = `GTS$ Confirmed` / `GTS$ Order`
  - Same concept as UFR% but weighted by unit price.
  - Useful for revenue impact analysis.

- **GTS$ (Gross Trade Sales dollars)** = quantity × list price.
  - `GTS$ Order` = total $ value of what was ordered.
  - `GTS$ Confirmed` = $ value of confirmed portion.
  - `GTS$ Unconfirmed` = revenue at risk.

## Order Blocks

### Header-level blocks (DlBl column) — affect the entire order
| Code | Meaning |
|------|---------|
| Z1 | Credit block — customer credit limit exceeded |
| Z2 | Customer block — customer account issue |
| Z3 | Dunning block — customer has overdue invoices |
| (blank) | No header block |

### Line-level blocks (DB column) — affect individual line items
| Code | Meaning |
|------|---------|
| ZP | Pricing block — price not maintained in system |
| ZB | Backorder block — insufficient confirmed stock |
| ZC | Credit line block — credit issue at line level |
| ZU | Unavailability block — product unavailable |
| (blank) | No line block |

**A line is blocked if DB is not blank. Confirmed Qty will be 0 for blocked lines.**

## Inventory Concepts

- **ATP (Available to Promise)** = inventory available to commit to orders. Split by DC (UD20, UD30, US16, US19).
- **TOTAL_ATP_EA** = sum of ATP across all 4 DCs.
- **QI Hold** = inventory in quality inspection — not available for shipment.
- **Blocked Inventory** = inventory held for internal reasons — not ATP.
- **In-Transit** = inventory moving between locations — not yet available.

## Allocation Types

- **AllOther** — general pool allocation shared across customers.
- **Customer Specific** — allocation ring-fenced for a specific retailer.
- **None** — no allocation constraint.

**Remaining allocation** = Original Allocation − Current Orders against that allocation.

## Flags Interpretation

- **NPI_Line_Flag = TRUE** → New Product Introduction line that will ship late (ship date > requested delivery date). Indicates potential service issue.
- **FUTURE_DATED_PO_FLAG = TRUE** → Customer placed a long-lead order (>14 days). Useful for demand planning visibility.
- **Display_Line_Flag = TRUE** → Special display/promotional order line.
- **Osas_Flag = TRUE** → Out-of-stock avoidance strategy in place.

## Distribution Centres

| DC Code | Description |
|---------|-------------|
| UD20 | Distribution Centre UD20 |
| UD30 | Distribution Centre UD30 |
| US16 | Distribution Centre US16 |
| US19 | Distribution Centre US19 (default shipping point) |

## Date Columns

All date columns are stored as TEXT in DD-Mon-YYYY format (e.g. "15-Jan-2026").
When filtering by date in SQL use string comparison carefully, or use:
```sql
date(substr("Created on", 8, 4) || '-' ||
     CASE substr("Created on", 4, 3)
       WHEN 'Jan' THEN '01' WHEN 'Feb' THEN '02' WHEN 'Mar' THEN '03'
       WHEN 'Apr' THEN '04' WHEN 'May' THEN '05' WHEN 'Jun' THEN '06'
       WHEN 'Jul' THEN '07' WHEN 'Aug' THEN '08' WHEN 'Sep' THEN '09'
       WHEN 'Oct' THEN '10' WHEN 'Nov' THEN '11' WHEN 'Dec' THEN '12'
     END || '-' || substr("Created on", 1, 2))
```

## Common SQL Patterns

```sql
-- Orders with any block (header or line)
SELECT * FROM shipments WHERE "DlBl" != '' OR "DB" != ''

-- Fully confirmed orders
SELECT * FROM shipments WHERE "Confirmed Qty" = "Order Quantity"

-- Revenue at risk (unconfirmed $)
SELECT SUM("GTS$ Unconfirmed") FROM shipments WHERE "DB" != ''

-- Average UFR by retailer
SELECT "KEY_CUST_NAME", ROUND(AVG("UFR%") * 100, 2) as "UFR%"
FROM shipments GROUP BY "KEY_CUST_NAME" ORDER BY "UFR%" DESC

-- Low ATP items
SELECT "Material", "MATL_SHRT_DESC", "TOTAL_ATP_EA"
FROM shipments WHERE "TOTAL_ATP_EA" < 500 GROUP BY "Material"
```
