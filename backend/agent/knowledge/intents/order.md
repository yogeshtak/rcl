# Order Intent — Domain Knowledge

## Scope
Questions about sales orders, order status, delivery dates, quantities ordered vs confirmed, order priorities, messages, and PO information.

## Key Columns
- `Sales Doc.` — order number
- `Item` — line item (one order can have multiple lines)
- `Created on` — when the order was placed
- `Req. dlv. dt.` — when the customer needs it
- `Order Quantity` — what the customer asked for
- `Confirmed Qty` — what we can ship
- `UFR%` — fill rate at unit level
- `PO Number` — customer's purchase order reference
- `Message` — special instructions (PRIORITY, SEASONAL, PROMO, etc.)
- `SHIP_DT` — actual/planned ship date
- `NPI_Line_Flag` — late shipment risk

## Useful SQL Patterns

```sql
-- Orders created this month
SELECT "Sales Doc.", "Name 1", "Created on", "Order Quantity", "Confirmed Qty", "UFR%"
FROM shipments
WHERE "Created on" LIKE '%-Jan-2026' OR "Created on" LIKE '%-Feb-2026'

-- Priority orders not fully confirmed
SELECT DISTINCT "Sales Doc.", "Name 1", "PO Number", "Order Quantity", "Confirmed Qty"
FROM shipments
WHERE "Message" LIKE '%PRIORITY%' AND "UFR%" < 1.0

-- Orders with future-dated PO flag
SELECT "Sales Doc.", "Item", "Name 1", "Material", "FUTURE_DATED_PO_FLAG", "Req. dlv. dt."
FROM shipments WHERE "FUTURE_DATED_PO_FLAG" = 'TRUE'

-- Late shipments (NPI flag)
SELECT "Sales Doc.", "Item", "MATL_SHRT_DESC", "Req. dlv. dt.", "SHIP_DT"
FROM shipments WHERE "NPI_Line_Flag" = 'TRUE'

-- Order summary by retailer
SELECT "KEY_CUST_NAME",
       COUNT(DISTINCT "Sales Doc.") as orders,
       SUM("Order Quantity") as total_ordered,
       SUM("Confirmed Qty") as total_confirmed,
       ROUND(AVG("UFR%") * 100, 1) as avg_ufr_pct
FROM shipments
GROUP BY "KEY_CUST_NAME"
ORDER BY total_ordered DESC
```

## Common Questions
- "How many orders are open/pending?"
- "What is the fill rate for [retailer/SKU]?"
- "Show me priority shipments"
- "Which orders are late / have NPI flag?"
- "What is the GTS$ for [time period]?"
