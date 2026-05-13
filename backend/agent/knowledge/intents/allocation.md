# Allocation Intent — Domain Knowledge

## Scope
Questions about inventory allocation — how much is allocated to each customer or pool, utilisation, and remaining availability.

## Key Columns
- `Allocation Type` — AllOther, Customer Specific, or None
- `Sum_orig_Alloc_EA_AllOther_Specific` — original AllOther allocation (eaches)
- `Sum_Cur_Ord_EA_AllOther_Specific` — current orders against AllOther allocation
- `Sum_Rem_Alloc_EA_AllOther_Specific` — remaining AllOther allocation
- `Sum_Orig_Alloc_EA_Customer_Specific` — original Customer-Specific allocation
- `Sum_Cur_Ord_EA_Customer_Specific` — current orders against Customer-Specific
- `Sum_Rem_Alloc_EA_Customer_Specific` — remaining Customer-Specific allocation
- `KEY_CUST_NAME` — retailer name for customer-specific context

## Useful SQL Patterns

```sql
-- Allocation utilisation by type
SELECT "Allocation Type",
       SUM("Sum_orig_Alloc_EA_AllOther_Specific") as total_allother_orig,
       SUM("Sum_Cur_Ord_EA_AllOther_Specific") as total_allother_used,
       SUM("Sum_Rem_Alloc_EA_AllOther_Specific") as total_allother_rem,
       SUM("Sum_Orig_Alloc_EA_Customer_Specific") as total_cs_orig,
       SUM("Sum_Cur_Ord_EA_Customer_Specific") as total_cs_used,
       SUM("Sum_Rem_Alloc_EA_Customer_Specific") as total_cs_rem
FROM shipments
GROUP BY "Allocation Type"

-- Customer-specific allocation remaining by retailer
SELECT "KEY_CUST_NAME",
       SUM("Sum_Orig_Alloc_EA_Customer_Specific") as allocated,
       SUM("Sum_Cur_Ord_EA_Customer_Specific") as used,
       SUM("Sum_Rem_Alloc_EA_Customer_Specific") as remaining,
       ROUND(100.0 * SUM("Sum_Cur_Ord_EA_Customer_Specific") /
             NULLIF(SUM("Sum_Orig_Alloc_EA_Customer_Specific"), 0), 1) as utilisation_pct
FROM shipments
WHERE "Allocation Type" = 'Customer Specific'
GROUP BY "KEY_CUST_NAME"
ORDER BY utilisation_pct DESC

-- Materials with over-allocated customer-specific orders
SELECT "Material", "MATL_SHRT_DESC", "KEY_CUST_NAME",
       "Sum_Orig_Alloc_EA_Customer_Specific" as orig,
       "Sum_Cur_Ord_EA_Customer_Specific" as ordered,
       "Sum_Rem_Alloc_EA_Customer_Specific" as remaining
FROM shipments
WHERE "Sum_Rem_Alloc_EA_Customer_Specific" < 0
GROUP BY "Material", "KEY_CUST_NAME"
```

## Common Questions
- "How much allocation is remaining for [retailer]?"
- "What is the allocation utilisation by customer?"
- "Which products have used up their allocation?"
- "Show AllOther vs Customer-Specific allocation breakdown"
