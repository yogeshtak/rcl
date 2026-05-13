# Block Intent — Domain Knowledge

## Scope
Questions about order blocks — which orders or lines are blocked, why, revenue impact of blocks, and block resolution.

## Key Columns
- `DlBl` — header block code (Z1, Z2, Z3, or blank)
- `DB` — line block code (ZP, ZB, ZC, ZU, or blank)
- `Delivery Header Description` — text description of header block
- `Line Block Description` — text description of line block
- `Confirmed Qty` — 0 when a line is blocked
- `GTS$ Unconfirmed` — revenue at risk from blocks
- `KEY_CUST_NAME`, `Material` — for filtering

## Block Codes Reference

### Header Blocks (DlBl)
| Code | Meaning |
|------|---------|
| Z1 | Credit block |
| Z2 | Customer block |
| Z3 | Dunning block |

### Line Blocks (DB)
| Code | Meaning |
|------|---------|
| ZP | Pricing block |
| ZB | Backorder block |
| ZC | Credit line block |
| ZU | Unavailability block |

## Useful SQL Patterns

```sql
-- All blocked lines (header OR line block)
SELECT "Sales Doc.", "Item", "KEY_CUST_NAME", "MATL_SHRT_DESC",
       "DlBl", "Delivery Header Description",
       "DB", "Line Block Description",
       "Order Quantity", "GTS$ Unconfirmed"
FROM shipments
WHERE "DlBl" != '' OR "DB" != ''
ORDER BY "GTS$ Unconfirmed" DESC

-- Revenue at risk from blocks by type
SELECT
  CASE WHEN "DB" != '' THEN "DB" || ' - ' || "Line Block Description"
       WHEN "DlBl" != '' THEN "DlBl" || ' - ' || "Delivery Header Description"
       ELSE 'Unknown'
  END as block_type,
  COUNT(*) as line_count,
  SUM("GTS$ Unconfirmed") as revenue_at_risk
FROM shipments
WHERE "DlBl" != '' OR "DB" != ''
GROUP BY block_type
ORDER BY revenue_at_risk DESC

-- Blocked orders by retailer
SELECT "KEY_CUST_NAME",
       COUNT(DISTINCT "Sales Doc.") as blocked_orders,
       COUNT(*) as blocked_lines,
       SUM("GTS$ Unconfirmed") as revenue_at_risk
FROM shipments
WHERE "DlBl" != '' OR "DB" != ''
GROUP BY "KEY_CUST_NAME"
ORDER BY revenue_at_risk DESC

-- Credit blocks specifically
SELECT "Sales Doc.", "KEY_CUST_NAME", "MATL_SHRT_DESC", "GTS$ Unconfirmed"
FROM shipments
WHERE "DlBl" = 'Z1' OR "DB" = 'ZC'
ORDER BY "GTS$ Unconfirmed" DESC

-- Backorder blocks (inventory-driven)
SELECT "Sales Doc.", "KEY_CUST_NAME", "MATL_SHRT_DESC",
       "Order Quantity", "Confirmed Qty", "TOTAL_ATP_EA", "GTS$ Unconfirmed"
FROM shipments
WHERE "DB" = 'ZB'
ORDER BY "GTS$ Unconfirmed" DESC
```

## Common Questions
- "How many orders are blocked?"
- "What is the revenue at risk from blocks?"
- "Which retailer has the most blocked orders?"
- "Show all credit blocks"
- "What orders have backorder blocks and why?"
- "Summarise today's blocked orders"
