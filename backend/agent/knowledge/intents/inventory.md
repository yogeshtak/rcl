# Inventory Intent — Domain Knowledge

## Scope
Questions about stock levels, ATP (available to promise), QI holds, blocked inventory, in-transit stock, and inbound forecasts.

## Key Columns
- `TOTAL_ATP_EA` / `TOTAL_ATP_CS` — network-wide available inventory
- `{DC}_ATP_EA` / `{DC}_ATP_CS` — per-DC ATP (UD20, UD30, US16, US19)
- `{DC}_Inventory_QI_Hold_EA` — quality inspection hold
- `{DC}_Blocked_Inventory_EA` — blocked inventory
- `NETWORK_IN_TRANSIT_EA` — in-transit across network
- `{DC}_IN_TRANSIT_EA` — per-DC in-transit
- `INBOUND_CW` … `INBOUND_CW12` — 13-week inbound forecast
- `Inbound_arrival_value` / `Inbound_Arrival_date` — next arrival details
- `CW`, `CW+1` … `CW+12` — weekly color indicators (Green/Yellow/Red)

## Useful SQL Patterns

```sql
-- Low ATP by SKU (risk items)
SELECT "Material", "MATL_SHRT_DESC", "SC_FRAN_DESC",
       AVG("TOTAL_ATP_EA") as avg_atp_ea,
       AVG("TOTAL_ATP_CS") as avg_atp_cs
FROM shipments
GROUP BY "Material", "MATL_SHRT_DESC", "SC_FRAN_DESC"
ORDER BY avg_atp_ea ASC

-- DC breakdown for a specific SKU
SELECT "Material", "MATL_SHRT_DESC",
       AVG("UD20_ATP_EA") as UD20, AVG("UD30_ATP_EA") as UD30,
       AVG("US16_ATP_EA") as US16, AVG("US19_ATP_EA") as US19,
       AVG("TOTAL_ATP_EA") as total
FROM shipments
WHERE "Material" = 'SC1001'
GROUP BY "Material", "MATL_SHRT_DESC"

-- QI hold summary by material
SELECT "Material", "MATL_SHRT_DESC",
       SUM("UD20_Inventory_QI_Hold_EA" + "UD30_Inventory_QI_Hold_EA" +
           "US16_Inventory_QI_Hold_EA" + "US19_Inventory_QI_Hold_EA") as total_qi_hold_ea
FROM shipments
GROUP BY "Material", "MATL_SHRT_DESC"
ORDER BY total_qi_hold_ea DESC

-- Inbound forecast next 4 weeks
SELECT "Material", "MATL_SHRT_DESC",
       AVG("INBOUND_CW") as cw0, AVG("INBOUND_CW1") as cw1,
       AVG("INBOUND_CW2") as cw2, AVG("INBOUND_CW3") as cw3
FROM shipments
GROUP BY "Material", "MATL_SHRT_DESC"

-- Red CW weeks (supply risk weeks)
SELECT "Material", "MATL_SHRT_DESC", COUNT(*) as red_week_rows
FROM shipments
WHERE "CW" = 'Red' OR "CW+1" = 'Red' OR "CW+2" = 'Red'
GROUP BY "Material", "MATL_SHRT_DESC"
ORDER BY red_week_rows DESC
```

## Common Questions
- "Which SKUs have low ATP?"
- "What is the ATP for [SKU] at [DC]?"
- "Show inbound forecast for next 4 weeks"
- "How much inventory is in QI hold?"
- "Which DCs are at risk (Red weeks)?"
