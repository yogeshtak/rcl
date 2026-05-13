# Database Schema

## Table: `shipments`

The `shipments` table contains one row per sales order line item. It covers the period January–April 2026 for a CPG (consumer packaged goods) company selling to major US retailers.

### Core Order / Line Fields

| Column | Type | Description |
|--------|------|-------------|
| `Sales Doc.` | INTEGER | Sales order number (SAP sales document) |
| `Item` | INTEGER | Line item number (10, 20, 30…) |
| `Name 1` | TEXT | Distribution centre / warehouse name (e.g. "WALMART DC 6001") |
| `Sold-to-pt` | INTEGER | SAP sold-to party number |
| `Created on` | TEXT | Order creation date (DD-Mon-YYYY) |
| `Req. dlv. dt.` | TEXT | Requested delivery date (DD-Mon-YYYY) |
| `Material` | TEXT | SAP material number (e.g. "SC1001") |
| `DlBl` | TEXT | Delivery header block code: Z1=Credit block, Z2=Customer block, Z3=Dunning block, blank=no block |
| `DB` | TEXT | Line-level block code: ZP=Pricing block, ZB=Backorder block, ZC=Credit line block, ZU=Unavailability block, blank=no block |
| `ItCa` | TEXT | Item category (TAN = standard) |
| `SU` | TEXT | Sales unit (CS = case) |
| `Shpt` | TEXT | Shipping point |
| `MAD Date` | TEXT | Material availability date |
| `GI Date` | TEXT | Goods issue date |
| `Order Quantity` | INTEGER | Ordered quantity in eaches |
| `Route` | TEXT | Shipping route |
| `PO Number` | TEXT | Customer purchase order number |
| `Message` | TEXT | Order special message (e.g. "PRIORITY SHIPMENT - SEASONAL") |
| `Delivery Header Description` | TEXT | Description of header block |
| `Line Block Description` | TEXT | Description of line block |
| `Forward_Scheduling_Flag` | TEXT | TRUE/FALSE — forward scheduling active |
| `Confirmed Qty` | INTEGER | Confirmed quantity in eaches (0 if blocked) |
| `SHIP_DT` | TEXT | Actual or planned ship date |

### Product Classification

| Column | Description |
|--------|-------------|
| `MATL_SHRT_DESC` | Material short description |
| `SC_GBU_DESC` | Global Business Unit (Self Care, Skin Care) |
| `SC_FRAN_DESC` | Franchise / brand family (Neutrogena, Aveeno, RoC, Clean & Clear) |
| `SC_CAT_DESC` | Category (Sun, Moisturiser, Acne, Body, Anti-Age) |
| `SC_BRND_DESC` | Brand |
| `MATL_PARNT_CD` | Parent material code |
| `MATL_PARNT_DESC` | Parent material description |
| `DSTN_CHN_STS_CD` | Distribution channel status code |
| `EA_PER_CASE_MEAS` | Eaches per case |
| `EA_PER_LYR_MEAS` | Eaches per layer |
| `EA_PER_PLLT_MEAS` | Eaches per pallet |
| `CUST_MATL_NUM` | Customer material number |

### Flags

| Column | Description |
|--------|-------------|
| `Display_Line_Flag` | TRUE if this is a display/promotional order line |
| `NPI_Line_Flag` | TRUE if ship date is after requested delivery date (late shipment flag) |
| `FUTURE_DATED_PO_FLAG` | TRUE if PO lead time > 14 days |
| `SCDC_FLAG` | Supply chain DC flag |
| `Osas_Flag` | Out-of-stock avoidance strategy flag |
| `Ztrailer_Flag` | Trailer-level shipping flag |
| `ZSDInventory_Flag` | Inventory tracking flag |

### Financial Metrics

| Column | Description |
|--------|-------------|
| `List price` | Unit list price in USD |
| `Unit unconfirmed` | Quantity not confirmed (Order Quantity − Confirmed Qty) |
| `GTS$ Order` | Gross Trade Sales $ for ordered quantity |
| `GTS$ Confirmed` | Gross Trade Sales $ for confirmed quantity |
| `GTS$ Unconfirmed` | Gross Trade Sales $ for unconfirmed quantity |
| `UFR%` | Unit Fill Rate = Confirmed Qty / Order Quantity (0.0–1.0) |
| `FR%` | Financial Fill Rate = GTS$ Confirmed / GTS$ Order (0.0–1.0) |
| `Report refreshed dt` | Date data was last refreshed |

### DC Inventory — ATP (Available to Promise)

Four distribution centres: **UD20, UD30, US16, US19**

| Column Pattern | Description |
|----------------|-------------|
| `{DC}_ATP_EA` | ATP in eaches at that DC |
| `{DC}_ATP_CS` | ATP in cases at that DC |
| `TOTAL_ATP_EA` | Sum of ATP eaches across all 4 DCs |
| `TOTAL_ATP_CS` | Sum of ATP cases across all 4 DCs |

### DC Inventory — Quality Hold & Blocked

| Column Pattern | Description |
|----------------|-------------|
| `{DC}_Inventory_QI_Hold_EA` | Quantity in QI (quality inspection) hold — eaches |
| `{DC}_Inventory_QI_Hold_CS` | QI hold — cases |
| `{DC}_Blocked_Inventory_EA` | Blocked inventory — eaches |
| `{DC}_Blocked_Inventory_CS` | Blocked inventory — cases |

### In-Transit Inventory

| Column | Description |
|--------|-------------|
| `NETWORK_IN_TRANSIT_EA` | Total network in-transit eaches |
| `{DC}_IN_TRANSIT_EA` | In-transit eaches for each DC |

### Inbound Forecast (13 weeks)

| Column | Description |
|--------|-------------|
| `INBOUND_CW` | Inbound units in current week |
| `INBOUND_CW1` … `INBOUND_CW12` | Inbound units in future weeks 1–12 |
| `Inbound_arrival_value` | Next expected inbound arrival quantity |
| `Inbound_Arrival_date` | Date of next expected inbound arrival |

### Allocation

| Column | Description |
|--------|-------------|
| `Allocation Type` | AllOther, Customer Specific, or None |
| `Sum_orig_Alloc_EA_AllOther_Specific` | Original AllOther allocation (eaches) |
| `Sum_Cur_Ord_EA_AllOther_Specific` | Current orders against AllOther allocation |
| `Sum_Rem_Alloc_EA_AllOther_Specific` | Remaining AllOther allocation |
| `Sum_Orig_Alloc_EA_Customer_Specific` | Original Customer-Specific allocation |
| `Sum_Cur_Ord_EA_Customer_Specific` | Current orders against Customer-Specific allocation |
| `Sum_Rem_Alloc_EA_Customer_Specific` | Remaining Customer-Specific allocation |

### Trade / Sales Metrics

| Column | Description |
|--------|-------------|
| `Previous Ship in Full to the Trade` | Prior period ship-in-full rate (0.0–1.0) |
| `Current Ship in Full to the Trade` | Current period ship-in-full rate (0.0–1.0) |
| `DCs Impaced` | Comma-separated list of DCs impacted |
| `Field Sales Update` | Free-text notes from field sales team |
| `V_report_CW` | Calendar week of report |

### CW Color Indicators (13 columns)

`CW`, `CW+1` … `CW+12` — traffic-light color for each week: Green, Yellow, Red, or blank.

## Key Customers / Retailers

| KEY_CUST_NUM | KEY_CUST_NAME |
|---|---|
| 1001 | WALMART |
| 1002 | TARGET |
| 1003 | SAM'S CLUB |
| 1004 | COSTCO |
| 1005 | WALGREENS |
| 1006 | KROGER |
| 1007 | CVS |
| 1008 | DOLLAR GENERAL |

## Key Products / Materials

| Material | Description | Brand | Category |
|----------|-------------|-------|---------|
| SC1001 | Neutrogena Ultra Sheer SPF50 3oz | Neutrogena | Sun |
| SC1002 | Neutrogena Ultra Sheer SPF100 3oz | Neutrogena | Sun |
| SC1003 | Neutrogena Hydro Boost Gel 1.7oz | Neutrogena | Moisturiser |
| SC1004 | Neutrogena Rapid Clear Acne 2oz | Neutrogena | Acne |
| SC1005 | Neutrogena Beach Defence SPF70 6.7oz | Neutrogena | Sun |
| SC2001 | Aveeno Daily Moisturising Lotion 18oz | Aveeno | Moisturiser |
| SC2002 | Aveeno Calm + Restoring Nourish 8oz | Aveeno | Moisturiser |
| SC2003 | Aveeno Skin Relief Body Wash 33oz | Aveeno | Body |
| SC3001 | Clean & Clear Acne Spot Treatment 1oz | Clean & Clear | Acne |
| SK1001 | RoC Retinol Correxion Eye Cream 0.5oz | RoC | Anti-Age |
| SK1002 | RoC Retinol Night Cream 1oz | RoC | Anti-Age |
| SK2001 | Neutrogena Cellular Boost Serum 1oz | Neutrogena | Anti-Age |
